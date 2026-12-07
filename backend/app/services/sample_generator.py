from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def generate_synthetic_flight_df(
    num_rows: int = 2000,
    profile: str = "rocket",
    inject_anomalies: bool = True,
    seed: int = 42,
) -> pd.DataFrame:
    """Fizik tabanli gercekci aviyonik ucus telemetrisi CSV DataFrame'i uretir."""
    rng = np.random.default_rng(seed)

    if profile == "uav":
        duration_s = 180.0
        t = np.linspace(0.0, duration_s, num_rows)
        # Yukselis (0-45s), duz seyir/tepe (45-120s), alcalis (120-170s), inis (170-180s)
        alt_true = np.zeros(num_rows)
        for i, ti in enumerate(t):
            if ti < 10.0:
                alt_true[i] = 0.0
            elif ti < 55.0:
                p = (ti - 10.0) / 45.0
                alt_true[i] = 420.0 * (3 * p**2 - 2 * p**3)
            elif ti < 120.0:
                alt_true[i] = 420.0 + 18.0 * np.sin((ti - 55.0) * 0.09)
            elif ti < 168.0:
                p = (ti - 120.0) / 48.0
                alt_true[i] = 430.0 * (1.0 - (3 * p**2 - 2 * p**3))
            else:
                alt_true[i] = 0.0
        noise_std = 0.6
        base_temp = 24.0
    else:
        # Yuksek irtifa model roketi (~2200 m Apogee)
        duration_s = 95.0
        t = np.linspace(0.0, duration_s, num_rows)
        dt = t[1] - t[0]
        alt_true = np.zeros(num_rows)
        vz_true = np.zeros(num_rows)
        acc_true = np.ones(num_rows)

        t_ign = 3.0
        t_burnout = 7.2
        apogee_reached = False
        apogee_idx = 0

        for i in range(1, num_rows):
            ti = t[i]
            if ti < t_ign:
                acc_net = 0.0
                vz_true[i] = 0.0
                alt_true[i] = 0.0
                acc_true[i] = 1.0
            elif ti < t_burnout:
                thrust_g = 9.2 - 1.5 * ((ti - t_ign) / (t_burnout - t_ign))
                drag_g = 0.00018 * (vz_true[i - 1] ** 2)
                acc_net = (thrust_g - 1.0 - drag_g) * 9.80665
                vz_true[i] = vz_true[i - 1] + acc_net * dt
                alt_true[i] = max(0.0, alt_true[i - 1] + vz_true[i] * dt)
                acc_true[i] = thrust_g - drag_g
            elif not apogee_reached:
                drag_g = 0.00016 * (vz_true[i - 1] ** 2)
                acc_net = (-1.0 - drag_g) * 9.80665
                vz_true[i] = vz_true[i - 1] + acc_net * dt
                alt_true[i] = max(0.0, alt_true[i - 1] + vz_true[i] * dt)
                acc_true[i] = -drag_g
                if vz_true[i] <= 0.0:
                    apogee_reached = True
                    apogee_idx = i
            else:
                # Parasutle inis (~8.5 m/s hedef surukleme/drogue+ana)
                if alt_true[i - 1] > 0.0:
                    target_descent = -14.5 if alt_true[i - 1] > 500.0 else -7.5
                    vz_true[i] = vz_true[i - 1] + (target_descent - vz_true[i - 1]) * min(1.0, dt * 3.5)
                    alt_true[i] = max(0.0, alt_true[i - 1] + vz_true[i] * dt)
                    acc_true[i] = 1.0 + (vz_true[i] - vz_true[i - 1]) / (max(dt, 1e-4) * 9.80665)
                else:
                    vz_true[i] = 0.0
                    alt_true[i] = 0.0
                    acc_true[i] = 1.0
        noise_std = 1.4
        base_temp = 26.5

    alt_asl = 850.0 + alt_true + rng.normal(0.0, noise_std, size=num_rows)
    pressure_hpa = 1013.25 * np.power(1.0 - np.clip(alt_asl, 0.0, 20000.0) / 44330.0, 5.25588)
    pressure_hpa += rng.normal(0.0, 0.12, size=num_rows)
    temp_c = base_temp - 0.0065 * alt_true + rng.normal(0.0, 0.15, size=num_rows)

    vz_approx = np.gradient(alt_true, t) + rng.normal(0.0, 0.25, size=num_rows)
    if profile == "uav":
        accel_g = 1.0 + np.gradient(vz_approx, t) / 9.80665 + rng.normal(0.0, 0.03, size=num_rows)
    else:
        accel_g = acc_true + rng.normal(0.0, 0.04, size=num_rows)

    # GPS koordinatlari (Kocaeli / Tuz Golu benzeri acik alan)
    lat_0, lon_0 = 38.423700, 33.412500
    flight_prog = np.clip((t - 3.0) / max(duration_s - 6.0, 1.0), 0.0, 1.0)
    lat = lat_0 + 0.0085 * flight_prog + 0.0012 * np.sin(flight_prog * np.pi) + rng.normal(0.0, 2e-6, size=num_rows)
    lon = lon_0 + 0.0110 * flight_prog + 0.0008 * np.cos(flight_prog * np.pi) + rng.normal(0.0, 2e-6, size=num_rows)
    battery_v = 12.6 - 0.9 * flight_prog + rng.normal(0.0, 0.02, size=num_rows)

    df = pd.DataFrame(
        {
            "time_s": np.round(t, 4),
            "altitude_m": np.round(alt_asl, 2),
            "velocity_z": np.round(vz_approx, 2),
            "accel_g": np.round(accel_g, 3),
            "pressure_hpa": np.round(pressure_hpa, 2),
            "temperature_c": np.round(temp_c, 2),
            "latitude": np.round(lat, 6),
            "longitude": np.round(lon, 6),
            "battery_voltage": np.round(battery_v, 3),
        }
    )

    if inject_anomalies and num_rows >= 200:
        # 2 adet sensor sicramasi ekle
        idx1 = int(num_rows * 0.22)
        idx2 = int(num_rows * 0.68)
        df.loc[idx1, "altitude_m"] = float(df.loc[idx1, "altitude_m"]) + 165.0
        df.loc[idx2, "altitude_m"] = float(df.loc[idx2, "altitude_m"]) - 120.0
        # 1 adet kisa paket kaybi boslugu ekle
        drop_start = int(num_rows * 0.45)
        drop_count = max(3, int(0.8 / max(float(t[1] - t[0]), 0.01)))
        drop_end = min(num_rows - 10, drop_start + drop_count)
        df = df.drop(df.index[drop_start:drop_end]).reset_index(drop=True)

    return df


def write_synthetic_csv(
    output_path: Path,
    num_rows: int = 2000,
    profile: str = "rocket",
    inject_anomalies: bool = True,
    seed: int = 42,
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df = generate_synthetic_flight_df(
        num_rows=num_rows,
        profile=profile,
        inject_anomalies=inject_anomalies,
        seed=seed,
    )
    df.to_csv(output_path, index=False)
    return output_path
