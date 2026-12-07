import type {
  AuthResponse,
  ColumnPreviewResponse,
  FlightDetail,
  FlightSummary,
  User,
  Vehicle,
  VehicleType,
} from '../types'

const TOKEN_KEY = 'telemetry_portal_token'
const USER_KEY = 'telemetry_portal_user'

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function getStoredUser(): User | null {
  const raw = localStorage.getItem(USER_KEY)
  if (!raw) return null
  try {
    return JSON.parse(raw) as User
  } catch {
    return null
  }
}

export function saveAuth(auth: AuthResponse): void {
  localStorage.setItem(TOKEN_KEY, auth.access_token)
  localStorage.setItem(USER_KEY, JSON.stringify(auth.user))
}

export function clearAuth(): void {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getStoredToken()
  const headers = new Headers(init.headers)
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }
  if (!(init.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const res = await fetch(path, { ...init, headers })
  if (res.status === 401) {
    clearAuth()
  }
  if (!res.ok) {
    let detail = `Sunucu hatasi (${res.status})`
    try {
      const errData = await res.json()
      if (errData?.detail) detail = String(errData.detail)
    } catch {
      // yoksay
    }
    throw new Error(detail)
  }
  if (res.status === 204) {
    return undefined as T
  }
  return (await res.json()) as T
}

export const api = {
  login: (email: string, password: string) =>
    apiFetch<AuthResponse>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),

  register: (email: string, full_name: string, password: string) =>
    apiFetch<AuthResponse>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, full_name, password }),
    }),

  demoLogin: () =>
    apiFetch<AuthResponse>('/api/auth/demo', {
      method: 'POST',
    }),

  listVehicles: () => apiFetch<Vehicle[]>('/api/vehicles'),

  createVehicle: (payload: {
    name: string
    vehicle_type: VehicleType
    dry_mass_kg: number | null
    description: string | null
  }) =>
    apiFetch<Vehicle>('/api/vehicles', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  deleteVehicle: (id: number) =>
    apiFetch<void>(`/api/vehicles/${id}`, { method: 'DELETE' }),

  listFlights: () => apiFetch<FlightSummary[]>('/api/flights'),

  getFlight: (id: number) => apiFetch<FlightDetail>(`/api/flights/${id}`),

  deleteFlight: (id: number) =>
    apiFetch<void>(`/api/flights/${id}`, { method: 'DELETE' }),

  previewColumns: (file: File) => {
    const fd = new FormData()
    fd.append('file', file)
    return apiFetch<ColumnPreviewResponse>('/api/flights/preview-columns', {
      method: 'POST',
      body: fd,
    })
  },

  uploadFlight: (params: {
    file: File
    title: string
    vehicleId: number | null
    columnMapping: Record<string, string | null>
    smoothingWindow: number
  }) => {
    const fd = new FormData()
    fd.append('file', params.file)
    fd.append('title', params.title)
    if (params.vehicleId !== null) {
      fd.append('vehicle_id', String(params.vehicleId))
    }
    fd.append('column_mapping_json', JSON.stringify(params.columnMapping))
    fd.append('smoothing_window', String(params.smoothingWindow))
    return apiFetch<FlightDetail>('/api/flights/upload', {
      method: 'POST',
      body: fd,
    })
  },

  exportFlightJson: async (id: number) => {
    const token = getStoredToken()
    const res = await fetch(`/api/flights/${id}/export-json`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
    if (!res.ok) throw new Error('JSON disa aktarilamadi.')
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `ucus_raporu_${id}.json`
    a.click()
    URL.revokeObjectURL(url)
  },
}
