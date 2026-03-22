export const API = {
  AUTH_LOGIN: '/api/v1/auth/login',
  CHAT: '/api/v1/chat',
  CHAT_FEEDBACK: '/api/v1/chat/feedback',
  FEEDBACK_STATS: '/api/v1/chat/feedback/stats',
  FEEDBACK_DETAILS: '/api/v1/chat/feedback/details',
  VERIFY_KEY: '/api/v1/verify-key',
  HEALTH: '/api/v1/health',
  CONVERSATIONS: (sessionId: string) => `/api/v1/conversations/${sessionId}`,

  // Admin
  CLIENTS: '/api/v1/admin/clients',
  CLIENT: (id: string) => `/api/v1/admin/clients/${id}`,
  UPLOAD: (clientId: string) => `/api/v1/admin/clients/${clientId}/upload`,
  UPLOAD_STATUS: (jobId: string) => `/api/v1/admin/upload-status/${jobId}`,
  ROTATE_KEY: (clientId: string) => `/api/v1/admin/clients/${clientId}/rotate-key`,

  // Topics & QA
  TOPICS: (clientId: string) => `/api/v1/admin/clients/${clientId}/topics`,
  TOPIC_DETAIL: (clientId: string, topicId: string) =>
    `/api/v1/admin/clients/${clientId}/topics/${topicId}`,
  TOPIC_STATUS: (clientId: string, topicId: string) =>
    `/api/v1/admin/clients/${clientId}/topics/${topicId}/status`,
  TOPIC_REVIEW: (clientId: string, topicId: string) =>
    `/api/v1/admin/clients/${clientId}/topics/${topicId}/review`,
  TOPIC_QA_PAIRS: (clientId: string, topicId: string) =>
    `/api/v1/admin/clients/${clientId}/topics/${topicId}/qa-pairs`,
  QA_EDIT: (clientId: string, qaId: string) =>
    `/api/v1/admin/clients/${clientId}/qa-pairs/${qaId}`,
  QA_DELETE: (clientId: string) =>
    `/api/v1/admin/clients/${clientId}/qa-pairs/delete`,
  QA_REVIEW: (clientId: string, qaId: string) =>
    `/api/v1/admin/clients/${clientId}/qa-pairs/${qaId}/review`,
  QA_BULK_REVIEW: (clientId: string) =>
    `/api/v1/admin/clients/${clientId}/qa-pairs/bulk-review`,

  // Search
  SEMANTIC_SEARCH: (clientId: string) =>
    `/api/v1/admin/clients/${clientId}/semantic-search`,
  SUGGEST_TOPIC: (clientId: string) =>
    `/api/v1/admin/clients/${clientId}/suggest-topic`,

  // Archive
  BULK_ARCHIVE: (clientId: string) =>
    `/api/v1/admin/clients/${clientId}/bulk-archive`,
  ARCHIVED: (clientId: string) =>
    `/api/v1/admin/clients/${clientId}/archived`,
  BULK_RESTORE: (clientId: string) =>
    `/api/v1/admin/clients/${clientId}/bulk-restore`,

  // Audit
  AUDIT_LOG: (clientId: string) =>
    `/api/v1/admin/clients/${clientId}/audit-log`,
} as const
