from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)

    vehicles: Mapped[list["Vehicle"]] = relationship(
        "Vehicle", back_populates="owner", cascade="all, delete-orphan"
    )
    flights: Mapped[list["Flight"]] = relationship(
        "Flight", back_populates="owner", cascade="all, delete-orphan"
    )


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    vehicle_type: Mapped[str] = mapped_column(String(32), nullable=False, default="ROCKET")
    dry_mass_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)

    owner: Mapped["User"] = relationship("User", back_populates="vehicles")
    flights: Mapped[list["Flight"]] = relationship("Flight", back_populates="vehicle")


class Flight(Base):
    __tablename__ = "flights"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    vehicle_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("vehicles.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(512), nullable=False)
    row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sample_rate_hz: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    column_mapping: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="UPLOADED")
    processing_time_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    processed_by_container: Mapped[str] = mapped_column(String(128), nullable=False, default="local")
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)

    owner: Mapped["User"] = relationship("User", back_populates="flights")
    vehicle: Mapped["Vehicle | None"] = relationship("Vehicle", back_populates="flights")
    metric: Mapped["FlightMetric | None"] = relationship(
        "FlightMetric", back_populates="flight", uselist=False, cascade="all, delete-orphan"
    )
    phases: Mapped[list["FlightPhase"]] = relationship(
        "FlightPhase", back_populates="flight", cascade="all, delete-orphan", order_by="FlightPhase.start_time_s"
    )
    anomalies: Mapped[list["TelemetryAnomaly"]] = relationship(
        "TelemetryAnomaly", back_populates="flight", cascade="all, delete-orphan", order_by="TelemetryAnomaly.timestamp_s"
    )


class FlightMetric(Base):
    __tablename__ = "flight_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    flight_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("flights.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    apogee_altitude_m: Mapped[float] = mapped_column(Float, nullable=False)
    apogee_asl_m: Mapped[float] = mapped_column(Float, nullable=False)
    apogee_time_s: Mapped[float] = mapped_column(Float, nullable=False)
    max_velocity_ms: Mapped[float] = mapped_column(Float, nullable=False)
    max_descent_rate_ms: Mapped[float] = mapped_column(Float, nullable=False)
    avg_recovery_descent_ms: Mapped[float] = mapped_column(Float, nullable=False)
    max_accel_g: Mapped[float] = mapped_column(Float, nullable=False)
    min_accel_g: Mapped[float] = mapped_column(Float, nullable=False)
    flight_duration_s: Mapped[float] = mapped_column(Float, nullable=False)
    min_pressure_hpa: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_temp_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    has_gps: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    downsampled_series: Mapped[list[dict]] = mapped_column(JSON, nullable=False)

    flight: Mapped["Flight"] = relationship("Flight", back_populates="metric")


class FlightPhase(Base):
    __tablename__ = "flight_phases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    flight_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("flights.id", ondelete="CASCADE"), nullable=False, index=True
    )
    phase_name: Mapped[str] = mapped_column(String(40), nullable=False)
    start_time_s: Mapped[float] = mapped_column(Float, nullable=False)
    end_time_s: Mapped[float] = mapped_column(Float, nullable=False)
    start_alt_m: Mapped[float] = mapped_column(Float, nullable=False)
    end_alt_m: Mapped[float] = mapped_column(Float, nullable=False)

    flight: Mapped["Flight"] = relationship("Flight", back_populates="phases")


class TelemetryAnomaly(Base):
    __tablename__ = "telemetry_anomalies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    flight_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("flights.id", ondelete="CASCADE"), nullable=False, index=True
    )
    anomaly_type: Mapped[str] = mapped_column(String(48), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    timestamp_s: Mapped[float] = mapped_column(Float, nullable=False)
    description: Mapped[str] = mapped_column(String(512), nullable=False)

    flight: Mapped["Flight"] = relationship("Flight", back_populates="anomalies")
