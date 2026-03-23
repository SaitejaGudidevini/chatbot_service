"""Admin endpoints -- client management, JSON upload, and governance."""

import asyncio
import json as json_lib
import logging
import secrets
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, status
from sqlalchemy import and_, desc, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from auth import get_admin_auth
from config import settings
from database import async_session, get_db
from models import AuditLog, Client, QAPair, Topic
from schemas import (
    AuditLogItem,
    AuditLogResponse,
    ClientCreate,
    ClientListItem,
    ClientResponse,
    QACreateRequest,
    QACreateResponse,
    QADeleteRequest,
    QADeleteResponse,
    QAEditRequest,
    QAEditResponse,
    QAPairItem,
    ArchivedItemsResponse,
    ArchivedQAPairItem,
    BulkArchiveRequest,
    BulkArchiveResponse,
    BulkRestoreRequest,
    BulkRestoreResponse,
    QABulkReviewRequest,
    QABulkReviewResponse,
    QAReviewRequest,
    QAReviewResponse,
    RotateKeyResponse,
    SearchMatchItem,
    SearchResponse,
    SearchTopicGroup,
    SemanticMatchItem,
    SemanticSearchResponse,
    SemanticTopicGroup,
    TopicDetail,
    TopicListItem,
    TopicReviewResponse,
    TopicStatusRequest,
    TopicSuggestionItem,
    TopicSuggestionRequest,
    TopicSuggestionResponse,
    UploadResponse,
    UploadStartResponse,
    UploadStatusResponse,
)
from services import json_ingestion
from services.embedding import compute_combined_hash, embed_document, embed_query

logger = logging.getLogger(__name__)

# In-memory job store for upload progress tracking
_upload_jobs: dict[str, dict] = {}

router = APIRouter(prefix="/api/v1/admin", tags=["admin"], dependencies=[Depends(get_admin_auth)])


def _generate_api_key() -> str:
    return f"sk-{secrets.token_urlsafe(32)}"


async def _audit(db: AsyncSession, client_id: uuid.UUID, action: str, entity_type: str, entity_id: str, details: dict | None = None):
    """Write an audit log entry."""
    log = AuditLog(
        client_id=client_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        details=json_lib.dumps(details) if details else None,
    )
    db.add(log)


@router.post("/clients", response_model=ClientResponse, status_code=status.HTTP_201_CREATED)
async def create_client(body: ClientCreate, db: AsyncSession = Depends(get_db)):
    """Create a new client with a generated API key."""
    # Check uniqueness
    existing = await db.execute(select(Client).where(Client.name == body.name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Client name already exists")

    client = Client(name=body.name, api_key=_generate_api_key())
    db.add(client)
    await db.commit()
    await db.refresh(client)
    logger.info("Created client %s (%s)", client.name, client.id)
    return client


@router.get("/clients", response_model=list[ClientListItem])
async def list_clients(db: AsyncSession = Depends(get_db)):
    """List all clients (API keys are hidden)."""
    result = await db.execute(select(Client).order_by(Client.created_at))
    return result.scalars().all()


@router.post("/clients/{client_id}/upload", response_model=UploadStartResponse)
async def upload_json(client_id: uuid.UUID, file: UploadFile, db: AsyncSession = Depends(get_db)):
    """Upload a JSON Q&A file for a client -- starts async ingestion and returns job ID."""
    client = await db.get(Client, client_id)
    if client is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found")

    raw = await file.read()

    # Validate JSON before starting background task
    try:
        import json
        data = json.loads(raw)
        if not (isinstance(data, list) or (isinstance(data, dict) and "topics" in data)):
            raise ValueError("Unsupported JSON format")
    except (json.JSONDecodeError, ValueError) as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))

    # Create job
    job_id = str(uuid.uuid4())[:8]
    _upload_jobs[job_id] = {
        "status": "queued",
        "phase": "Queued",
        "progress": 0,
        "detail": "",
        "result": None,
        "error": None,
    }

    # Audit log
    await _audit(db, client_id, "upload", "client", str(client_id), {"file": file.filename, "job_id": job_id})
    await db.commit()

    # Launch background task
    asyncio.create_task(_run_ingestion(job_id, client_id, raw))

    return UploadStartResponse(job_id=job_id, status="accepted")


