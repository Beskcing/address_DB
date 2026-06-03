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

export function getAddressStats() {
  return request.get<AddressStats>('/address/stats')
}
