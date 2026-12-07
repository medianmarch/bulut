from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth_utils import create_access_token, get_current_user, hash_password, verify_password
from app.config import settings
from app.database import get_db
from app.models import (
    Flight,
    FlightMetric,
    FlightPhase,
    TelemetryAnomaly,
    User,
    Vehicle,
)
from app.schemas import TokenResponse, UserCreate, UserLogin, UserOut
from app.services.sample_generator import write_synthetic_csv
from app.services.telemetry_analyzer import analyze_telemetry_csv

router = APIRouter(prefix="/api/auth", tags=["auth"])

DEMO_EMAIL = "demo@aviyonik.edu.tr"
DEMO_PASSWORD = "DemoUser2026!"


def _seed_demo_data(db: Session, user: User) -> None:
    """Demo kullanicisi icin ornek hava araci ve analiz edilmis ucus olusturur."""
    existing_vehicles = db.scalars(select(Vehicle).where(Vehicle.user_id == user.id)).all()
    if existing_vehicles:
        return

    rocket = Vehicle(
        user_id=user.id,
        name="KOU-ATILIM-01 Roketi",
        vehicle_type="ROCKET",
        dry_mass_kg=14.2,
        description="Yuksek irtifa aviyonik test roketi (Cift parasutlu kurtarma).",
    )
    uav = Vehicle(
        user_id=user.id,
        name="KOU-GOZCU Sabit Kanat IHA",
        vehicle_type="UAV_FIXED",
        dry_mass_kg=4.8,
        description="Otonom haritalama ve atmosferik telemetri IHA platformu.",
    )
    db.add(rocket)
    db.add(uav)
    db.commit()
    db.refresh(rocket)

    demo_filename = f"demo_{uuid4().hex[:8]}.csv"
    demo_path = Path(settings.UPLOAD_DIR) / demo_filename
    write_synthetic_csv(demo_path, num_rows=1800, profile="rocket", inject_anomalies=True, seed=101)
    result = analyze_telemetry_csv(demo_path)

    flight = Flight(
        user_id=user.id,
        vehicle_id=rocket.id,
        title="ATILIM-01 Tuz Golu Test Ucusu (Ornek)",
        original_filename="ornek_roket_ucusu_standart.csv",
        stored_path=str(demo_path),
        row_count=result["row_count"],
        sample_rate_hz=result["sample_rate_hz"],
        column_mapping=result["resolved_mapping"],
        status="COMPLETED",
        processing_time_ms=12.4,
        processed_by_container=settings.CONTAINER_ID,
    )
    db.add(flight)
    db.flush()

    m = result["metrics"]
    db.add(
        FlightMetric(
            flight_id=flight.id,
            apogee_altitude_m=m["apogee_altitude_m"],
            apogee_asl_m=m["apogee_asl_m"],
            apogee_time_s=m["apogee_time_s"],
            max_velocity_ms=m["max_velocity_ms"],
            max_descent_rate_ms=m["max_descent_rate_ms"],
            avg_recovery_descent_ms=m["avg_recovery_descent_ms"],
            max_accel_g=m["max_accel_g"],
            min_accel_g=m["min_accel_g"],
            flight_duration_s=m["flight_duration_s"],
            min_pressure_hpa=m["min_pressure_hpa"],
            max_temp_c=m["max_temp_c"],
            has_gps=m["has_gps"],
            downsampled_series=m["downsampled_series"],
        )
    )
    for ph in result["phases"]:
        db.add(FlightPhase(flight_id=flight.id, **ph))
    for an in result["anomalies"]:
        db.add(TelemetryAnomaly(flight_id=flight.id, **an))
    db.commit()


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)) -> TokenResponse:
    email_norm = payload.email.strip().lower()
    existing = db.scalar(select(User).where(User.email == email_norm))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bu e-posta adresi zaten kayitli.",
        )

    user = User(
        email=email_norm,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)) -> TokenResponse:
    email_norm = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email_norm))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-posta veya sifre hatali.",
        )

    token = create_access_token(user.id, user.email)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/demo", response_model=TokenResponse)
def demo_login(db: Session = Depends(get_db)) -> TokenResponse:
    """Tek tikla demo kullanici oturumu acar ve ilk seferde ornek veri olusturur."""
    user = db.scalar(select(User).where(User.email == DEMO_EMAIL))
    if user is None:
        user = User(
            email=DEMO_EMAIL,
            full_name="Demo Aviyonik Muhendisi",
            password_hash=hash_password(DEMO_PASSWORD),
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    _seed_demo_data(db, user)
    token = create_access_token(user.id, user.email)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(current_user)