async def _run_ingestion(job_id: str, client_id: uuid.UUID, raw_json: bytes) -> None:
    """Run ingestion in background, updating job progress."""
    job = _upload_jobs[job_id]

    def update_progress(status: str, phase: str, pct: int, detail: str = "") -> None:
        job["status"] = status
        job["phase"] = phase
        job["progress"] = pct
        job["detail"] = detail

    try:
        async with async_session() as db:
            stats = await json_ingestion.ingest(db, client_id, raw_json, on_progress=update_progress)
        job["status"] = "complete"
        job["progress"] = 100
        job["phase"] = "Complete!"
        job["result"] = {
            "version": stats.version,
            "topics_total": stats.topics_total,
            "qa_pairs_total": stats.qa_pairs_total,
            "qa_pairs_new": stats.qa_pairs_new,
            "qa_pairs_unchanged": stats.qa_pairs_unchanged,
            "qa_pairs_removed": stats.qa_pairs_removed,
            "errors": stats.errors,
        }
    except Exception as e:
        logger.exception("Background ingestion failed for job %s", job_id)
        job["status"] = "failed"
        job["phase"] = "Failed"
        job["progress"] = 0
        job["error"] = str(e)


@router.get("/upload-status/{job_id}", response_model=UploadStatusResponse)
async def get_upload_status(job_id: str, _auth=Depends(get_admin_auth)):
    """Poll upload job progress."""
    job = _upload_jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    result = None
    if job["result"]:
        result = UploadResponse(**job["result"])

    return UploadStatusResponse(
        job_id=job_id,
        status=job["status"],
        phase=job["phase"],
        progress=job["progress"],
        detail=job["detail"],
        result=result,
        error=job["error"],
    )


