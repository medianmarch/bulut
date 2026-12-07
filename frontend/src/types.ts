export interface User {
  id: number
  email: string
  full_name: string
  created_at: string
}

export interface AuthResponse {
  access_token: string
  token_type: string
  user: User
}

export type VehicleType = 'ROCKET' | 'UAV_FIXED' | 'UAV_ROTARY'

export interface Vehicle {
  id: number
  user_id: number
  name: string
  vehicle_type: VehicleType
  dry_mass_kg: number | null
  description: string | null
  created_at: string
}

export interface TelemetryPoint {
  t: number
  alt_raw: number
  alt: number
  vz: number
  accel_g: number
  pressure?: number
  temp?: number
  lat?: number
  lon?: number
}

export interface FlightPhase {
  id: number
  phase_name: string
  start_time_s: number
  end_time_s: number
  start_alt_m: number
  end_alt_m: number
}

export interface TelemetryAnomaly {
  id: number
  anomaly_type: string
  severity: 'INFO' | 'WARNING' | 'CRITICAL' | string
  timestamp_s: number
  description: string
}

export interface FlightMetric {
  apogee_altitude_m: number
  apogee_asl_m: number
  apogee_time_s: number
  max_velocity_ms: number
  max_descent_rate_ms: number
  avg_recovery_descent_ms: number
  max_accel_g: number
  min_accel_g: number
  flight_duration_s: number
  min_pressure_hpa: number | null
  max_temp_c: number | null
  has_gps: boolean
  downsampled_series: TelemetryPoint[]
}

export interface FlightSummary {
  id: number
  title: string
  vehicle_id: number | null
  vehicle_name: string | null
  original_filename: string
  row_count: number
  sample_rate_hz: number
  status: string
  processing_time_ms: number
  processed_by_container: string
  uploaded_at: string
  apogee_altitude_m: number | null
  max_velocity_ms: number | null
  max_accel_g: number | null
  flight_duration_s: number | null
  anomaly_count: number
}

export interface FlightDetail {
  id: number
  user_id: number
  vehicle_id: number | null
  vehicle: Vehicle | null
  title: string
  original_filename: string
  row_count: number
  sample_rate_hz: number
  column_mapping: Record<string, string | null> | null
  status: string
  processing_time_ms: number
  processed_by_container: string
  uploaded_at: string
  metric: FlightMetric | null
  phases: FlightPhase[]
  anomalies: TelemetryAnomaly[]
}

export interface ColumnPreviewResponse {
  delimiter: string
  columns: string[]
  suggested_mapping: Record<string, string | null>
  sample_rows: Record<string, string>[]
  estimated_rows: number
}
