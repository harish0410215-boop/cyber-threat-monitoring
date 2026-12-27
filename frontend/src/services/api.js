export async function api(path, options = {}) {
  const token = sessionStorage.getItem('token')
  const res = await fetch(`/api${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token && { Authorization: `Bearer ${token}` })
    }
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const message = typeof data.detail === 'string' ? data.detail
      : res.status === 422 ? 'Username needs 3+ characters, password 8+.'
      : 'Server error. Is the backend running?'
    throw Object.assign(new Error(message), { status: res.status })
  }
  return data
}