@router.post("/clients/{client_id}/rotate-key", response_model=RotateKeyResponse)
async def rotate_key(client_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """Rotate a client's API key."""
    client = await db.get(Client, client_id)
    if client is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found")

    client.api_key = _generate_api_key()
    await db.commit()
    logger.info("Rotated API key for client %s", client_id)
    return RotateKeyResponse(id=client.id, new_api_key=client.api_key)


# ── Global Search ─────────────────────────────────────────────


def _make_snippet(text: str, query: str, radius: int = 40) -> str:
    """Extract ±radius chars around the first match, with **bold** markers."""
    lower = text.lower()
    idx = lower.find(query.lower())
    if idx == -1:
        return text[:80]
    start = max(0, idx - radius)
    end = min(len(text), idx + len(query) + radius)
    prefix = "..." if start > 0 else ""
    suffix = "..." if end < len(text) else ""
    snippet = text[start:end]
    # Bold the match (case-preserving)
    match_text = text[idx : idx + len(query)]
    snippet = snippet.replace(match_text, f"**{match_text}**", 1)
    return prefix + snippet + suffix


@router.get("/clients/{client_id}/search", response_model=SearchResponse)
async def search_qa_content(
    client_id: uuid.UUID,
    q: str = Query(..., min_length=2, max_length=200),
    db: AsyncSession = Depends(get_db),
):
    """Search across topics and QA pairs using ILIKE."""
    client = await db.get(Client, client_id)
    if client is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found")

    pattern = f"%{q}%"

    # Single query: join topics + qa_pairs, search 3 fields
    stmt = (
        select(
            Topic.id.label("topic_id"),
            Topic.topic_name,
            QAPair.id.label("qa_id"),
            QAPair.question,
            QAPair.answer,
        )
        .join(QAPair, QAPair.topic_id == Topic.id)
        .where(
            and_(
                Topic.client_id == client_id,
                Topic.is_active.is_(True),
                QAPair.is_active.is_(True),
                or_(
                    Topic.topic_name.ilike(pattern),
                    QAPair.question.ilike(pattern),
                    QAPair.answer.ilike(pattern),
                ),
            )
        )
        .order_by(Topic.topic_name, QAPair.qa_index)
        .limit(100)
    )
    rows = (await db.execute(stmt)).all()

    # Group by topic and build response
    groups: dict[str, SearchTopicGroup] = {}
    total = 0
    for row in rows:
        topic_key = str(row.topic_id)
        if topic_key not in groups:
            groups[topic_key] = SearchTopicGroup(
                topic_id=row.topic_id,
                topic_name=row.topic_name,
                matches=[],
            )

        # Determine which field matched (can match multiple — pick best)
        q_lower = q.lower()
        if q_lower in row.question.lower():
            field = "question"
            snippet = _make_snippet(row.question, q)
        elif q_lower in row.answer.lower():
            field = "answer"
            snippet = _make_snippet(row.answer, q)
        else:
            field = "topic_name"
            snippet = _make_snippet(row.topic_name, q)

        groups[topic_key].matches.append(
            SearchMatchItem(
                qa_id=row.qa_id,
                field=field,
                question=row.question,
                snippet=snippet,
                answer_preview=row.answer[:100],
            )
        )
        total += 1

    return SearchResponse(
        query=q,
        total_matches=total,
        results=list(groups.values()),
    )


# ── Semantic Search ───────────────────────────────────────────


@router.post("/clients/{client_id}/semantic-search", response_model=SemanticSearchResponse)
async def semantic_search(
    client_id: uuid.UUID,
    q: str = Query(..., min_length=2, max_length=200),
    db: AsyncSession = Depends(get_db),
):
    """AI-powered semantic search using embedding similarity."""
    client = await db.get(Client, client_id)
    if client is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found")

    try:
        query_embedding = await embed_query(q)
    except Exception:
        logger.exception("Embedding failed for semantic search")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Embedding service failed")

    from sqlalchemy import text as sql_text
    embedding_str = "[" + ",".join(str(v) for v in query_embedding) + "]"
    pattern = f"%{q}%"
    RRF_K = 60  # Standard RRF constant

    # ── Keyword search: ILIKE on question + answer ──
    kw_raw = await db.execute(
        sql_text("""
            SELECT q.id AS qa_id, q.topic_id, t.topic_name,
                   q.question, q.answer
            FROM qa_pairs q
            JOIN topics t ON q.topic_id = t.id
            WHERE q.client_id = :cid
              AND q.is_active = TRUE
              AND t.is_active = TRUE
              AND t.topic_name != '__unsorted__'
              AND (q.question ILIKE :pattern OR q.answer ILIKE :pattern)
            ORDER BY q.question ILIKE :pattern DESC, q.qa_index
        """),
        {"cid": str(client_id), "pattern": pattern},
    )
    kw_rows = kw_raw.fetchall()

    # ── Semantic search: pgvector nearest neighbors ──
    sem_raw = await db.execute(
        sql_text("""
            SELECT q.id AS qa_id, q.topic_id, t.topic_name,
                   q.question, q.answer,
                   1 - (q.embedding <=> :vec ::vector) AS similarity
            FROM qa_pairs q
            JOIN topics t ON q.topic_id = t.id
            WHERE q.client_id = :cid
              AND q.is_active = TRUE
              AND q.embedding IS NOT NULL
              AND t.is_active = TRUE
              AND t.topic_name != '__unsorted__'
            ORDER BY q.embedding <=> :vec ::vector
            LIMIT 200
        """),
        {"cid": str(client_id), "vec": embedding_str},
    )
    sem_rows = sem_raw.fetchall()

    # ── RRF: Build rank maps ──
    kw_rank = {str(r.qa_id): i + 1 for i, r in enumerate(kw_rows)}
    sem_rank = {str(r.qa_id): i + 1 for i, r in enumerate(sem_rows)}

    # Collect all candidate QA data
    qa_data: dict[str, object] = {}
    for r in kw_rows:
        qa_data[str(r.qa_id)] = r
    for r in sem_rows:
        qid = str(r.qa_id)
        if qid not in qa_data:
            qa_data[qid] = r

    # Compute RRF fused score for each candidate
    # Items not ranked by a method get rank = large number (weak contribution)
    NO_RANK = len(kw_rows) + len(sem_rows) + 100
    fused: list[tuple[str, float]] = []
    for qid in qa_data:
        kr = kw_rank.get(qid, NO_RANK)
        sr = sem_rank.get(qid, NO_RANK)
        score = 1.0 / (RRF_K + kr) + 1.0 / (RRF_K + sr)
        fused.append((qid, score))

    fused.sort(key=lambda x: x[1], reverse=True)

    # ── Relative score cutoff: drop below 60% of top score ──
    if not fused:
        return SemanticSearchResponse(query=q, total_matches=0, results=[])

    top_score = fused[0][1]
    cutoff = top_score * 0.60
    fused = [(qid, s) for qid, s in fused if s >= cutoff]

    # ── Build response grouped by topic ──
    # Normalize fused scores to 0-1 range for display
    max_score = fused[0][1] if fused else 1.0
    min_score = fused[-1][1] if fused else 0.0
    score_range = max_score - min_score if max_score != min_score else 1.0

    topic_groups: dict[str, dict] = {}
    for qid, score in fused:
        row = qa_data[qid]
        tid = str(row.topic_id)
        display_sim = round(0.5 + 0.5 * (score - min_score) / score_range, 4)
        if tid not in topic_groups:
            topic_groups[tid] = {
                "topic_id": row.topic_id,
                "topic_name": row.topic_name,
                "scores": [],
                "matches": [],
            }
        topic_groups[tid]["scores"].append(display_sim)
        topic_groups[tid]["matches"].append(SemanticMatchItem(
            qa_id=row.qa_id,
            question=row.question,
            answer_preview=row.answer[:120],
            similarity=display_sim,
        ))

    results = []
    for g in topic_groups.values():
        avg_score = sum(g["scores"]) / len(g["scores"])
        results.append(SemanticTopicGroup(
            topic_id=g["topic_id"],
            topic_name=g["topic_name"],
            confidence=round(avg_score, 4),
            matches=g["matches"],
        ))

    results.sort(key=lambda r: r.confidence, reverse=True)
    total = sum(len(r.matches) for r in results)

    # ── Smart highlight: fuzzy-match query words to result words ──
    highlight_terms = _extract_highlight_terms(q, [qa_data[qid].question for qid, _ in fused[:15]])

    return SemanticSearchResponse(
        query=q, total_matches=total, highlight_terms=highlight_terms, results=results,
    )


def _levenshtein(s1: str, s2: str) -> int:
    if len(s1) < len(s2):
        return _levenshtein(s2, s1)
    if len(s2) == 0:
        return len(s1)
    prev = list(range(len(s2) + 1))
    for i, c1 in enumerate(s1):
        curr = [i + 1]
        for j, c2 in enumerate(s2):
            curr.append(min(prev[j + 1] + 1, curr[j] + 1, prev[j] + (c1 != c2)))
        prev = curr
    return prev[-1]


def _extract_highlight_terms(query: str, result_questions: list[str]) -> list[str]:
    """Find the best matching words in results for each query word using edit distance."""
    import re as _re
    query_words = set(w.lower() for w in _re.findall(r"[a-zA-Z]{4,}", query))

    # Build word map from results (lowercase -> best original case, prefer capitalized)
    result_word_map: dict[str, str] = {}
    for q in result_questions:
        for w in _re.findall(r"[a-zA-Z]{4,}", q):
            wl = w.lower()
            if wl not in result_word_map or (w[0].isupper() and not result_word_map[wl][0].isupper()):
                result_word_map[wl] = w

    highlights: set[str] = set()
    for qw in query_words:
        best_match = None
        best_dist = float("inf")
        for rw_lower, rw_orig in result_word_map.items():
            dist = _levenshtein(qw, rw_lower)
            max_dist = max(1, int(max(len(qw), len(rw_lower)) * 0.3))
            if dist <= max_dist and dist < best_dist:
                best_dist = dist
                best_match = rw_lower
        if best_match:
            highlights.add(result_word_map[best_match])

    return sorted(highlights)


# ── Q&A Editor Endpoints ──────────────────────────────────────


@router.get("/clients/{client_id}/topics", response_model=list[TopicListItem])
async def list_topics(client_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    """List all active topics for a client with QA pair counts."""
    client = await db.get(Client, client_id)
    if client is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found")

    active_qa = func.count(QAPair.id).filter(QAPair.is_active.is_(True)).label("qa_count")
    archived_qa = func.count(QAPair.id).filter(QAPair.is_active.is_(False)).label("archived_count")
    stmt = (
        select(
            Topic.id,
            Topic.topic_index,
            Topic.topic_name,
            Topic.semantic_path,
            Topic.original_url,
            Topic.status,
            Topic.reviewed_at,
            active_qa,
            archived_qa,
        )
        .outerjoin(QAPair, QAPair.topic_id == Topic.id)
        .where(and_(Topic.client_id == client_id, Topic.is_active.is_(True)))
        .group_by(Topic.id)
        .order_by(Topic.topic_index)
    )
    result = await db.execute(stmt)
    return [TopicListItem.model_validate(row._mapping) for row in result.all()]


@router.get("/clients/{client_id}/topics/{topic_id}", response_model=TopicDetail)
async def get_topic_detail(
    client_id: uuid.UUID, topic_id: uuid.UUID, db: AsyncSession = Depends(get_db)
):
    """Get a topic with all its active QA pairs."""
    stmt = select(Topic).where(
        and_(Topic.id == topic_id, Topic.client_id == client_id, Topic.is_active.is_(True))
    )
    result = await db.execute(stmt)
    topic = result.scalar_one_or_none()
    if topic is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found")

    qa_stmt = (
        select(QAPair)
        .where(and_(QAPair.topic_id == topic_id, QAPair.is_active.is_(True)))
        .order_by(QAPair.qa_index)
    )
    qa_result = await db.execute(qa_stmt)
    qa_pairs = [QAPairItem.model_validate(row) for row in qa_result.scalars().all()]

    archived_result = await db.execute(
        select(func.count(QAPair.id))
        .where(and_(QAPair.topic_id == topic_id, QAPair.is_active.is_(False)))
    )
    archived_count = archived_result.scalar() or 0

    return TopicDetail(
        id=topic.id,
        topic_index=topic.topic_index,
        topic_name=topic.topic_name,
        semantic_path=topic.semantic_path,
        original_url=topic.original_url,
        status=topic.status,
        reviewed_at=topic.reviewed_at,
        archived_count=archived_count,
        qa_pairs=qa_pairs,
    )


@router.put("/clients/{client_id}/qa-pairs/{qa_pair_id}", response_model=QAEditResponse)
async def edit_qa_pair(
    client_id: uuid.UUID,
    qa_pair_id: uuid.UUID,
    body: QAEditRequest,
    db: AsyncSession = Depends(get_db),
):
    """Edit a QA pair. Re-embeds only if content hash changes."""
    stmt = select(QAPair).where(
        and_(QAPair.id == qa_pair_id, QAPair.client_id == client_id, QAPair.is_active.is_(True))
    )
    result = await db.execute(stmt)
    qa = result.scalar_one_or_none()
    if qa is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="QA pair not found")

    old_hash = qa.combined_hash
    new_hash = compute_combined_hash(body.new_question, body.new_answer)

    old_q = qa.question
    old_a = qa.answer
    qa.question = body.new_question
    qa.answer = body.new_answer

    re_embedded = False
    if new_hash != old_hash:
        qa.combined_hash = new_hash
        try:
            combined_text = f"{body.new_question} {body.new_answer}"
            qa.embedding = await embed_document(combined_text)
            re_embedded = True
        except Exception:
            logger.exception("Embedding failed for QA pair %s", qa_pair_id)
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Embedding service failed -- changes not saved",
            )

    # GOV-5: Audit log
    await _audit(db, client_id, "qa_edit", "qa_pair", str(qa_pair_id), {
        "old_question": old_q[:100],
        "new_question": body.new_question[:100],
        "re_embedded": re_embedded,
    })

    await db.commit()
    logger.info("Edited QA pair %s (re_embedded=%s)", qa_pair_id, re_embedded)
    return QAEditResponse(
        message="QA pair updated",
        qa_pair_id=qa_pair_id,
        old_hash=old_hash,
        new_hash=new_hash,
        re_embedded=re_embedded,
    )


