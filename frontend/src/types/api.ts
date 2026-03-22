// TypeScript interfaces matching schemas.py Pydantic models

// ── Admin: Clients ──
export interface ClientCreate {
  name: string
}

export interface ClientResponse {
  id: string
  name: string
  api_key: string
  is_active: boolean
  active_version: number
  created_at: string
}

export interface ClientListItem {
  id: string
  name: string
  is_active: boolean
  active_version: number
  created_at: string
}

// ── Admin: Upload ──
export interface UploadResponse {
  version: number
  topics_total: number
  qa_pairs_total: number
  qa_pairs_new: number
  qa_pairs_unchanged: number
  qa_pairs_removed: number
  errors: string[]
}

export interface UploadStartResponse {
  job_id: string
  status: string
}

export interface UploadStatusResponse {
  job_id: string
  status: 'queued' | 'parsing' | 'dedup' | 'processing' | 'embedding' | 'committing' | 'complete' | 'failed'
  phase: string
  progress: number
  detail: string
  result: UploadResponse | null
  error: string | null
}

// ── Admin: Rotate Key ──
export interface RotateKeyResponse {
  id: string
  new_api_key: string
}

// ── Admin: Q&A Editor ──
export interface QACreateRequest {
  question: string
  answer: string
}

export interface QACreateResponse {
  message: string
  qa_pair_id: string
  topic_id: string
  combined_hash: string
  review_status: string
}

export interface TopicSuggestionRequest {
  question: string
  answer?: string
}

export interface TopicSuggestionItem {
  topic_id: string
  topic_name: string
  semantic_path: string | null
  confidence: number
  top_match_question: string
  top_match_similarity: number
}

export interface TopicSuggestionResponse {
  suggestions: TopicSuggestionItem[]
  unsorted_topic_id: string
}

export interface QAEditRequest {
  new_question: string
  new_answer: string
}

export interface QADeleteRequest {
  qa_pair_ids: string[]
}

export interface TopicListItem {
  id: string
  topic_index: number
  topic_name: string
  semantic_path: string | null
  original_url: string | null
  qa_count: number
  archived_count: number
  status: 'draft' | 'published' | 'archived'
  reviewed_at: string | null
}

export interface QAPairItem {
  id: string
  qa_index: number
  question: string
  answer: string
  is_bucketed: boolean
  bucket_id: string | null
  combined_hash: string
  review_status: 'approved' | 'pending' | 'rejected'
}

export interface TopicDetail {
  id: string
  topic_index: number
  topic_name: string
  semantic_path: string | null
  original_url: string | null
  status: 'draft' | 'published' | 'archived'
  reviewed_at: string | null
  archived_count: number
  qa_pairs: QAPairItem[]
}

export interface QAEditResponse {
  message: string
  qa_pair_id: string
  old_hash: string
  new_hash: string
  re_embedded: boolean
}

export interface QADeleteResponse {
  message: string
  deleted_count: number
}

// ── Topic Status ──
export interface TopicStatusRequest {
  status: 'draft' | 'published' | 'archived'
}

// ── Freshness Review ──
export interface TopicReviewResponse {
  message: string
  topic_id: string
  reviewed_at: string
}

// ── QA Review Status ──
export interface QAReviewRequest {
  review_status: 'approved' | 'pending' | 'rejected'
}

export interface QAReviewResponse {
  message: string
  qa_pair_id: string
  review_status: string
}

export interface QABulkReviewRequest {
  qa_pair_ids: string[]
  review_status: 'approved' | 'pending' | 'rejected'
}

export interface QABulkReviewResponse {
  message: string
  updated_count: number
  review_status: string
}

export interface BulkArchiveRequest {
  topic_ids: string[]
  qa_pair_ids: string[]
}

export interface BulkArchiveResponse {
  message: string
  topics_archived: number
  qa_pairs_archived: number
}

// ── Audit Log ──
export interface AuditLogItem {
  id: string
  action: string
  entity_type: string
  entity_id: string
  details: string | null
  created_at: string
}

export interface AuditLogResponse {
  items: AuditLogItem[]
  total: number
  page: number
  page_size: number
}

// ── Chat Feedback ──
export interface FeedbackRequest {
  conversation_id: string
  rating: -1 | 1
}

export interface FeedbackResponse {
  message: string
  conversation_id: string
  rating: number
}

export interface FeedbackStatsResponse {
  total: number
  thumbs_up: number
  thumbs_down: number
  satisfaction_rate: number
}

export interface FeedbackDetailItem {
  feedback_id: string
  conversation_id: string
  rating: number
  user_question: string
  bot_answer: string
  confidence: number
  source_topic: string | null
  feedback_at: string
  conversation_at: string
}

export interface FeedbackDetailResponse {
  items: FeedbackDetailItem[]
  total: number
}

// ── Password Login ──
export interface PasswordLoginRequest {
  password: string
}

export interface PasswordLoginResponse {
  client_api_key: string
  client_name: string
  client_id: string
  admin_api_key: string
}

// ── Chat ──
export interface ChatRequest {
  question: string
  session_id?: string
  include_sources?: boolean
}

export interface SourceCandidate {
  rank: number
  qa_id: string
  topic_id: string
  question: string
  answer_preview: string
  source_topic: string | null
  similarity: number
  is_selected: boolean
}

export interface ChatResponse {
  answer: string
  confidence: number
  conversation_id: string | null
  source_topic: string | null
  source_url: string | null
  session_id: string
  matched_qa_id: string | null
  matched_topic_id: string | null
  sources: SourceCandidate[]
}

// ── Conversations ──
export interface ConversationItem {
  id: string
  user_question: string
  bot_answer: string
  confidence: number
  source_topic: string | null
  source_url: string | null
  created_at: string
}

export interface ConversationHistory {
  session_id: string
  messages: ConversationItem[]
  total: number
  page: number
  page_size: number
}

// ── Health ──
export interface HealthResponse {
  status: string
  database: string
}

// ── Semantic Search ──
export interface SemanticMatchItem {
  qa_id: string
  question: string
  answer_preview: string
  similarity: number
}

export interface SemanticTopicGroup {
  topic_id: string
  topic_name: string
  confidence: number
  matches: SemanticMatchItem[]
}

export interface SemanticSearchResponse {
  query: string
  total_matches: number
  highlight_terms: string[]
  results: SemanticTopicGroup[]
}

// ── Archived Items ──
export interface ArchivedQAPairItem {
  id: string
  question: string
  answer: string
  topic_id: string
  topic_name: string
}

export interface ArchivedItemsResponse {
  total: number
  items: ArchivedQAPairItem[]
}

export interface BulkRestoreRequest {
  qa_pair_ids: string[]
}

export interface BulkRestoreResponse {
  message: string
  restored_count: number
}
