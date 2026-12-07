from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.signal import savgol_filter

from app.services.column_mapper import (
    CANONICAL_FIELDS,
    decode_csv_bytes,
    detect_delimiter,
    normalize_header,
    suggest_column_mapping,
)

GRAVITY_MS2 = 9.80665


def _clean_float(val: float | np.floating | None, digits: int = 3) -> float | None:
    if val is None:
        return None
    fval = float(val)
    if not np.isfinite(fval):
        return None
    return round(fval, digits)


def _parse_time_series(series: pd.Series, col_name: str) -> np.ndarray:
    numeric = pd.to_numeric(series, errors="coerce")
    valid_ratio = float(numeric.notna().mean()) if len(numeric) else 0.0

    if valid_ratio >= 0.8:
        t = numeric.to_numpy(dtype=float)
        norm_name = normalize_header(col_name)
        valid_t = t[np.isfinite(t)]
        if len(valid_t) > 2:
            dt_med = float(np.median(np.diff(np.sort(valid_t))))
            span = float(np.max(valid_t) - np.min(valid_t))
            hints_ms = any(tok in norm_name for tok in ("_ms", "millis", "milisaniye")) or norm_name.endswith("ms")
            if hints_ms or (dt_med >= 5.0 and span > 10000.0):
                t = t / 1000.0
        return t

    dt_series = pd.to_datetime(series, errors="coerce")
    if dt_series.notna().mean() >= 0.8:
        ns = dt_series.astype("int64").to_numpy(dtype=float)
        ns[dt_series.isna().to_numpy()] = np.nan
        return ns / 1e9

    raise ValueError(f"Zaman sutunu ('{col_name}') sayisal veya tarih biciminde okunamadi.")


def _despike_for_smoothing(signal: np.ndarray) -> np.ndarray:
    """Asiri tekil sensor sicramalarini sadece yumusatma oncesinde bastirir."""
    if len(signal) < 9:
        return signal
    s = pd.Series(signal)
    med = s.rolling(window=7, center=True, min_periods=1).median().to_numpy()
    diff = np.abs(signal - med)
    mad = float(np.median(diff))
    robust_sigma = 1.4826 * mad
    threshold = max(6.0 * robust_sigma, 20.0)
    cleaned = signal.copy()
    mask = diff > threshold
    cleaned[mask] = med[mask]
    return cleaned