@router.post("/clients/{client_id}/qa-pairs/delete", response_model=QADeleteResponse)
async def delete_qa_pairs(
    client_id: uuid.UUID, body: QADeleteRequest, db: AsyncSession = Depends(get_db)
):
    """Soft-delete QA pairs by setting is_active=False."""
    stmt = (
        update(QAPair)
        .where(
            and_(
                QAPair.id.in_(body.qa_pair_ids),
                QAPair.client_id == client_id,
                QAPair.is_active.is_(True),
            )
        )
        .values(is_active=False)
    )
    result = await db.execute(stmt)

    deleted_count = result.rowcount
    if deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No matching active QA pairs found",
        )

    # GOV-5: Audit log
    await _audit(db, client_id, "qa_delete", "qa_pair", ",".join(str(i) for i in body.qa_pair_ids), {
        "count": deleted_count,
    })

    await db.commit()
    logger.info("Soft-deleted %d QA pairs for client %s", deleted_count, client_id)
    return QADeleteResponse(message="QA pairs deleted", deleted_count=deleted_count)


# ── GOV-12: Unsorted Topic Helper ─────────────────────────────

async def _get_or_create_unsorted_topic(db: AsyncSession, client_id: uuid.UUID) -> Topic:
    """Lazily create or return the '__unsorted__' topic for a client."""
    stmt = select(Topic).where(
        and_(Topic.client_id == client_id, Topic.topic_name == "__unsorted__", Topic.is_active.is_(True))
    )
    result = await db.execute(stmt)
    topic = result.scalar_one_or_none()
    if topic:
        return topic
    topic = Topic(
        client_id=client_id,
        topic_index=-1,
        topic_name="__unsorted__",
        semantic_path="__unsorted__",
        status="draft",
    )
    db.add(topic)
    await db.flush()
    return topic


