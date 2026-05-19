import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

export async function startConversion(file, conversionType) {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('conversion_type', conversionType)
  const { data } = await api.post('/convert', formData)
  return data.task_id
}

export async function getStatus(taskId) {
  const { data } = await api.get(`/status/${taskId}`)
  return data
}

export function getDownloadUrl(taskId) {
  return `/api/download/${taskId}`
}
