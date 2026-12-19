const API_URL = import.meta.env.VITE_API_URL || ''

export async function api(path, method = 'GET', body) {
  const token = sessionStorage.getItem('marketintel-token')
  const response = await fetch(`${API_URL}/api/v1${path}`, {
    method,
    headers: { ...(body !== undefined ? {'Content-Type': 'application/json'} : {}), ...(token ? {Authorization: `Bearer ${token}`} : {}) },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  const payload = await response.json()
  if (!response.ok) throw new Error(typeof payload.detail === 'string' ? payload.detail : JSON.stringify(payload.detail || payload))
  return payload
}

export const getDashboard = () => api('/dashboard')
