from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=6, max_length=128)


class UserLogin(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class VehicleCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    vehicle_type: Literal["ROCKET", "UAV_FIXED", "UAV_ROTARY"] = "ROCKET"
    dry_mass_kg: float | None = Field(default=None, ge=0.0)
    description: str | None = Field(default=None, max_length=500)


class VehicleOut(BaseModel):
    id: int
    user_id: int
    name: str
    vehicle_type: str
    dry_mass_kg: float | None
    description: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ColumnPreviewResponse(BaseModel):
    delimiter: str
    columns: list[str]
    suggested_mapping: dict[str, str | None]
    sample_rows: list[dict[str, Any]]
    estimated_rows: int


class FlightPhaseOut(BaseModel):
    id: int
    phase_name: str
    start_time_s: float
    end_time_s: float
    start_alt_m: float
    end_alt_m: float

    model_config = {"from_attributes": True}


class TelemetryAnomalyOut(BaseModel):
    id: int
    anomaly_type: str
    severity: str
    timestamp_s: float
    description: str

    model_config = {"from_attributes": True}


class FlightMetricOut(BaseModel):
    apogee_altitude_m: float
    apogee_asl_m: float
    apogee_time_s: float
    max_velocity_ms: float
    max_descent_rate_ms: float
    avg_recovery_descent_ms: float
    max_accel_g: float
    min_accel_g: float
    flight_duration_s: float
    min_pressure_hpa: float | None
    max_temp_c: float | None
    has_gps: bool
    downsampled_series: list[dict[str, Any]]

    model_config = {"from_attributes": True}


class FlightSummaryOut(BaseModel):
    id: int
    title: str
    vehicle_id: int | None
    vehicle_name: str | None = None
    original_filename: str
    row_count: int
    sample_rate_hz: float
    status: str
    processing_time_ms: float
    processed_by_container: str
    uploaded_at: datetime
    apogee_altitude_m: float | None = None
    max_velocity_ms: float | None = None
    max_accel_g: float | None = None
    flight_duration_s: float | None = None
    anomaly_count: int = 0


class FlightDetailOut(BaseModel):
    id: int
    user_id: int
    vehicle_id: int | None
    vehicle: VehicleOut | None = None
    title: str
    original_filename: str
    row_count: int
    sample_rate_hz: float
    column_mapping: dict[str, Any] | None
    status: str
    processing_time_ms: float
    processed_by_container: str
    uploaded_at: datetime
    metric: FlightMetricOut | None = None
    phases: list[FlightPhaseOut] = []
    anomalies: list[TelemetryAnomalyOut] = []

    model_config = {"from_attributes": True}