def _detect_phases(
    t: np.ndarray,
    alt: np.ndarray,
    vz: np.ndarray,
    accel_g: np.ndarray,
    apogee_idx: int,
) -> list[dict[str, Any]]:
    """Ucus verisini otomatik olarak aviyonik fazlara boler."""
    n = len(t)
    if n < 3:
        return [
            {
                "phase_name": "FLIGHT",
                "start_time_s": round(float(t[0]), 3),
                "end_time_s": round(float(t[-1]), 3),
                "start_alt_m": round(float(alt[0]), 2),
                "end_alt_m": round(float(alt[-1]), 2),
            }
        ]

    apogee_alt = max(float(alt[apogee_idx]), 1.0)
    alt_thresh = max(3.0, 0.02 * apogee_alt)

    # Kalkis noktasi (Liftoff)
    ascent_candidates = np.where((np.arange(n) <= apogee_idx) & ((alt > alt_thresh) | (vz > 4.0)))[0]
    if len(ascent_candidates) > 0:
        first_move = int(ascent_candidates[0])
        # Kalkis baslangicini 1.5 m esigine geri cek
        back_candidates = np.where((np.arange(n) <= first_move) & (alt <= 1.5))[0]
        liftoff_idx = int(back_candidates[-1]) if len(back_candidates) > 0 else max(0, first_move - 1)
    else:
        liftoff_idx = 0

    # Inis noktasi (Landed)
    post_apogee_mask = np.arange(n) > apogee_idx
    low_and_slow = post_apogee_mask & (alt <= alt_thresh) & (np.abs(vz) < 2.0)
    landed_idx = n - 1
    low_indices = np.where(low_and_slow)[0]
    if len(low_indices) > 0:
        # Son kalici dusuk irtifa blogunun baslangicini bul
        for idx in low_indices:
            if float(np.max(alt[idx:])) <= alt_thresh * 1.5:
                landed_idx = int(idx)
                break

    # Apogee penceresi (tepe noktasi civarinda +/- %2.5 veya +/- 0.5s)
    total_dur = max(float(t[-1] - t[0]), 1.0)
    half_win_s = min(max(0.4, 0.02 * total_dur), 1.5)
    apogee_start_idx = int(np.searchsorted(t, t[apogee_idx] - half_win_s, side="left"))
    apogee_end_idx = int(np.searchsorted(t, t[apogee_idx] + half_win_s, side="right")) - 1
    apogee_start_idx = max(liftoff_idx + 1, min(apogee_idx, apogee_start_idx))
    apogee_end_idx = min(landed_idx, max(apogee_idx, apogee_end_idx))

    # Motor yanma sonu (Max velocity noktasi)
    climb_slice = vz[liftoff_idx : apogee_start_idx + 1]
    if len(climb_slice) > 3:
        burnout_rel = int(np.argmax(climb_slice))
        burnout_idx = liftoff_idx + burnout_rel
    else:
        burnout_idx = apogee_start_idx

    raw_segments: list[tuple[str, int, int]] = []
    if liftoff_idx > 0:
        raw_segments.append(("PAD_IDLE", 0, liftoff_idx))

    if burnout_idx > liftoff_idx and (apogee_start_idx - burnout_idx) >= 2:
        raw_segments.append(("POWERED_ASCENT", liftoff_idx, burnout_idx))
        raw_segments.append(("COASTING", burnout_idx, apogee_start_idx))
    elif apogee_start_idx > liftoff_idx:
        raw_segments.append(("POWERED_ASCENT", liftoff_idx, apogee_start_idx))

    if apogee_end_idx > apogee_start_idx:
        raw_segments.append(("APOGEE", apogee_start_idx, apogee_end_idx))
    elif apogee_start_idx < landed_idx:
        raw_segments.append(("APOGEE", apogee_start_idx, min(landed_idx, apogee_start_idx + 1)))
        apogee_end_idx = min(landed_idx, apogee_start_idx + 1)

    if landed_idx > apogee_end_idx:
        raw_segments.append(("DESCENT", apogee_end_idx, landed_idx))

    if n - 1 > landed_idx:
        raw_segments.append(("LANDED", landed_idx, n - 1))

    phases: list[dict[str, Any]] = []
    for name, i0, i1 in raw_segments:
        if i1 <= i0 or t[i1] <= t[i0]:
            continue
        phases.append(
            {
                "phase_name": name,
                "start_time_s": round(float(t[i0]), 3),
                "end_time_s": round(float(t[i1]), 3),
                "start_alt_m": round(float(alt[i0]), 2),
                "end_alt_m": round(float(alt[i1]), 2),
            }
        )
    return phases


