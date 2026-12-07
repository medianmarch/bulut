"""Ornek aviyonik telemetri CSV veri setlerini ve benchmark dosyalarini uretir."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.sample_generator import generate_synthetic_flight_df  # noqa: E402


def main() -> None:
    sample_dir = ROOT_DIR / "sample_data"
    bench_dir = sample_dir / "benchmarks"
    sample_dir.mkdir(parents=True, exist_ok=True)
    bench_dir.mkdir(parents=True, exist_ok=True)

    # 1. Standart Ingilizce sutunlu roket telemetrisi (anomalili)
    df_std = generate_synthetic_flight_df(
        num_rows=2000, profile="rocket", inject_anomalies=True, seed=42
    )
    df_std.to_csv(sample_dir / "ornek_roket_ucusu_standart.csv", index=False)

    # 2. Turkce ozel sutun basliklari + milisaniye zaman + noktali virgul ayirici (Column Mapping testi)
    df_tr_base = generate_synthetic_flight_df(
        num_rows=1500, profile="rocket", inject_anomalies=True, seed=77
    )
    df_tr = df_tr_base.rename(
        columns={
            "time_s": "zaman_ms",
            "altitude_m": "baro_yukseklik_m",
            "velocity_z": "dikey_hiz_ms",
            "accel_g": "ivme_eksen_z",
            "pressure_hpa": "basinc_hpa",
            "temperature_c": "sicaklik_c",
            "latitude": "gps_enlem",
            "longitude": "gps_boylam",
            "battery_voltage": "pil_voltaj",
        }
    )
    df_tr["zaman_ms"] = (df_tr["zaman_ms"] * 1000.0).round(0).astype(int)
    df_tr.to_csv(sample_dir / "ornek_turkce_ozel_sutunlar.csv", index=False, sep=";")

    # 3. Sadece basinc iceren IHA ucusu (ISA barometrik irtifa turetme testi)
    df_uav = generate_synthetic_flight_df(
        num_rows=1200, profile="uav", inject_anomalies=False, seed=99
    )
    df_press_only = df_uav[["time_s", "pressure_hpa", "temperature_c", "latitude", "longitude"]]
    df_press_only.to_csv(sample_dir / "ornek_sadece_basinc_iha.csv", index=False)

    # 4. Deneysel performans testleri icin olceklenmis benchmark CSV dosyalari
    for rows in (1000, 5000, 10000, 50000, 100000):
        df_b = generate_synthetic_flight_df(
            num_rows=rows, profile="rocket", inject_anomalies=True, seed=42 + rows
        )
        df_b.to_csv(bench_dir / f"bench_{rows}.csv", index=False)
        print(f"[OK] bench_{rows}.csv ({len(df_b)} satir)")

    print("Tum ornek CSV veri setleri basariyla olusturuldu:", sample_dir)


if __name__ == "__main__":
    main()
