from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
SAMPLE_DIR = ROOT_DIR / "sample_data"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    tmp_dir = tmp_path_factory.mktemp("test_env")
    os.environ["DATABASE_URL"] = f"sqlite:///{(tmp_dir / 'test_telemetry.db').as_posix()}"
    os.environ["UPLOAD_DIR"] = str(tmp_dir / "uploads")
    os.environ["JWT_SECRET"] = "test-secret-key"

    # Config/database modullerini test ortamiyla yukle
    from app.database import init_db
    from app.main import app

    init_db()
    with TestClient(app) as tc:
        yield tc


def test_health_and_worker_header(client: TestClient) -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "container_id" in data
    assert "X-Worker-Container" in resp.headers


def test_auth_protection_and_register_login(client: TestClient) -> None:
    unauth = client.get("/api/flights")
    assert unauth.status_code == 401

    reg = client.post(
        "/api/auth/register",
        json={
            "email": "testpilot@kou.edu.tr",
            "full_name": "Test Pilotu",
            "password": "Password123!",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    assert token

    login = client.post(
        "/api/auth/login",
        json={"email": "testpilot@kou.edu.tr", "password": "Password123!"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["email"] == "testpilot@kou.edu.tr"


def test_demo_login_and_vehicle_crud(client: TestClient) -> None:
    demo = client.post("/api/auth/demo")
    assert demo.status_code == 200
    token = demo.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    flights = client.get("/api/flights", headers=headers)
    assert flights.status_code == 200
    assert len(flights.json()) >= 1

    created = client.post(
        "/api/vehicles",
        headers=headers,
        json={
            "name": "Test-IHA-01",
            "vehicle_type": "UAV_ROTARY",
            "dry_mass_kg": 3.4,
            "description": "Test araci",
        },
    )
    assert created.status_code == 201
    vid = created.json()["id"]

    listed = client.get("/api/vehicles", headers=headers)
    assert any(v["id"] == vid for v in listed.json())

    deleted = client.delete(f"/api/vehicles/{vid}", headers=headers)
    assert deleted.status_code == 204


def test_synthetic_analyzer_accuracy_and_anomalies(tmp_path: Path) -> None:
    from app.services.sample_generator import generate_synthetic_flight_df
    from app.services.telemetry_analyzer import analyze_telemetry_csv

    # Bilinen gercek tepe noktasini (gurultusuz/anomalisiz) olc
    df_clean = generate_synthetic_flight_df(num_rows=1500, profile="rocket", inject_anomalies=False, seed=123)
    expected_apogee_agl = float(df_clean["altitude_m"].max() - df_clean["altitude_m"].iloc[:10].median())

    # Gurultulu ve anomalili veriyi analiz et
    df_noisy = generate_synthetic_flight_df(num_rows=1500, profile="rocket", inject_anomalies=True, seed=123)
    csv_path = tmp_path / "rocket_test.csv"
    df_noisy.to_csv(csv_path, index=False)

    result = analyze_telemetry_csv(csv_path)
    apogee_est = result["metrics"]["apogee_altitude_m"]
    rel_err = abs(apogee_est - expected_apogee_agl) / expected_apogee_agl
    assert rel_err < 0.015, f"Apogee hata orani yuksek: {rel_err:.4f}"

    phase_names = {p["phase_name"] for p in result["phases"]}
    assert {"POWERED_ASCENT", "APOGEE", "DESCENT"}.issubset(phase_names)

    anomaly_types = {a["anomaly_type"] for a in result["anomalies"]}
    assert "PACKET_DROP" in anomaly_types
    assert "SENSOR_SPIKE" in anomaly_types


def test_preview_turkish_csv_and_upload_flow(client: TestClient) -> None:
    demo = client.post("/api/auth/demo")
    token = demo.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    tr_csv = SAMPLE_DIR / "ornek_turkce_ozel_sutunlar.csv"
    assert tr_csv.exists()

    with open(tr_csv, "rb") as f:
        prev = client.post(
            "/api/flights/preview-columns",
            headers=headers,
            files={"file": (tr_csv.name, f, "text/csv")},
        )
    assert prev.status_code == 200
    prev_data = prev.json()
    assert prev_data["delimiter"] == ";"
    assert prev_data["suggested_mapping"]["time"] == "zaman_ms"
    assert prev_data["suggested_mapping"]["altitude"] == "baro_yukseklik_m"

    with open(tr_csv, "rb") as f:
        up = client.post(
            "/api/flights/upload",
            headers=headers,
            data={
                "title": "Turkce Ozel Sutun Testi",
                "column_mapping_json": json.dumps(prev_data["suggested_mapping"]),
            },
            files={"file": (tr_csv.name, f, "text/csv")},
        )
    assert up.status_code == 201
    detail = up.json()
    assert detail["metric"]["apogee_altitude_m"] > 1000.0
    assert detail["metric"]["has_gps"] is True

    exp = client.get(f"/api/flights/{detail['id']}/export-json", headers=headers)
    assert exp.status_code == 200
    assert exp.json()["id"] == detail["id"]

    # Temizlik
    client.delete(f"/api/flights/{detail['id']}", headers=headers)


def test_pressure_only_isa_altitude_derivation(client: TestClient) -> None:
    demo = client.post("/api/auth/demo")
    token = demo.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    press_csv = SAMPLE_DIR / "ornek_sadece_basinc_iha.csv"
    assert press_csv.exists()

    with open(press_csv, "rb") as f:
        up = client.post(
            "/api/flights/upload",
            headers=headers,
            data={"title": "Basinctan Irtifa Turetme Testi"},
            files={"file": (press_csv.name, f, "text/csv")},
        )
    assert up.status_code == 201
    detail = up.json()
    # IHA profili yaklasik 420-438m tepe noktasina cikar
    assert 380.0 <= detail["metric"]["apogee_altitude_m"] <= 480.0

    client.delete(f"/api/flights/{detail['id']}", headers=headers)
