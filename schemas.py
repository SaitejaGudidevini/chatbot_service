"""Pydantic request/response models."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


# ── Admin: Clients ──────────────────────────────────────────────

class ClientCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)


class ClientResponse(BaseModel):
    id: uuid.UUID
    name: str
    api_key: str
    is_active: bool
    active_version: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ClientListItem(BaseModel):
    id: uuid.UUID
    name: str
    is_active: bool
    active_version: int
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Admin: Upload ───────────────────────────────────────────────

class UploadResponse(BaseModel):
    version: int
    topics_total: int
    qa_pairs_total: int
    qa_pairs_new: int
    qa_pairs_unchanged: int
    qa_pairs_removed: int
    errors: list[str] = []


class UploadStartResponse(BaseModel):
    job_id: str
    status: str = "accepted"


class UploadStatusResponse(BaseModel):
    job_id: str
    status: str  # queued, parsing, dedup, processing, embedding, committing, complete, failed
    phase: str = ""
    progress: int = 0  # 0-100
    detail: str = ""
    result: UploadResponse | None = None
    error: str | None = None


# ── Admin: Rotate Key ──────────────────────────────────────────

class RotateKeyResponse(BaseModel):
    id: uuid.UUID
    new_api_key: str


# ── Admin: Q&A Editor ─────────────────────────────────────────

class QACreateRequest(BaseModel):
    question: str = Field(..., min_length=1)
    answer: str = Field(..., min_length=1)


class QACreateResponse(BaseModel):
    message: str
    qa_pair_id: uuid.UUID
    topic_id: uuid.UUID
    combined_hash: str
    review_status: str


class TopicSuggestionRequest(BaseModel):
    question: str = Field(..., min_length=1)
    answer: str | None = None


class TopicSuggestionItem(BaseModel):
    topic_id: uuid.UUID
    topic_name: str
    semantic_path: str | None
    confidence: float
    top_match_question: str
    top_match_similarity: float


class TopicSuggestionResponse(BaseModel):
    suggestions: list[TopicSuggestionItem]
    unsorted_topic_id: uuid.UUID


class QAEditRequest(BaseModel):
    new_question: str = Field(..., min_length=1)
    new_answer: str = Field(..., min_length=1)


class QADeleteRequest(BaseModel):
    qa_pair_ids: list[uuid.UUID] = Field(..., min_length=1)


class TopicListItem(BaseModel):
    id: uuid.UUID
    topic_index: int
    topic_name: str
    semantic_path: str | None
    original_url: str | None
    qa_count: int
    archived_count: int = 0
    status: str = "published"
    reviewed_at: datetime | None = None

    model_config = {"from_attributes": True}


class QAPairItem(BaseModel):
    id: uuid.UUID
    qa_index: int
    question: str
    answer: str
    is_bucketed: bool
    bucket_id: str | None
    combined_hash: str
    review_status: str = "approved"

    model_config = {"from_attributes": True}


class TopicDetail(BaseModel):
    id: uuid.UUID
    topic_index: int
    topic_name: str
    semantic_path: str | None
    original_url: str | None
    status: str = "published"
    reviewed_at: datetime | None = None
    archived_count: int = 0
    qa_pairs: list[QAPairItem]

    model_config = {"from_attributes": True}


class QAEditResponse(BaseModel):
    message: str
    qa_pair_id: uuid.UUID
    old_hash: str
    new_hash: str
    re_embedded: bool


class QADeleteResponse(BaseModel):
    message: str
    deleted_count: int


# ── GOV-4: Topic Status ────────────────────────────────────────

class TopicStatusRequest(BaseModel):
    status: str = Field(..., pattern=r"^(draft|published|archived)$")


# ── GOV-7: Freshness Review ───────────────────────────────────

class TopicReviewResponse(BaseModel):
    message: str
    topic_id: uuid.UUID
    reviewed_at: datetime


# ── GOV-8: QA Review Status ───────────────────────────────────

class QAReviewRequest(BaseModel):
    review_status: str = Field(..., pattern=r"^(approved|pending|rejected)$")


class QAReviewResponse(BaseModel):
    message: str
    qa_pair_id: uuid.UUID
    review_status: str


class QABulkReviewRequest(BaseModel):
    qa_pair_ids: list[uuid.UUID] = Field(..., min_length=1)
    review_status: str = Field(..., pattern=r"^(approved|pending|rejected)$")


class QABulkReviewResponse(BaseModel):
    message: str
    updated_count: int
    review_status: str


class BulkArchiveRequest(BaseModel):
    topic_ids: list[uuid.UUID] = []
    qa_pair_ids: list[uuid.UUID] = []


class BulkArchiveResponse(BaseModel):
    message: str
    topics_archived: int
    qa_pairs_archived: int


# ── GOV-5: Audit Log ──────────────────────────────────────────

class AuditLogItem(BaseModel):
    id: uuid.UUID
    action: str
    entity_type: str
    entity_id: str
    details: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class AuditLogResponse(BaseModel):
    items: list[AuditLogItem]
    total: int
    page: int
    page_size: int


# ── GOV-6: Chat Feedback ─────────────────────────────────────

class FeedbackRequest(BaseModel):
    conversation_id: uuid.UUID
    rating: int = Field(..., ge=-1, le=1)  # 1 = up, -1 = down


class FeedbackResponse(BaseModel):
    message: str
    conversation_id: uuid.UUID
    rating: int


class FeedbackStatsResponse(BaseModel):
    total: int
    thumbs_up: int
    thumbs_down: int
    satisfaction_rate: float  # percentage


class FeedbackDetailItem(BaseModel):
    feedback_id: uuid.UUID
    conversation_id: uuid.UUID
    rating: int  # 1 or -1
    user_question: str
    bot_answer: str
    confidence: float
    source_topic: str | None
    feedback_at: datetime
    conversation_at: datetime


class FeedbackDetailResponse(BaseModel):
    items: list[FeedbackDetailItem]
    total: int


# ── Password Login ─────────────────────────────────────────────

class PasswordLoginRequest(BaseModel):
    password: str = Field(..., min_length=1)


class PasswordLoginResponse(BaseModel):
    client_api_key: str
    client_name: str
    client_id: str
    admin_api_key: str


# ── Chat ────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1)
    session_id: str | None = None
    include_sources: bool = False


class SourceCandidate(BaseModel):
    """A source that matched the query, with similarity score."""
    rank: int
    qa_id: uuid.UUID
    topic_id: uuid.UUID
    question: str
    answer_preview: str
    source_topic: str | None = None
    similarity: float
    is_selected: bool = False


class ChatResponse(BaseModel):
    answer: str
    confidence: float
    conversation_id: uuid.UUID | None = None
    source_topic: str | None = None
    source_url: str | None = None
    session_id: str
    matched_qa_id: uuid.UUID | None = None
    matched_topic_id: uuid.UUID | None = None
    sources: list[SourceCandidate] = []


# ── Conversations ───────────────────────────────────────────────

class ConversationItem(BaseModel):
    id: uuid.UUID
    user_question: str
    bot_answer: str
    confidence: float
    source_topic: str | None
    source_url: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationHistory(BaseModel):
    session_id: str
    messages: list[ConversationItem]
    total: int
    page: int
    page_size: int


# ── Health ──────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    database: str


# ── Global Search ─────────────────────────────────────────────

class SearchMatchItem(BaseModel):
    qa_id: uuid.UUID
    field: str            # "topic_name", "question", or "answer"
    question: str
    snippet: str          # ±40 chars around match with **keyword** bold markers
    answer_preview: str   # first 100 chars of answer


class SearchTopicGroup(BaseModel):
    topic_id: uuid.UUID
    topic_name: str
    matches: list[SearchMatchItem]


class SearchResponse(BaseModel):
    query: str
    total_matches: int
    results: list[SearchTopicGroup]


# ── Semantic Search ──────────────────────────────────────────

class SemanticMatchItem(BaseModel):
    qa_id: uuid.UUID
    question: str
    answer_preview: str
    similarity: float


class SemanticTopicGroup(BaseModel):
    topic_id: uuid.UUID
    topic_name: str
    confidence: float
    matches: list[SemanticMatchItem]


class SemanticSearchResponse(BaseModel):
    query: str
    total_matches: int
    highlight_terms: list[str] = []
    results: list[SemanticTopicGroup]


# ── GOV-17: Archived Items ─────────────────────────────────────

class ArchivedQAPairItem(BaseModel):
    id: uuid.UUID
    question: str
    answer: str
    topic_id: uuid.UUID
    topic_name: str

    model_config = {"from_attributes": True}


class ArchivedItemsResponse(BaseModel):
    total: int
    items: list[ArchivedQAPairItem]


class BulkRestoreRequest(BaseModel):
    qa_pair_ids: list[uuid.UUID] = Field(..., min_length=1)


class BulkRestoreResponse(BaseModel):
    message: str
    restored_count: int