def _detect_anomalies(
    t: np.ndarray,
    alt_raw: np.ndarray,
    alt_smooth: np.ndarray,
    vz: np.ndarray,
    apogee_idx: int,
    phases: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    anomalies: list[dict[str, Any]] = []

    # 1. Paket kaybi / zaman kopmasi
    if len(t) > 5:
        dts = np.diff(t)
        med_dt = float(np.median(dts))
        gap_thresh = max(3.5 * med_dt, 0.35)
        gap_indices = np.where(dts > gap_thresh)[0]
        for idx in gap_indices[:10]:
            gap_s = float(dts[idx])
            anomalies.append(
                {
                    "anomaly_type": "PACKET_DROP",
                    "severity": "CRITICAL" if gap_s > 2.0 else "WARNING",
                    "timestamp_s": round(float(t[idx]), 3),
                    "description": f"{gap_s:.2f} sn suren telemetri paket kopmasi tespit edildi (beklenen: {med_dt:.3f} sn).",
                }
            )

    # 2. Sensor sicramasi (Ham irtifa vs medyan/yumusatilmis farki)
    if len(alt_raw) > 9:
        s_med = pd.Series(alt_raw).rolling(window=7, center=True, min_periods=1).median().to_numpy()
        residuals = np.abs(alt_raw - s_med)
        mad = float(np.median(residuals))
        robust_sigma = 1.4826 * mad
        spike_thresh = max(6.0 * robust_sigma, 20.0)
        spike_indices = np.where(residuals > spike_thresh)[0]
        # Ardisik indeksleri grupla
        last_spike_t = -999.0
        spike_count = 0
        for idx in spike_indices:
            if float(t[idx]) - last_spike_t < 0.25:
                continue
            last_spike_t = float(t[idx])
            anomalies.append(
                {
                    "anomaly_type": "SENSOR_SPIKE",
                    "severity": "WARNING",
                    "timestamp_s": round(float(t[idx]), 3),
                    "description": f"Barometrik irtifada {residuals[idx]:.1f} m ani sensor sicramasi saptandi.",
                }
            )
            spike_count += 1
            if spike_count >= 10:
                break

    # 3. Yuksek inis hizi / sert inis
    descent_phase = next((p for p in phases if p["phase_name"] == "DESCENT"), None)
    if descent_phase is not None:
        mask = (t >= descent_phase["start_time_s"]) & (t <= descent_phase["end_time_s"])
        if np.any(mask):
            avg_desc = float(np.mean(np.abs(vz[mask])))
            if avg_desc > 12.0:
                anomalies.append(
                    {
                        "anomaly_type": "HIGH_DESCENT_RATE",
                        "severity": "CRITICAL" if avg_desc > 20.0 else "WARNING",
                        "timestamp_s": round(float(descent_phase["start_time_s"]), 3),
                        "description": f"Alcalma fazinda ortalama dikey hiz {avg_desc:.1f} m/sn ile guvenli sinirin (12 m/sn) uzerinde.",
                    }
                )
            landed_phase = next((p for p in phases if p["phase_name"] == "LANDED"), None)
            touchdown_t = landed_phase["start_time_s"] if landed_phase else descent_phase["end_time_s"]
            touchdown_idx = int(np.searchsorted(t, touchdown_t))
            touchdown_idx = min(max(0, touchdown_idx - 1), len(vz) - 1)
            touchdown_speed = abs(float(vz[touchdown_idx]))
            if touchdown_speed > 11.0:
                anomalies.append(
                    {
                        "anomaly_type": "HARD_LANDING",
                        "severity": "CRITICAL",
                        "timestamp_s": round(float(t[touchdown_idx]), 3),
                        "description": f"Yere temas aninda dikey hiz {touchdown_speed:.1f} m/sn (sert inis riski).",
                    }
                )

    return sorted(anomalies, key=lambda x: x["timestamp_s"])


def _build_downsampled_series(
    t: np.ndarray,
    alt_raw: np.ndarray,
    alt_smooth: np.ndarray,
    vz: np.ndarray,
    accel_g: np.ndarray,
    pressure_hpa: np.ndarray | None,
    temp_c: np.ndarray | None,
    lat: np.ndarray | None,
    lon: np.ndarray | None,
    key_indices: list[int],
    max_points: int = 750,
) -> list[dict[str, Any]]:
    n = len(t)
    if n <= max_points:
        indices = np.arange(n)
    else:
        grid = np.linspace(0, n - 1, num=max_points - min(len(key_indices), 25), dtype=int)
        valid_keys = [i for i in key_indices if 0 <= i < n]
        indices = np.unique(np.concatenate([grid, np.array(valid_keys, dtype=int)]))

    series: list[dict[str, Any]] = []
    for i in indices:
        row: dict[str, Any] = {
            "t": round(float(t[i]), 3),
            "alt_raw": round(float(alt_raw[i]), 2),
            "alt": round(float(alt_smooth[i]), 2),
            "vz": round(float(vz[i]), 2),
            "accel_g": round(float(accel_g[i]), 3),
        }
        if pressure_hpa is not None and np.isfinite(pressure_hpa[i]):
            row["pressure"] = round(float(pressure_hpa[i]), 2)
        if temp_c is not None and np.isfinite(temp_c[i]):
            row["temp"] = round(float(temp_c[i]), 2)
        if lat is not None and lon is not None and np.isfinite(lat[i]) and np.isfinite(lon[i]):
            row["lat"] = round(float(lat[i]), 6)
            row["lon"] = round(float(lon[i]), 6)
        series.append(row)
    return series


def analyze_telemetry_csv(
    file_path: Path,
    column_mapping: dict[str, str | None] | None = None,
    smoothing_window: int = 11,
) -> dict[str, Any]:
    """Aviyonik telemetri CSV dosyasini cozumler, filtreler ve rapor metriklerini cikarir."""
    raw_bytes = file_path.read_bytes()
    text = decode_csv_bytes(raw_bytes)
    first_lines = "\n".join(text.splitlines()[:15])
    delimiter = detect_delimiter(first_lines)

    df = pd.read_csv(file_path, sep=delimiter, encoding="utf-8-sig", engine="python")
    df.columns = [str(c).strip() for c in df.columns]
    if len(df) < 3:
        raise ValueError("Analiz icin CSV dosyasinda en az 3 satir telemetri verisi bulunmalidir.")

    auto_map = suggest_column_mapping(list(df.columns))
    resolved: dict[str, str | None] = {k: auto_map.get(k) for k in CANONICAL_FIELDS}
    if column_mapping:
        for k, v in column_mapping.items():
            if k in CANONICAL_FIELDS:
                if v and v in df.columns:
                    resolved[k] = v
                elif v == "" or v is None:
                    if k in column_mapping and column_mapping[k] is None:
                        resolved[k] = None

    time_col = resolved.get("time")
    if not time_col or time_col not in df.columns:
        raise ValueError("Zaman (time) sutunu eslestirilemedi. Lutfen sutun eslestirmesinden seciniz.")

    alt_col = resolved.get("altitude")
    press_col = resolved.get("pressure")
    if (not alt_col or alt_col not in df.columns) and (not press_col or press_col not in df.columns):
        raise ValueError(
            "Irtifa (altitude) veya Basinc (pressure) sutunlarindan en az biri eslestirilmelidir."
        )

    df["_t"] = _parse_time_series(df[time_col], time_col)
    df = df[np.isfinite(df["_t"])].copy()
    df = df.sort_values("_t").drop_duplicates(subset=["_t"], keep="first").reset_index(drop=True)
    if len(df) < 3:
        raise ValueError("Gecerli zaman damgasina sahip en az 3 satir bulunamadi.")

    t = df["_t"].to_numpy(dtype=float)
    t = t - t[0]

    # Basinc isleme (Pa -> hPa donusumu gerekirse)
    pressure_hpa: np.ndarray | None = None
    if press_col and press_col in df.columns:
        p_raw = pd.to_numeric(df[press_col], errors="coerce").interpolate(limit_direction="both").to_numpy(dtype=float)
        if np.all(np.isfinite(p_raw)):
            if float(np.median(p_raw)) > 2000.0:
                p_raw = p_raw / 100.0
            pressure_hpa = p_raw

    # Irtifa (dogrudan veya ISA basinc formulu ile)
    if alt_col and alt_col in df.columns:
        alt_asl = pd.to_numeric(df[alt_col], errors="coerce").interpolate(limit_direction="both").to_numpy(dtype=float)
    elif pressure_hpa is not None:
        p0 = float(np.median(pressure_hpa[: min(10, len(pressure_hpa))]))
        alt_asl = 44330.0 * (1.0 - np.power(np.clip(pressure_hpa / p0, 1e-4, 2.0), 0.190295))
    else:
        raise ValueError("Gecerli irtifa verisi okunamadi.")

    valid_mask = np.isfinite(alt_asl)
    if not np.all(valid_mask):
        t = t[valid_mask]
        alt_asl = alt_asl[valid_mask]
        df = df.loc[valid_mask].reset_index(drop=True)
        if pressure_hpa is not None:
            pressure_hpa = pressure_hpa[valid_mask]

    pad_alt = float(np.median(alt_asl[: min(10, len(alt_asl))]))
    alt_agl_raw = alt_asl - pad_alt

    # Gurutu filtreleme (Savitzky-Golay)
    despiked = _despike_for_smoothing(alt_agl_raw)
    n = len(t)
    if n >= 7:
        w = min(smoothing_window, n if n % 2 == 1 else n - 1)
        w = max(5, w)
        if w % 2 == 0:
            w -= 1
        alt_smooth = savgol_filter(despiked, window_length=w, polyorder=2)
    else:
        alt_smooth = despiked.copy()

    # Dikey hiz
    vz_col = resolved.get("velocity_z")
    if vz_col and vz_col in df.columns:
        vz_vals = pd.to_numeric(df[vz_col], errors="coerce").interpolate(limit_direction="both").to_numpy(dtype=float)
        if np.all(np.isfinite(vz_vals)):
            vz = vz_vals
        else:
            vz = np.gradient(alt_smooth, t)
    else:
        vz = np.gradient(alt_smooth, t)

    # Ivme (G)
    acc_col = resolved.get("accel_z")
    if acc_col and acc_col in df.columns:
        acc_vals = pd.to_numeric(df[acc_col], errors="coerce").interpolate(limit_direction="both").to_numpy(dtype=float)
        if np.all(np.isfinite(acc_vals)):
            acc_norm = normalize_header(acc_col)
            pad_acc = float(np.median(acc_vals[: min(10, len(acc_vals))]))
            if any(h in acc_norm for h in ("ms2", "m_s2", "mps2")) or (7.5 <= abs(pad_acc) <= 12.2):
                accel_g = acc_vals / GRAVITY_MS2
            else:
                accel_g = acc_vals
        else:
            accel_g = np.gradient(vz, t) / GRAVITY_MS2 + 1.0
    else:
        accel_g = np.gradient(vz, t) / GRAVITY_MS2 + 1.0

    # Sicaklik
    temp_c: np.ndarray | None = None
    temp_col = resolved.get("temperature")
    if temp_col and temp_col in df.columns:
        t_vals = pd.to_numeric(df[temp_col], errors="coerce").interpolate(limit_direction="both").to_numpy(dtype=float)
        if np.any(np.isfinite(t_vals)):
            temp_c = t_vals

    # GPS
    lat: np.ndarray | None = None
    lon: np.ndarray | None = None
    has_gps = False
    lat_col = resolved.get("latitude")
    lon_col = resolved.get("longitude")
    if lat_col and lon_col and lat_col in df.columns and lon_col in df.columns:
        lat_vals = pd.to_numeric(df[lat_col], errors="coerce").to_numpy(dtype=float)
        lon_vals = pd.to_numeric(df[lon_col], errors="coerce").to_numpy(dtype=float)
        if np.sum(np.isfinite(lat_vals) & np.isfinite(lon_vals)) >= 3:
            lat = lat_vals
            lon = lon_vals
            has_gps = True

    # Temel metrikler
    apogee_idx = int(np.argmax(alt_smooth))
    apogee_altitude_m = float(alt_smooth[apogee_idx])
    apogee_asl_m = float(pad_alt + apogee_altitude_m)
    apogee_time_s = float(t[apogee_idx])

    max_velocity_ms = float(np.max(vz))
    max_descent_rate_ms = float(abs(np.min(vz[apogee_idx:]))) if apogee_idx < n else float(abs(np.min(vz)))

    phases = _detect_phases(t, alt_smooth, vz, accel_g, apogee_idx)
    descent_phase = next((p for p in phases if p["phase_name"] == "DESCENT"), None)
    if descent_phase is not None:
        d_mask = (t >= descent_phase["start_time_s"]) & (t <= descent_phase["end_time_s"])
        avg_recovery_descent_ms = float(np.mean(np.abs(vz[d_mask]))) if np.any(d_mask) else max_descent_rate_ms * 0.6
    else:
        post_vz = vz[apogee_idx:]
        neg_vz = post_vz[post_vz < -0.5]
        avg_recovery_descent_ms = float(np.mean(np.abs(neg_vz))) if len(neg_vz) > 0 else 0.0

    max_accel_g = float(np.max(accel_g))
    min_accel_g = float(np.min(accel_g))
    flight_duration_s = float(t[-1] - t[0])

    dts = np.diff(t)
    med_dt = float(np.median(dts)) if len(dts) > 0 else 0.1
    sample_rate_hz = (1.0 / med_dt) if med_dt > 1e-6 else 0.0

    anomalies = _detect_anomalies(t, alt_agl_raw, alt_smooth, vz, apogee_idx, phases)

    key_indices = [0, apogee_idx, n - 1]
    for ph in phases:
        key_indices.append(int(np.searchsorted(t, ph["start_time_s"])))
        key_indices.append(int(np.searchsorted(t, ph["end_time_s"])))

    downsampled = _build_downsampled_series(
        t=t,
        alt_raw=alt_agl_raw,
        alt_smooth=alt_smooth,
        vz=vz,
        accel_g=accel_g,
        pressure_hpa=pressure_hpa,
        temp_c=temp_c,
        lat=lat,
        lon=lon,
        key_indices=key_indices,
    )

    return {
        "row_count": int(n),
        "sample_rate_hz": round(sample_rate_hz, 2),
        "resolved_mapping": resolved,
        "metrics": {
            "apogee_altitude_m": round(apogee_altitude_m, 2),
            "apogee_asl_m": round(apogee_asl_m, 2),
            "apogee_time_s": round(apogee_time_s, 3),
            "max_velocity_ms": round(max_velocity_ms, 2),
            "max_descent_rate_ms": round(max_descent_rate_ms, 2),
            "avg_recovery_descent_ms": round(avg_recovery_descent_ms, 2),
            "max_accel_g": round(max_accel_g, 3),
            "min_accel_g": round(min_accel_g, 3),
            "flight_duration_s": round(flight_duration_s, 3),
            "min_pressure_hpa": _clean_float(np.min(pressure_hpa), 2) if pressure_hpa is not None else None,
            "max_temp_c": _clean_float(np.max(temp_c), 2) if temp_c is not None else None,
            "has_gps": bool(has_gps),
            "downsampled_series": downsampled,
        },
        "phases": phases,
        "anomalies": anomalies,
    }
