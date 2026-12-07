import json
import time
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.auth_utils import get_current_user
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
from app.schemas import (
    ColumnPreviewResponse,
    FlightDetailOut,
    FlightSummaryOut,
)
from app.services.column_mapper import preview_csv_columns
from app.services.telemetry_analyzer import analyze_telemetry_csv

router = APIRouter(prefix="/api/flights", tags=["flights"])


@router.post("/preview-columns", response_model=ColumnPreviewResponse)
async def preview_columns(
    file: UploadFile = File(...),
    _: User = Depends(get_current_user),
) -> ColumnPreviewResponse:
    """CSV dosyasinin ilk satirlarini okuyarak sutunlari ve otomatik eslestirme onerisini dondurur."""
    content = await file.read(256 * 1024)
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bos dosya yuklendi.",
        )
    try:
        preview = preview_csv_columns(content, max_rows=5)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return ColumnPreviewResponse(**preview)


@router.post("/upload", response_model=FlightDetailOut, status_code=status.HTTP_201_CREATED)
async def upload_and_analyze_flight(
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    vehicle_id: int | None = Form(default=None),
    column_mapping_json: str | None = Form(default=None),
    smoothing_window: int = Form(default=11),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FlightDetailOut:
    """Telemetri CSV dosyasini yukler, analiz eder ve sonuclari veritabanina kaydeder."""
    if vehicle_id is not None:
        vehicle = db.get(Vehicle, vehicle_id)
        if vehicle is None or vehicle.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Secilen hava araci bulunamadi.",
            )

    parsed_mapping: dict[str, str | None] | None = None
    if column_mapping_json:
        try:
            raw_map = json.loads(column_mapping_json)
            if isinstance(raw_map, dict):
                parsed_mapping = {str(k): (str(v) if v else None) for k, v in raw_map.items()}
        except json.JSONDecodeError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Sutun eslestirme JSON verisi gecersiz.",
            ) from exc

    orig_name = file.filename or "telemetri.csv"
    stored_name = f"{uuid4().hex}.csv"
    stored_path = Path(settings.UPLOAD_DIR) / stored_name

    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Yuklenen CSV dosyasi bos.",
        )
    stored_path.write_bytes(content)

    flight_title = title.strip() if title and title.strip() else Path(orig_name).stem
    flight = Flight(
        user_id=current_user.id,
        vehicle_id=vehicle_id,
        title=flight_title,
        original_filename=orig_name,
        stored_path=str(stored_path),
        status="PROCESSING",
        processed_by_container=settings.CONTAINER_ID,
    )
    db.add(flight)
    db.commit()
    db.refresh(flight)

    t0 = time.perf_counter()
    try:
        result = analyze_telemetry_csv(
            file_path=stored_path,
            column_mapping=parsed_mapping,
            smoothing_window=max(5, min(51, smoothing_window)),
        )
    except Exception as exc:
        flight.status = "FAILED"
        flight.processing_time_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    flight.row_count = result["row_count"]
    flight.sample_rate_hz = result["sample_rate_hz"]
    flight.column_mapping = result["resolved_mapping"]
    flight.status = "COMPLETED"
    flight.processing_time_ms = elapsed_ms
    flight.processed_by_container = settings.CONTAINER_ID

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

    loaded = db.scalar(
        select(Flight)
        .options(
            joinedload(Flight.vehicle),
            joinedload(Flight.metric),
            joinedload(Flight.phases),
            joinedload(Flight.anomalies),
        )
        .where(Flight.id == flight.id)
    )
    return FlightDetailOut.model_validate(loaded)


@router.get("", response_model=list[FlightSummaryOut])
def list_flights(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FlightSummaryOut]:
    flights = (
        db.scalars(
            select(Flight)
            .options(
                joinedload(Flight.vehicle),
                joinedload(Flight.metric),
                joinedload(Flight.anomalies),
            )
            .where(Flight.user_id == current_user.id)
            .order_by(Flight.uploaded_at.desc())
        )
        .unique()
        .all()
    )

    summaries: list[FlightSummaryOut] = []
    for f in flights:
        summaries.append(
            FlightSummaryOut(
                id=f.id,
                title=f.title,
                vehicle_id=f.vehicle_id,
                vehicle_name=f.vehicle.name if f.vehicle else None,
                original_filename=f.original_filename,
                row_count=f.row_count,
                sample_rate_hz=f.sample_rate_hz,
                status=f.status,
                processing_time_ms=f.processing_time_ms,
                processed_by_container=f.processed_by_container,
                uploaded_at=f.uploaded_at,
                apogee_altitude_m=f.metric.apogee_altitude_m if f.metric else None,
                max_velocity_ms=f.metric.max_velocity_ms if f.metric else None,
                max_accel_g=f.metric.max_accel_g if f.metric else None,
                flight_duration_s=f.metric.flight_duration_s if f.metric else None,
                anomaly_count=len(f.anomalies),
            )
        )
    return summaries


@router.get("/{flight_id}", response_model=FlightDetailOut)
def get_flight_detail(
    flight_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FlightDetailOut:
    flight = db.scalar(
        select(Flight)
        .options(
            joinedload(Flight.vehicle),
            joinedload(Flight.metric),
            joinedload(Flight.phases),
            joinedload(Flight.anomalies),
        )
        .where(Flight.id == flight_id, Flight.user_id == current_user.id)
    )
    if flight is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ucus kaydi bulunamadi.",
        )
    return FlightDetailOut.model_validate(flight)


@router.delete("/{flight_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_flight(
    flight_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    flight = db.get(Flight, flight_id)
    if flight is None or flight.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ucus kaydi bulunamadi.",
        )
    stored = Path(flight.stored_path)
    db.delete(flight)
    db.commit()
    if stored.exists():
        try:
            stored.unlink()
        except OSError:
            pass


@router.get("/{flight_id}/export-json")
def export_flight_json(
    flight_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    flight = get_flight_detail(flight_id=flight_id, current_user=current_user, db=db)
    payload = flight.model_dump(mode="json")
    return JSONResponse(
        content=payload,
        headers={
            "Content-Disposition": f'attachment; filename="ucus_raporu_{flight_id}.json"'
        },
    )
