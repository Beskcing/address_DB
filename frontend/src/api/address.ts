import request from './request'

export interface AddressQuery {
  keyword: string
  page?: number
  page_size?: number
}

export interface AddressItem {
  id: number
  unit_name: string
  province: string
  city: string
  district: string
  detail_address: string
  full_address: string
  status: number
}

export interface PageResult<T> {
  total: number
  items: T[]
}

export interface AddressStats {
  total_count: number
  active_count: number
}

export function queryAddresses(params: AddressQuery) {
  return request.post<PageResult<AddressItem>>('/address/query', params)
}

/** 公开查询（无需登录），返回随机最多100条 */
export function queryAddressesPublic(keyword: string = '') {
  return request.get<AddressItem[]>('/address/public', { params: { keyword } })
}

export function getAddressStats() {
  return request.get<AddressStats>('/address/stats')
}

export interface BatchQueryResult {
  keyword: string
  items: AddressItem[]
  total: number
}

export function batchQueryAddresses(keywords: string[]) {
  return request.post<BatchQueryResult[]>('/address/batch-query', { keywords })
}
