import axios from 'axios'

const http = axios.create({ baseURL: '/api' })

export const extractText = (text) => http.post('/ai/extract-text', { text })

export const extractFile = (file) => {
  const form = new FormData()
  form.append('file', file)
  return http.post('/ai/extract-file', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export const createComplaint = (fields) => http.post('/complaints', fields)

export const updateComplaint = (id, fields) => http.put(`/complaints/${id}`, fields)

export const listComplaints = () => http.get('/complaints')

export const analyzeComplaint = (complaintId) => http.post('/ai/analyze', { complaint_id: complaintId })

export const chat = (complaintId, message) =>
  http.post('/ai/chat', { complaint_id: complaintId, message })
