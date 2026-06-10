import request from './request'

export interface DivisionInfo {
  code: string
  name: string
  parent_code: string | null
  level: number
}

export function createDivision(data: { name: string; parent_code?: string | null }) {
  return request.post<DivisionInfo>('/admin/division', data)
}

export function updateDivision(code: string, data: { name: string }) {
  return request.put<DivisionInfo>(`/admin/division/${code}`, data)
}

export function deleteDivision(code: string) {
  return request.delete(`/admin/division/${code}`)
}