# ── GOV-12: Create QA Pair ───────────────────────────────────


@router.post(
    "/clients/{client_id}/topics/{topic_id}/qa-pairs",
    response_model=QACreateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_qa_pair(
    client_id: uuid.UUID,
    topic_id: uuid.UUID,
    body: QACreateRequest,
    db: AsyncSession = Depends(get_db),
):
    """Create a new QA pair in a topic, embed it, and log the action."""
    # Validate client + topic
    client = await db.get(Client, client_id)
    if client is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found")
    stmt = select(Topic).where(
        and_(Topic.id == topic_id, Topic.client_id == client_id, Topic.is_active.is_(True))
    )
    topic = (await db.execute(stmt)).scalar_one_or_none()
    if topic is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found")

    # Duplicate check
    combined_hash = compute_combined_hash(body.question, body.answer)
    dup_stmt = select(QAPair.id).where(
        and_(QAPair.client_id == client_id, QAPair.combined_hash == combined_hash, QAPair.is_active.is_(True))
    )
    if (await db.execute(dup_stmt)).scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Duplicate QA pair already exists")

    # Determine next qa_index
    max_idx = (await db.execute(
        select(func.max(QAPair.qa_index)).where(
            and_(QAPair.topic_id == topic_id, QAPair.is_active.is_(True))
        )
    )).scalar()
    next_idx = (max_idx or 0) + 1

    # Embed
    try:
        combined_text = f"{body.question} {body.answer}"
        embedding = await embed_document(combined_text)
    except Exception:
        logger.exception("Embedding failed for new QA pair in topic %s", topic_id)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Embedding service failed -- QA pair not created",
        )

    qa = QAPair(
        client_id=client_id,
        topic_id=topic_id,
        question=body.question,
        answer=body.answer,
        qa_index=next_idx,
        combined_hash=combined_hash,
        embedding=embedding,
        review_status="approved",
    )
    db.add(qa)

    await _audit(db, client_id, "qa_create", "qa_pair", str(qa.id), {
        "question": body.question[:100],
        "topic_name": topic.topic_name,
    })
    await db.commit()
    logger.info("Created QA pair %s in topic %s", qa.id, topic_id)

    return QACreateResponse(
        message="QA pair created",
        qa_pair_id=qa.id,
        topic_id=topic_id,
        combined_hash=combined_hash,
        review_status="approved",
    )


