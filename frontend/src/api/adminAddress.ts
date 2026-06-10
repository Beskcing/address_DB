import request from './request'
import type { AddressItem } from './address'

export interface AddressCreate {
  unit_name: string
  province: string
  city: string
  district: string
  detail_address: string
}

export interface AddressUpdate {
  unit_name?: string
  province?: string
  city?: string
  district?: string
  detail_address?: string
  status?: number
}

export interface PageResult<T> {
  total: number
  items: T[]
}

export function getAddressList(params: { keyword?: string; page?: number; page_size?: number }) {
  return request.get<PageResult<AddressItem>>('/admin/address/list', { params })
}

export function getAddressDetail(id: number) {
  return request.get<AddressItem>(`/admin/address/${id}`)
}

export function createAddress(data: AddressCreate) {
  return request.post<AddressItem>('/admin/address', data)
}

export function updateAddress(id: number, data: AddressUpdate) {
  return request.put<AddressItem>(`/admin/address/${id}`, data)
}

export function deleteAddress(id: number) {
  return request.delete(`/admin/address/${id}`)
}

export function batchDeleteAddress(ids: number[]) {
  return request.post('/admin/address/batch-delete', { ids })
}

export function batchUpdateAddress(ids: number[], data: AddressUpdate) {
  return request.post('/admin/address/batch-update', { ids, ...data })
}
