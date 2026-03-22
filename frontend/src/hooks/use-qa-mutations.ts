import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../lib/api-client'
import { API } from '../lib/constants'
import { useAuthStore } from '../stores/auth-store'
import type {
  QAEditRequest,
  QAEditResponse,
  QADeleteRequest,
  QADeleteResponse,
  QAReviewRequest,
  QAReviewResponse,
  TopicStatusRequest,
  TopicReviewResponse,
  BulkArchiveRequest,
  BulkArchiveResponse,
  QABulkReviewRequest,
  QABulkReviewResponse,
  QACreateRequest,
  QACreateResponse,
} from '../types/api'

export function useEditQA() {
  const clientId = useAuthStore((s) => s.clientId)
  const qc = useQueryClient()

  return useMutation({
    mutationFn: ({ qaId, body }: { qaId: string; body: QAEditRequest }) =>
      api.put<QAEditResponse>(API.QA_EDIT(clientId, qaId), body, 'admin'),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['topic-detail'] })
      qc.invalidateQueries({ queryKey: ['topics'] })
    },
  })
}

export function useDeleteQA() {
  const clientId = useAuthStore((s) => s.clientId)
  const qc = useQueryClient()

  return useMutation({
    mutationFn: (body: QADeleteRequest) =>
      api.post<QADeleteResponse>(API.QA_DELETE(clientId), body, 'admin'),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['topic-detail'] })
      qc.invalidateQueries({ queryKey: ['topics'] })
    },
  })
}

export function useUpdateQAReview() {
  const clientId = useAuthStore((s) => s.clientId)
  const qc = useQueryClient()

  return useMutation({
    mutationFn: ({ qaId, body }: { qaId: string; body: QAReviewRequest }) =>
      api.patch<QAReviewResponse>(API.QA_REVIEW(clientId, qaId), body, 'admin'),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['topic-detail'] })
    },
  })
}

export function useUpdateTopicStatus() {
  const clientId = useAuthStore((s) => s.clientId)
  const qc = useQueryClient()

  return useMutation({
    mutationFn: ({ topicId, body }: { topicId: string; body: TopicStatusRequest }) =>
      api.patch<{ message: string }>(API.TOPIC_STATUS(clientId, topicId), body, 'admin'),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['topics'] })
      qc.invalidateQueries({ queryKey: ['topic-detail'] })
    },
  })
}

export function useBulkArchive() {
  const clientId = useAuthStore((s) => s.clientId)
  const qc = useQueryClient()

  return useMutation({
    mutationFn: (body: BulkArchiveRequest) =>
      api.post<BulkArchiveResponse>(API.BULK_ARCHIVE(clientId), body, 'admin'),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['topics'] })
      qc.invalidateQueries({ queryKey: ['topic-detail'] })
      qc.invalidateQueries({ queryKey: ['archived'] })
    },
  })
}

export function useBulkReview() {
  const clientId = useAuthStore((s) => s.clientId)
  const qc = useQueryClient()

  return useMutation({
    mutationFn: (body: QABulkReviewRequest) =>
      api.patch<QABulkReviewResponse>(API.QA_BULK_REVIEW(clientId), body, 'admin'),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['topic-detail'] })
    },
  })
}

export function useCreateQA() {
  const clientId = useAuthStore((s) => s.clientId)
  const qc = useQueryClient()

  return useMutation({
    mutationFn: ({ topicId, body }: { topicId: string; body: QACreateRequest }) =>
      api.post<QACreateResponse>(API.TOPIC_QA_PAIRS(clientId, topicId), body, 'admin'),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['topic-detail'] })
      qc.invalidateQueries({ queryKey: ['topics'] })
    },
  })
}

export function useMarkReviewed() {
  const clientId = useAuthStore((s) => s.clientId)
  const qc = useQueryClient()

  return useMutation({
    mutationFn: (topicId: string) =>
      api.post<TopicReviewResponse>(API.TOPIC_REVIEW(clientId, topicId), undefined, 'admin'),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['topics'] })
      qc.invalidateQueries({ queryKey: ['topic-detail'] })
    },
  })
}
