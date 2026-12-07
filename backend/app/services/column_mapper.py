import csv
import io
import re
from typing import Any

CANONICAL_FIELDS: tuple[str, ...] = (
    "time",
    "altitude",
    "velocity_z",
    "accel_z",
    "pressure",
    "temperature",
    "latitude",
    "longitude",
    "battery_voltage",
)

_TR_TRANS = str.maketrans("ğüşıöçĞÜŞİÖÇ", "gusiocGUSIOC")

EXACT_ALIASES: dict[str, set[str]] = {
    "time": {
        "time",
        "time_s",
        "time_sec",
        "time_ms",
        "timestamp",
        "timestamp_s",
        "timestamp_ms",
        "t",
        "t_s",
        "zaman",
        "zaman_s",
        "zaman_ms",
        "sure",
        "sure_s",
        "sure_ms",
        "elapsed",
        "elapsed_s",
        "flight_time",
        "ucus_suresi",
    },
    "altitude": {
        "altitude",
        "altitude_m",
        "alt",
        "alt_m",
        "baro_alt",
        "baro_altitude",
        "baro_yukseklik",
        "baro_yukseklik_m",
        "irtifa",
        "irtifa_m",
        "yukseklik",
        "yukseklik_m",
        "agl",
        "alt_agl",
        "asl",
        "alt_asl",
        "height",
        "height_m",
    },
    "velocity_z": {
        "velocity_z",
        "velocity",
        "vel_z",
        "vz",
        "v_z",
        "vertical_velocity",
        "vertical_speed",
        "climb_rate",
        "dikey_hiz",
        "dikey_hiz_ms",
        "hiz",
        "hiz_z",
        "speed_z",
    },
    "accel_z": {
        "accel_z",
        "accel",
        "acc_z",
        "az",
        "a_z",
        "acceleration_z",
        "g_force",
        "gforce",
        "g",
        "ivme",
        "ivme_z",
        "ivme_eksen_z",
        "dikey_ivme",
        "g_kuvveti",
    },
    "pressure": {
        "pressure",
        "pressure_hpa",
        "pressure_pa",
        "press",
        "baro_pressure",
        "baro_press",
        "basinc",
        "basinc_hpa",
        "basinc_pa",
    },
    "temperature": {
        "temperature",
        "temp",
        "temp_c",
        "temperature_c",
        "sicaklik",
        "sicaklik_c",
    },
    "latitude": {
        "latitude",
        "lat",
        "gps_lat",
        "enlem",
        "gps_enlem",
    },
    "longitude": {
        "longitude",
        "lon",
        "lng",
        "long",
        "gps_lon",
        "boylam",
        "gps_boylam",
    },
    "battery_voltage": {
        "battery_voltage",
        "battery",
        "vbat",
        "voltage",
        "batarya",
        "voltaj",
        "pil_voltaj",
        "batarya_v",
    },
}

TOKEN_HINTS: dict[str, tuple[str, ...]] = {
    "time": ("timestamp", "zaman", "elapsed", "time"),
    "altitude": ("altitude", "irtifa", "yukseklik", "baro_alt"),
    "velocity_z": ("vertical_vel", "dikey_hiz", "climb", "velocity"),
    "accel_z": ("accel", "ivme", "g_force", "gforce"),
    "pressure": ("pressure", "basinc"),
    "temperature": ("temp", "sicaklik"),
    "latitude": ("latitude", "enlem", "gps_lat"),
    "longitude": ("longitude", "boylam", "gps_lon"),
    "battery_voltage": ("vbat", "battery", "batarya", "volt"),
}


def normalize_header(name: str) -> str:
    """Sutun adini kucuk harf ve ASCII alt-cizgi bicimine cevirir."""
    cleaned = name.strip().translate(_TR_TRANS).lower()
    cleaned = re.sub(r"[^a-z0-9]+", "_", cleaned)
    return cleaned.strip("_")


def detect_delimiter(sample_text: str) -> str:
    """CSV ayiricisini (virgul, noktali virgul veya sekme) algilar."""
    lines = [ln for ln in sample_text.splitlines() if ln.strip()][:10]
    snippet = "\n".join(lines)
    if not snippet:
        return ","
    candidates = [",", ";", "\t"]
    try:
        dialect = csv.Sniffer().sniff(snippet, delimiters="".join(candidates))
        if dialect.delimiter in candidates:
            return dialect.delimiter
    except csv.Error:
        pass
    counts = {sep: snippet.count(sep) for sep in candidates}
    best = max(counts, key=counts.get)
    return best if counts[best] > 0 else ","


def decode_csv_bytes(content: bytes) -> str:
    """CSV baytlarini UTF-8 veya Latin-1 olarak cozer."""
    for enc in ("utf-8-sig", "utf-8", "cp1254", "latin-1"):
        try:
            return content.decode(enc)
        except UnicodeDecodeError:
            continue
    return content.decode("utf-8", errors="replace")


def suggest_column_mapping(columns: list[str]) -> dict[str, str | None]:
    """Sutun isimlerine gore otomatik standart alan eslestirmesi onerir."""
    normalized_pairs = [(col, normalize_header(col)) for col in columns]
    mapping: dict[str, str | None] = {field: None for field in CANONICAL_FIELDS}
    used_columns: set[str] = set()

    # 1. Asama: Tam eslesen takma adlar
    for field in CANONICAL_FIELDS:
        aliases = EXACT_ALIASES[field]
        for orig, norm in normalized_pairs:
            if orig in used_columns:
                continue
            if norm in aliases:
                mapping[field] = orig
                used_columns.add(orig)
                break

    # 2. Asama: Kismi anahtar kelime eslestirmesi
    for field in CANONICAL_FIELDS:
        if mapping[field] is not None:
            continue
        hints = TOKEN_HINTS[field]
        for orig, norm in normalized_pairs:
            if orig in used_columns:
                continue
            if any(hint in norm for hint in hints):
                mapping[field] = orig
                used_columns.add(orig)
                break

    return mapping


def preview_csv_columns(content: bytes, max_rows: int = 5) -> dict[str, Any]:
    """CSV basliklarini, onerilen eslestirmeyi ve ilk ornek satirlari dondurur."""
    text = decode_csv_bytes(content)
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        raise ValueError("Yuklenen CSV dosyasi bos gorunuyor.")

    sample_text = "\n".join(lines[:15])
    delimiter = detect_delimiter(sample_text)
    reader = csv.reader(io.StringIO("\n".join(lines[: max_rows + 1])), delimiter=delimiter)
    rows = list(reader)
    if not rows or len(rows[0]) < 2:
        raise ValueError("CSV dosyasinda en az iki sutun bulunmalidir.")

    headers = [h.strip() for h in rows[0]]
    sample_rows: list[dict[str, Any]] = []
    for row in rows[1 : max_rows + 1]:
        item = {
            headers[idx]: (row[idx].strip() if idx < len(row) else "")
            for idx in range(len(headers))
        }
        sample_rows.append(item)

    return {
        "delimiter": delimiter,
        "columns": headers,
        "suggested_mapping": suggest_column_mapping(headers),
        "sample_rows": sample_rows,
        "estimated_rows": max(0, len(lines) - 1),
    }