# ── GOV-12: AI-Suggested Topic Placement ─────────────────────


@router.post("/clients/{client_id}/suggest-topic", response_model=TopicSuggestionResponse)
async def suggest_topic(
    client_id: uuid.UUID,
    body: TopicSuggestionRequest,
    db: AsyncSession = Depends(get_db),
):
    """Suggest the best-matching topics for a new QA pair using embedding similarity."""
    client = await db.get(Client, client_id)
    if client is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found")

    # Build query text
    query_text = body.question
    if body.answer:
        query_text += " " + body.answer

    try:
        query_embedding = await embed_query(query_text)
    except Exception:
        logger.exception("Embedding failed for suggest-topic")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Embedding service failed")

    # pgvector cosine similarity: all matches above threshold
    from sqlalchemy import text as sql_text
    embedding_str = "[" + ",".join(str(v) for v in query_embedding) + "]"
    raw = await db.execute(
        sql_text("""
            SELECT topic_id, topic_name, semantic_path, question, similarity
            FROM (
                SELECT q.topic_id, t.topic_name, t.semantic_path,
                       q.question,
                       1 - (q.embedding <=> :vec ::vector) AS similarity
                FROM qa_pairs q
                JOIN topics t ON q.topic_id = t.id
                WHERE q.client_id = :cid
                  AND q.is_active = TRUE
                  AND q.embedding IS NOT NULL
                  AND t.is_active = TRUE
                  AND t.topic_name != '__unsorted__'
                ORDER BY q.embedding <=> :vec ::vector
                LIMIT 500
            ) ranked
            WHERE similarity >= 0.55
            ORDER BY similarity DESC
        """),
        {"cid": str(client_id), "vec": embedding_str},
    )
    rows = raw.fetchall()

    # Group by topic, compute confidence
    topic_groups: dict[str, dict] = {}
    for row in rows:
        tid = str(row.topic_id)
        sim = float(row.similarity)
        if tid not in topic_groups:
            topic_groups[tid] = {
                "topic_id": row.topic_id,
                "topic_name": row.topic_name,
                "semantic_path": row.semantic_path,
                "similarities": [],
                "top_question": row.question,
                "top_similarity": sim,
            }
        topic_groups[tid]["similarities"].append(sim)
        if sim > topic_groups[tid]["top_similarity"]:
            topic_groups[tid]["top_similarity"] = sim
            topic_groups[tid]["top_question"] = row.question

    suggestions = []
    for g in topic_groups.values():
        avg_sim = sum(g["similarities"]) / len(g["similarities"])
        suggestions.append(TopicSuggestionItem(
            topic_id=g["topic_id"],
            topic_name=g["topic_name"],
            semantic_path=g["semantic_path"],
            confidence=round(avg_sim, 4),
            top_match_question=g["top_question"],
            top_match_similarity=round(g["top_similarity"], 4),
        ))

    suggestions.sort(key=lambda s: s.confidence, reverse=True)
    suggestions = suggestions[:5]

    unsorted = await _get_or_create_unsorted_topic(db, client_id)
    await db.commit()

    return TopicSuggestionResponse(suggestions=suggestions, unsorted_topic_id=unsorted.id)


