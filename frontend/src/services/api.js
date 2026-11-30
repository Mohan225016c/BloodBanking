import axios from 'axios'

export const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000/api'
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 10000,
})

function responseData(response) {
  return response.data?.data ?? response.data
}

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

export async function searchBlood({ bloodGroup, component }) {
  const response = await api.get('/blood/availability', { params: { blood_group: bloodGroup, component } })
  return responseData(response)
}

export async function getVerifiedHospitals() {
  const response = await api.get('/hospitals/verified')
  return responseData(response)
}

export async function getRequests() {
  const response = await api.get('/requests')
  return responseData(response)
}

export async function updateRequestStatus(requestId, status, decisionNote = '') {
  const response = await api.put(`/requests/${requestId}/status`, { status, decision_note: decisionNote })
  return responseData(response)
}

export async function createBloodRequest(request) {
  const response = await api.post('/requests', request)
  return responseData(response)
}

export async function getNotifications() {
  return responseData(await api.get('/notifications'))
}

export async function markNotificationRead(notificationId) {
  return responseData(await api.put(`/notifications/${notificationId}/read`))
}

export async function getAdminReport({ startDate, endDate }) {
  return responseData(await api.get('/admin/reports', {
    params: { start_date: startDate, end_date: endDate },
  }))
}

export async function getAppointments() {
  return responseData(await api.get('/appointments'))
}

export async function createAppointment(appointment) {
  return responseData(await api.post('/appointments', appointment))
}

export async function updateAppointment(appointmentId, changes) {
  return responseData(await api.put(`/appointments/${appointmentId}`, changes))
}

export async function signIn(credentials) {
  const { data } = await api.post('/auth/login', credentials)
  if (data.access_token) localStorage.setItem('access_token', data.access_token)
  return data
}

export async function signOut() {
  try {
    await api.post('/auth/logout')
  } catch (error) {
    if (error.response?.status !== 401) throw error
  }
  localStorage.removeItem('access_token')
}

export async function signUp(details) {
  return responseData(await api.post('/auth/register', details))
}

export async function getProfile() {
  return responseData(await api.get('/auth/profile'))
}

export async function updateProfile(profile) {
  return responseData(await api.put('/auth/profile', profile))
}

export async function changePassword(passwords) {
  return responseData(await api.put('/auth/change-password', passwords))
}

export async function uploadProfilePhoto(photo) {
  const formData = new FormData()
  formData.append('photo', photo)
  const response = await api.post('/auth/profile/photo', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return responseData(response)
}

export async function searchNearbyLocations({ latitude, longitude, radius = 10 }) {
  return responseData(await api.get('/locations/nearby', {
    params: { latitude, longitude, radius },
  }))
}

export async function searchLocationsByCity({ city, pincode, radius = 10 }) {
  return responseData(await api.get('/locations/search', {
    params: { city, pincode: pincode || undefined, radius },
  }))
}

export async function getLocationDetails(locationId, osmType = 'node') {
  return responseData(await api.get(`/locations/${locationId}`, { params: { osm_type: osmType } }))
}

export function getProfilePhotoUrl(profilePhoto) {
  if (!profilePhoto) return null
  try {
    const apiOrigin = new URL(API_BASE_URL, window.location.origin).origin
    return new URL(profilePhoto, apiOrigin).toString()
  } catch {
    return null
  }
}

export async function getAdminDonors() {
  return responseData(await api.get('/donors'))
}

export async function deactivateDonor(donorId) {
  return responseData(await api.delete(`/donors/${donorId}`))
}

export async function getAdminRecipients() {
  return responseData(await api.get('/recipients'))
}

export async function deactivateRecipient(recipientId) {
  return responseData(await api.delete(`/recipients/${recipientId}`))
}

export async function getAdminHospitals() {
  return responseData(await api.get('/hospitals'))
}

export async function updateHospital(hospitalId, changes) {
  return responseData(await api.put(`/hospitals/${hospitalId}`, changes))
}

export async function getAdminDonations() {
  return responseData(await api.get('/donations'))
}

export async function getDonations() {
  return responseData(await api.get('/donations'))
}

export async function reviewDonation(donationId, changes) {
  return responseData(await api.put(`/donations/${donationId}`, changes))
}

export async function createDonation(donation) {
  return responseData(await api.post('/donations', donation))
}

export async function getAdminInventory() {
  return responseData(await api.get('/blood', { params: { include_unavailable: 'true' } }))
}

export async function addInventoryBatch(batch) {
  return responseData(await api.post('/blood', batch))
}

export async function reviewInventoryBatch(batchId, changes) {
  return responseData(await api.put(`/blood/${batchId}`, changes))
}

export async function getDashboard(role = 'admin') {
  const path = role === 'admin' ? '/admin/dashboard' : `/dashboard/${role}`
  return responseData(await api.get(path))
}

export default api
