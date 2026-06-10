import request from './request'

export interface BatchQueryResponse {
  task_id: number
  status: string
}

export interface BatchQueryTaskStatus {
  id: number
  filename: string
  status: string
  total_keywords: number
  matched_count: number
  unmatched_count: number
  result_file: string | null
  error_message: string | null
  created_at: string
  updated_at: string
}

export function uploadBatchQueryFile(file: File) {
  const formData = new FormData()
  formData.append('file', file)
  return request.post<BatchQueryResponse>('/batch-query/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export function getBatchQueryTaskStatus(taskId: number) {
  return request.get<BatchQueryTaskStatus>(`/batch-query/${taskId}`)
}