# ── GOV-4: Topic Status ──────────────────────────────────────


@router.patch("/clients/{client_id}/topics/{topic_id}/status")
async def update_topic_status(
    client_id: uuid.UUID,
    topic_id: uuid.UUID,
    body: TopicStatusRequest,
    db: AsyncSession = Depends(get_db),
):
    """Change a topic's lifecycle status (draft/published/archived)."""
    stmt = select(Topic).where(
        and_(Topic.id == topic_id, Topic.client_id == client_id, Topic.is_active.is_(True))
    )
    result = await db.execute(stmt)
    topic = result.scalar_one_or_none()
    if topic is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found")

    old_status = topic.status
    topic.status = body.status

    await _audit(db, client_id, "status_change", "topic", str(topic_id), {
        "old_status": old_status,
        "new_status": body.status,
        "topic_name": topic.topic_name,
    })

    await db.commit()
    return {"message": f"Topic status changed to {body.status}", "topic_id": str(topic_id)}


# ── GOV-7: Freshness Review ─────────────────────────────────


@router.post("/clients/{client_id}/topics/{topic_id}/review", response_model=TopicReviewResponse)
async def mark_topic_reviewed(
    client_id: uuid.UUID,
    topic_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Mark a topic as reviewed (freshness tracking)."""
    stmt = select(Topic).where(
        and_(Topic.id == topic_id, Topic.client_id == client_id, Topic.is_active.is_(True))
    )
    result = await db.execute(stmt)
    topic = result.scalar_one_or_none()
    if topic is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found")

    now = datetime.utcnow()
    topic.reviewed_at = now

    await _audit(db, client_id, "review", "topic", str(topic_id), {
        "topic_name": topic.topic_name,
    })

    await db.commit()
    return TopicReviewResponse(message="Topic marked as reviewed", topic_id=topic_id, reviewed_at=now)


# ── GOV-8: QA Review Status ─────────────────────────────────


@router.patch("/clients/{client_id}/qa-pairs/{qa_pair_id}/review", response_model=QAReviewResponse)
async def update_qa_review_status(
    client_id: uuid.UUID,
    qa_pair_id: uuid.UUID,
    body: QAReviewRequest,
    db: AsyncSession = Depends(get_db),
):
    """Change a QA pair's review status (approved/pending/rejected)."""
    stmt = select(QAPair).where(
        and_(QAPair.id == qa_pair_id, QAPair.client_id == client_id, QAPair.is_active.is_(True))
    )
    result = await db.execute(stmt)
    qa = result.scalar_one_or_none()
    if qa is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="QA pair not found")

    old_status = qa.review_status
    qa.review_status = body.review_status

    await _audit(db, client_id, "qa_review", "qa_pair", str(qa_pair_id), {
        "old_status": old_status,
        "new_status": body.review_status,
    })

    await db.commit()
    return QAReviewResponse(
        message=f"QA pair review status changed to {body.review_status}",
        qa_pair_id=qa_pair_id,
        review_status=body.review_status,
    )


@router.patch("/clients/{client_id}/qa-pairs/bulk-review", response_model=QABulkReviewResponse)
async def bulk_update_qa_review_status(
    client_id: uuid.UUID,
    body: QABulkReviewRequest,
    db: AsyncSession = Depends(get_db),
):
    """Bulk-change review status for multiple QA pairs."""
    stmt = (
        update(QAPair)
        .where(
            and_(
                QAPair.id.in_(body.qa_pair_ids),
                QAPair.client_id == client_id,
                QAPair.is_active.is_(True),
            )
        )
        .values(review_status=body.review_status)
    )
    result = await db.execute(stmt)
    updated_count = result.rowcount

    if updated_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No matching active QA pairs found",
        )

    await _audit(db, client_id, "qa_bulk_review", "qa_pair", ",".join(str(i) for i in body.qa_pair_ids), {
        "count": updated_count,
        "new_status": body.review_status,
    })

    await db.commit()
    logger.info("Bulk-reviewed %d QA pairs to '%s' for client %s", updated_count, body.review_status, client_id)
    return QABulkReviewResponse(
        message=f"{updated_count} QA pairs changed to {body.review_status}",
        updated_count=updated_count,
        review_status=body.review_status,
    )


