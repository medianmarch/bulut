# Flight Telemetry CSV Analysis & Reporting Portal

Scalable post-flight avionics telemetry CSV analysis and web reporting portal built with **FastAPI**, **React + TypeScript**, **PostgreSQL**, **Nginx**, and **Docker Compose**.

## Key Features

- **Flexible CSV Column Mapping:** Automatically detects delimiters (`,`, `;`, `\t`) and maps English/Turkish avionics headers, with an interactive column-mapping preview before analysis.
- **Signal Processing & Apogee Detection:**
  - Derives barometric altitude from pressure via the ISO 2533 International Standard Atmosphere (ISA) equation when altitude is absent.
  - Suppresses single-point sensor spikes using Median Absolute Deviation (MAD) pre-cleaning and smooths barometric noise with a Savitzky-Golay filter.
  - Computes vertical velocity ($v_z$) and acceleration ($G$) via numerical differentiation when missing.
- **Automated Flight Phase State Machine:** Segments flights into `PAD_IDLE`, `POWERED_ASCENT`, `COASTING`, `APOGEE`, `DESCENT`, and `LANDED`.
- **Anomaly Detection:** Flags telemetry packet drops, barometric sensor spikes, and high recovery descent rates.
- **Interactive Visualization & Reporting:** Responsive Recharts plots (Raw vs. Filtered Altitude with Apogee marker, Velocity & G-Force, Pressure & Temperature, 2D GPS Track), JSON export, and print-ready PDF flight reports.
- **Horizontal Scaling Architecture:** Stateless FastAPI replicas behind an Nginx reverse proxy with isolated Docker bridge networks (`frontend_net` & internal `backend_net`) and persistent named volumes (`pg_data`, `csv_uploads`).

## Tech Stack

- **Backend:** Python 3.12+, FastAPI, Uvicorn, Pandas, NumPy, SciPy, SQLAlchemy 2, PostgreSQL 16 (SQLite fallback for local dev), PyJWT, bcrypt
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide Icons
- **Infrastructure:** Docker, Docker Compose, Nginx

## Quick Start

### 1. Docker Compose (Production / Cloud VM)

```bash
cp .env.example .env
docker compose up -d --build --scale api=2
```

Scale API workers horizontally on demand:

```bash
docker compose up -d --scale api=4
```

### 2. Local Development (Without Docker)

```bash
# Backend
python -m venv .venv
.venv/Scripts/pip install -r requirements-dev.txt
cd backend && ../.venv/Scripts/python -m uvicorn app.main:app --reload

# Frontend (in another terminal)
cd frontend && npm install && npm run dev
```

## Sample Data, Tests & Benchmarks

```bash
# Generate synthetic avionics CSV datasets
python scripts/generate_sample_csvs.py

# Run unit & integration tests
python -m pytest backend/tests -v

# Run payload scaling & concurrency benchmarks
python benchmarks/run_benchmarks.py --base-url http://127.0.0.1:8000 --runs 2 --concurrencies 1,5,10
```
