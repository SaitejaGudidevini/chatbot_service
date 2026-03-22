"""Chat and conversation history endpoints."""

import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from auth import get_client_from_api_key
from config import settings
from database import get_db
from models import ChatFeedback, Client, Conversation
from schemas import (
    ChatRequest,
    ChatResponse,
    ConversationHistory,
    ConversationItem,
    FeedbackDetailItem,
    FeedbackDetailResponse,
    FeedbackRequest,
    FeedbackResponse,
    FeedbackStatsResponse,
    HealthResponse,
    PasswordLoginRequest,
    PasswordLoginResponse,
    SourceCandidate,
)
from services import search as search_service
from services.llm_reranker import rerank as llm_rerank
from services.search_hyde import search_with_rephrase

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["chat"])


@router.post("/auth/login", response_model=PasswordLoginResponse)
async def password_login(
    body: PasswordLoginRequest,
    db: AsyncSession = Depends(get_db),
):
    """Exchange a simple password for the client API key."""
    if not settings.chat_password or body.password != settings.chat_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect password",
        )
    # Return the first active client's key (single-client setup)
    result = await db.execute(
        select(Client).where(Client.is_active == True).limit(1)  # noqa: E712
    )
    client = result.scalar_one_or_none()
    if client is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active client configured",
        )
    return PasswordLoginResponse(
        client_api_key=client.api_key,
        client_name=client.name,
        client_id=str(client.id),
        admin_api_key=settings.admin_api_key,
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    client: Client = Depends(get_client_from_api_key),
    db: AsyncSession = Depends(get_db),
):
    """Three-tier retrieval: cosine+LLM rerank → rephrase+LLM rerank → fallback."""
    # Capture plain values before any DB ops that might expire the ORM object
    client_id = client.id
    session_id = body.session_id or str(uuid.uuid4())

    top_k = 5 if body.include_sources else 1
    matched_by = "cosine"

    # Tier 1: pgvector top 10 → LLM reranker picks the best
    candidates = await search_service.search(
        db, client_id, body.question,
        top_k=10,
        threshold=settings.default_similarity_threshold,
    )
    if candidates:
        results = await llm_rerank(body.question, candidates)
        results = results[:top_k]
    else:
        results = []

    # Tier 2: Rephrase → pgvector top 10 → LLM reranker picks the best
    if not results:
        logger.info("Tier 1 (cosine+rerank) miss for: %s — trying rephrase", body.question[:80])
        candidates = await search_with_rephrase(
            db, client_id, body.question,
            top_k=10,
            threshold=settings.default_similarity_threshold,
        )
        if candidates:
            results = await llm_rerank(body.question, candidates)
            results = results[:top_k]
            if results:
                matched_by = "rephrase"

    # Tier 3: Fallback answer
    if not results:
        logger.info("Tier 2 (rephrase+rerank) miss for: %s — returning fallback", body.question[:80])
        conv = Conversation(
            client_id=client_id,
            session_id=session_id,
            user_question=body.question,
            bot_answer=settings.fallback_answer,
            confidence=0.0,
            matched_by="fallback",
        )
        db.add(conv)
        await db.commit()
        await db.refresh(conv)
        return ChatResponse(
            answer=settings.fallback_answer,
            confidence=0.0,
            conversation_id=conv.id,
            session_id=session_id,
            sources=[],
        )

    best = results[0]

    # Build sources list for admin visibility (GOV-13)
    sources = []
    if body.include_sources:
        sources = [
            SourceCandidate(
                rank=i + 1,
                qa_id=r["qa_id"],
                topic_id=r["topic_id"],
                question=r["question"],
                answer_preview=r["answer"],
                source_topic=r["source_topic"],
                similarity=round(r["similarity"], 4),
                is_selected=(i == 0),
            )
            for i, r in enumerate(results)
        ]

    # Persist conversation turn
    conv = Conversation(
        client_id=client_id,
        session_id=session_id,
        user_question=body.question,
        bot_answer=best["answer"],
        confidence=best["similarity"],
        matched_by=matched_by,
        source_topic=best["source_topic"],
        source_url=best["source_url"],
        matched_qa_id=best["qa_id"],
    )
    db.add(conv)
    await db.commit()
    await db.refresh(conv)

    return ChatResponse(
        answer=best["answer"],
        confidence=best["similarity"],
        conversation_id=conv.id,
        source_topic=best["source_topic"],
        source_url=best["source_url"],
        session_id=session_id,
        matched_qa_id=best["qa_id"],
        matched_topic_id=best["topic_id"],
        sources=sources,
    )


# ── GOV-6: Chat Feedback ─────────────────────────────────────

@router.post("/chat/feedback", response_model=FeedbackResponse)
async def submit_feedback(
    body: FeedbackRequest,
    client: Client = Depends(get_client_from_api_key),
    db: AsyncSession = Depends(get_db),
):
    """Submit thumbs up/down feedback on a chat response."""
    # Verify conversation belongs to this client
    conv = await db.get(Conversation, body.conversation_id)
    if conv is None or conv.client_id != client.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    # Upsert: replace existing feedback for this conversation
    existing = await db.execute(
        select(ChatFeedback).where(ChatFeedback.conversation_id == body.conversation_id)
    )
    fb = existing.scalar_one_or_none()
    if fb:
        fb.rating = body.rating
    else:
        fb = ChatFeedback(
            conversation_id=body.conversation_id,
            client_id=client.id,
            rating=body.rating,
        )
        db.add(fb)

    await db.commit()
    return FeedbackResponse(
        message="Feedback recorded",
        conversation_id=body.conversation_id,
        rating=body.rating,
    )


@router.get("/chat/feedback/stats", response_model=FeedbackStatsResponse)
async def feedback_stats(
    client: Client = Depends(get_client_from_api_key),
    db: AsyncSession = Depends(get_db),
):
    """Get feedback statistics for this client."""
    result = await db.execute(
        select(
            func.count(ChatFeedback.id).label("total"),
            func.count(ChatFeedback.id).filter(ChatFeedback.rating == 1).label("thumbs_up"),
            func.count(ChatFeedback.id).filter(ChatFeedback.rating == -1).label("thumbs_down"),
        ).where(ChatFeedback.client_id == client.id)
    )
    row = result.one()
    total = row.total or 0
    up = row.thumbs_up or 0
    rate = round((up / total * 100), 1) if total > 0 else 0.0

    return FeedbackStatsResponse(
        total=total,
        thumbs_up=up,
        thumbs_down=row.thumbs_down or 0,
        satisfaction_rate=rate,
    )


@router.get("/chat/feedback/details", response_model=FeedbackDetailResponse)
async def feedback_details(
    client: Client = Depends(get_client_from_api_key),
    db: AsyncSession = Depends(get_db),
):
    """Get individual feedback items with their conversation context."""
    result = await db.execute(
        select(ChatFeedback, Conversation)
        .join(Conversation, ChatFeedback.conversation_id == Conversation.id)
        .where(ChatFeedback.client_id == client.id)
        .order_by(ChatFeedback.created_at.desc())
        .limit(100)
    )
    rows = result.all()

    items = [
        FeedbackDetailItem(
            feedback_id=fb.id,
            conversation_id=fb.conversation_id,
            rating=fb.rating,
            user_question=conv.user_question,
            bot_answer=conv.bot_answer,
            confidence=conv.confidence,
            source_topic=conv.source_topic,
            feedback_at=fb.created_at,
            conversation_at=conv.created_at,
        )
        for fb, conv in rows
    ]

    return FeedbackDetailResponse(items=items, total=len(items))


@router.get("/conversations/{session_id}", response_model=ConversationHistory)
async def get_conversations(
    session_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    client: Client = Depends(get_client_from_api_key),
    db: AsyncSession = Depends(get_db),
):
    """Get paginated conversation history for a session."""
    base_filter = (
        select(Conversation)
        .where(Conversation.client_id == client.id, Conversation.session_id == session_id)
        .order_by(Conversation.created_at)
    )

    # Count total
    count_q = select(func.count()).select_from(base_filter.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    # Paginate
    rows = (
        await db.execute(base_filter.offset((page - 1) * page_size).limit(page_size))
    ).scalars().all()

    return ConversationHistory(
        session_id=session_id,
        messages=[ConversationItem.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/verify-key")
async def verify_key(client: Client = Depends(get_client_from_api_key)):
    """Lightweight endpoint to verify a client API key is valid."""
    return {"status": "ok", "client_name": client.name}


@router.get("/health", response_model=HealthResponse)
async def health(db: AsyncSession = Depends(get_db)):
    """Health check -- verifies DB connectivity."""
    try:
        await db.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception:
        db_status = "unavailable"

    return HealthResponse(
        status="ok" if db_status == "ok" else "degraded",
        database=db_status,
    )