@router.post("/clients/{client_id}/bulk-archive", response_model=BulkArchiveResponse)
async def bulk_archive(
    client_id: uuid.UUID,
    body: BulkArchiveRequest,
    db: AsyncSession = Depends(get_db),
):
    """Archive topics (status='archived') and soft-delete QA pairs (is_active=False) in one call."""
    if not body.topic_ids and not body.qa_pair_ids:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No items to archive")

    topics_archived = 0
    qa_archived = 0

    # Archive topics
    if body.topic_ids:
        result = await db.execute(
            update(Topic)
            .where(
                and_(
                    Topic.id.in_(body.topic_ids),
                    Topic.client_id == client_id,
                    Topic.status != "archived",
                )
            )
            .values(status="archived")
        )
        topics_archived = result.rowcount

    # Soft-delete individual QA pairs
    if body.qa_pair_ids:
        result = await db.execute(
            update(QAPair)
            .where(
                and_(
                    QAPair.id.in_(body.qa_pair_ids),
                    QAPair.client_id == client_id,
                    QAPair.is_active.is_(True),
                )
            )
            .values(is_active=False)
        )
        qa_archived = result.rowcount

    if topics_archived == 0 and qa_archived == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No matching items found")

    await _audit(db, client_id, "bulk_archive", "mixed", "", {
        "topics_archived": topics_archived,
        "topic_ids": [str(i) for i in body.topic_ids],
        "qa_archived": qa_archived,
        "qa_pair_ids": [str(i) for i in body.qa_pair_ids],
    })

    await db.commit()
    parts = []
    if topics_archived:
        parts.append(f"{topics_archived} topic{'s' if topics_archived != 1 else ''}")
    if qa_archived:
        parts.append(f"{qa_archived} QA pair{'s' if qa_archived != 1 else ''}")
    msg = " and ".join(parts) + " archived"

    logger.info("Bulk archived %d topics, %d QA pairs for client %s", topics_archived, qa_archived, client_id)
    return BulkArchiveResponse(message=msg, topics_archived=topics_archived, qa_pairs_archived=qa_archived)


# ── GOV-17: Archived Items View & Restore ────────────────────


@router.get("/clients/{client_id}/archived", response_model=ArchivedItemsResponse)
async def get_archived_items(
    client_id: uuid.UUID,
    q: str = Query("", max_length=200),
    db: AsyncSession = Depends(get_db),
):
    """List all archived (soft-deleted) QA pairs, grouped with their topic name."""
    stmt = (
        select(
            QAPair.id,
            QAPair.question,
            QAPair.answer,
            QAPair.topic_id,
            Topic.topic_name,
        )
        .join(Topic, QAPair.topic_id == Topic.id)
        .where(
            and_(
                QAPair.client_id == client_id,
                QAPair.is_active.is_(False),
            )
        )
        .order_by(Topic.topic_name, QAPair.qa_index)
    )

    if q.strip():
        like = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(QAPair.question.ilike(like), QAPair.answer.ilike(like))
        )

    result = await db.execute(stmt)
    items = [ArchivedQAPairItem.model_validate(row._mapping) for row in result.all()]
    return ArchivedItemsResponse(total=len(items), items=items)


@router.post("/clients/{client_id}/bulk-restore", response_model=BulkRestoreResponse)
async def bulk_restore(
    client_id: uuid.UUID,
    body: BulkRestoreRequest,
    db: AsyncSession = Depends(get_db),
):
    """Restore archived QA pairs by setting is_active=True."""
    result = await db.execute(
        update(QAPair)
        .where(
            and_(
                QAPair.client_id == client_id,
                QAPair.id.in_(body.qa_pair_ids),
                QAPair.is_active.is_(False),
            )
        )
        .values(is_active=True)
    )
    restored = result.rowcount

    if restored > 0:
        await db.execute(
            AuditLog.__table__.insert().values(
                client_id=client_id,
                action="bulk_restore",
                entity_type="qa_pair",
                entity_id=str(body.qa_pair_ids[0])[:36],
                details=f"Restored {restored} QA pairs",
            )
        )

    await db.commit()
    logger.info("Restored %d QA pairs for client %s", restored, client_id)
    return BulkRestoreResponse(
        message=f"{restored} QA pair{'s' if restored != 1 else ''} restored",
        restored_count=restored,
    )


# ── GOV-5: Audit Log ────────────────────────────────────────


@router.get("/clients/{client_id}/audit-log", response_model=AuditLogResponse)
async def get_audit_log(
    client_id: uuid.UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """Get paginated audit log for a client."""
    base = select(AuditLog).where(AuditLog.client_id == client_id).order_by(desc(AuditLog.created_at))

    count_q = select(func.count()).select_from(base.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    rows = (await db.execute(base.offset((page - 1) * page_size).limit(page_size))).scalars().all()

    return AuditLogResponse(
        items=[AuditLogItem.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )
