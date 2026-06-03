import request from './request'

export interface UploadResponse {
  task_id: number
  status: string
}

export interface TaskStatus {
  id: number
  filename: string
  status: string
  total_rows: number
  success_rows: number
  error_rows: number
  error_detail: Array<{ row: number; reason: string }> | null
  result_file: string | null
  created_at: string
  updated_at: string
}

export function uploadFile(file: File) {
  const formData = new FormData()
  formData.append('file', file)
  return request.post<UploadResponse>('/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export function getTaskStatus(taskId: number) {
  return request.get<TaskStatus>(`/upload/${taskId}`)
}
