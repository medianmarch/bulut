"""IEEE Konferans Sablonu (Siyah-Beyaz, Tek Sutun) icin 300 DPI sekiller uretir."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch
import numpy as np

plt.rcParams["font.family"] = ["Times New Roman", "DejaVu Serif"]
plt.rcParams["axes.unicode_minus"] = False

ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT_DIR / "docs" / "diagrams_bw"
BENCH_DIR = ROOT_DIR / "benchmarks" / "results"


def _box(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str = "",
    fc: str = "#FFFFFF",
    lw: float = 1.1,
    ls: str = "-",
    fontsize: float = 8.5,
    bold: bool = False,
    va: str = "center",
    ha: str = "center",
    zorder: int = 3,
    pad: float = 0.12,
):
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad={pad},rounding_size=0.18",
        facecolor=fc,
        edgecolor="#000000",
        linewidth=lw,
        linestyle=ls,
        zorder=zorder,
    )
    ax.add_patch(patch)
    if text:
        tx = x + w / 2 if ha == "center" else x + 0.18
        ty = y + h / 2 if va == "center" else y + h - 0.18
        ax.text(
            tx,
            ty,
            text,
            ha=ha,
            va=va,
            fontsize=fontsize,
            fontweight="bold" if bold else "normal",
            color="#000000",
            zorder=zorder + 1,
            linespacing=1.22,
        )
    return patch


def _arrow(
    ax,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    label: str = "",
    lw: float = 1.0,
    rad: float = 0.0,
    lx_off: float = 0.0,
    ly_off: float = 0.0,
    fontsize: float = 7.4,
    double: bool = False,
    zorder: int = 4,
):
    style = "<->" if double else "->"
    arr = FancyArrowPatch(
        (x1, y1),
        (x2, y2),
        arrowstyle=style,
        mutation_scale=10,
        linewidth=lw,
        color="#000000",
        connectionstyle=f"arc3,rad={rad}",
        zorder=zorder,
    )
    ax.add_patch(arr)
    if label:
        mx = (x1 + x2) / 2 + lx_off
        my = (y1 + y2) / 2 + ly_off
        ax.text(
            mx,
            my,
            label,
            ha="center",
            va="center",
            fontsize=fontsize,
            color="#000000",
            zorder=zorder + 2,
            bbox=dict(boxstyle="square,pad=0.12", fc="#FFFFFF", ec="#000000", lw=0.5),
        )


def draw_fig1_arch() -> None:
    fig, ax = plt.subplots(figsize=(5.6, 5.0), dpi=300)
    ax.set_xlim(0, 12.2)
    ax.set_ylim(0, 10.8)
    ax.axis("off")

    _box(ax, 0.5, 9.5, 4.5, 0.9, "Web İstemcisi (Tarayıcı)\nCSV Yükleme / PDF Rapor", fc="#FFFFFF", bold=True, fontsize=8.0)
    _box(ax, 6.8, 9.5, 4.8, 0.9, "Azure VNet & NSG\nİzinli: TCP 80, 22", fc="#F2F2F2", bold=True, fontsize=8.0)
    _arrow(ax, 5.15, 9.95, 6.65, 9.95, label="HTTP :80")

    # Azure Hyper-V VM
    _box(ax, 0.3, 0.2, 11.6, 8.75, "", fc="#FFFFFF", lw=1.2, ls="--", zorder=1, pad=0.05)
    ax.text(0.5, 8.68, "Microsoft Azure — Hyper-V Tip-1 Hipervizör (Ubuntu 24.04 LTS VM)", fontsize=7.8, fontweight="bold")

    # Docker Engine
    _box(ax, 0.6, 2.05, 11.0, 6.3, "", fc="#F9F9F9", lw=1.0, zorder=2, pad=0.05)
    ax.text(0.8, 8.1, "Docker Engine & Compose (Uygulama Sanallaştırma)", fontsize=7.6, fontweight="bold")

    # frontend_net
    _box(ax, 0.9, 6.1, 10.4, 1.7, "", fc="#FFFFFF", lw=0.9, ls="--", zorder=2, pad=0.04)
    ax.text(1.1, 7.58, "frontend_net (Genel Köprü Ağı)", fontsize=7.2, fontweight="bold")
    _box(ax, 5.4, 6.3, 5.5, 1.05, "gateway (Nginx Yük Dengeleyici)\nReact SPA + /api/* Proxy", fc="#EAEAEA", bold=True, fontsize=7.8, zorder=4)

    _arrow(ax, 9.2, 9.35, 9.2, 7.5, label="80:80", lx_off=0.7)

    # backend_net
    _box(ax, 0.9, 2.3, 10.4, 2.95, "", fc="#FFFFFF", lw=0.9, ls="--", zorder=2, pad=0.04)
    ax.text(11.1, 5.02, "backend_net (İç İzole Ağ — Dışa Kapalı)", ha="right", fontsize=7.1, fontweight="bold")

    _box(ax, 1.15, 3.05, 2.9, 1.4, "api (Replika 1)\nFastAPI + SciPy\nSavitzky-Golay", fc="#F2F2F2", bold=True, fontsize=7.4, zorder=4)
    _box(ax, 4.6, 3.05, 2.9, 1.4, "api (Replika 2..N)\n--scale api=N\nDurumsuz İşleyici", fc="#F2F2F2", bold=True, fontsize=7.4, zorder=4)
    _box(ax, 8.2, 3.05, 2.8, 1.4, "postgres (v16)\nİlişkisel DB\nUçuş / Faz / Metrik", fc="#EAEAEA", bold=True, fontsize=7.4, zorder=4)

    _arrow(ax, 6.5, 6.15, 2.6, 4.6, label="DNS RR", lx_off=0.7, ly_off=0.18)
    _arrow(ax, 8.0, 6.15, 6.05, 4.6, label="Yük Dağıtımı", lx_off=0.3, ly_off=0.28)
    _arrow(ax, 2.6, 2.9, 9.3, 2.9, label="SQL :5432", ly_off=-0.3, rad=0.15)
    _arrow(ax, 7.65, 3.75, 8.05, 3.75)

    # Volumes (baslik en altta, kutular yukarida - hic cakismaz)
    _box(ax, 0.6, 0.38, 11.0, 1.4, "", fc="#F2F2F2", lw=0.9, ls="--", zorder=2, pad=0.04)
    ax.text(6.1, 0.56, "Docker Named Volumes (Depolama Sanallaştırma — Managed SSD)", ha="center", fontsize=7.2, fontweight="bold")
    _box(ax, 1.2, 0.96, 4.5, 0.62, "csv_uploads (Paylaşımlı Volume)", fc="#FFFFFF", bold=True, fontsize=7.2, zorder=4)
    _box(ax, 6.8, 0.96, 4.0, 0.62, "pg_data (Kalıcı DB Volume)", fc="#FFFFFF", bold=True, fontsize=7.2, zorder=4)

    _arrow(ax, 2.4, 2.9, 3.1, 1.72)
    _arrow(ax, 5.7, 2.9, 4.4, 1.72)
    _arrow(ax, 9.6, 2.9, 9.1, 1.72)

    fig.savefig(OUT_DIR / "fig1_mimari_bw.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def draw_fig2_net() -> None:
    fig, ax = plt.subplots(figsize=(5.5, 3.2), dpi=300)
    ax.set_xlim(0, 12.4)
    ax.set_ylim(0, 7.0)
    ax.axis("off")

    _box(ax, 0.3, 2.7, 2.0, 1.5, "İnternet /\nTarayıcı", fc="#FFFFFF", bold=True, fontsize=8.0)
    _box(ax, 2.9, 2.6, 2.2, 1.7, "Azure NSG\nAçık: 80, 22\nDiğer: DENY", fc="#F2F2F2", bold=True, fontsize=7.6)
    _arrow(ax, 2.42, 3.45, 2.78, 3.45)

    _box(ax, 5.7, 0.3, 6.4, 6.4, "", fc="#FFFFFF", lw=1.1, ls="--", zorder=1, pad=0.05)
    ax.text(5.9, 6.42, "Azure VM (eth0) — Docker Ağ Katmanı", fontsize=7.6, fontweight="bold")

    _box(ax, 6.0, 3.55, 5.8, 2.55, "", fc="#F9F9F9", lw=0.9, zorder=2, pad=0.04)
    ax.text(6.2, 5.86, "frontend_net (172.18.0.0/16 — Bridge)", fontsize=7.1, fontweight="bold")
    _box(ax, 6.2, 3.8, 2.15, 1.75, "gateway\nNginx :80\nStatik SPA\n+ Proxy", fc="#EAEAEA", bold=True, fontsize=7.4, zorder=4)
    _box(ax, 9.25, 3.8, 2.3, 1.75, "api (1..N)\nFastAPI :8000\nDış Port Yok", fc="#F2F2F2", bold=True, fontsize=7.4, zorder=4)

    _arrow(ax, 5.22, 3.9, 6.08, 4.5, label="80:80", lx_off=-0.1, ly_off=0.35)
    _arrow(ax, 8.48, 4.65, 9.12, 4.65, label="/api", double=True)

    _box(ax, 6.0, 0.55, 5.8, 2.55, "", fc="#F2F2F2", lw=0.9, zorder=2, pad=0.04)
    ax.text(6.15, 2.86, "backend_net (172.19.0.0/16, Internal)", fontsize=6.5, fontweight="bold")
    _box(ax, 6.2, 0.8, 2.4, 1.75, "Ağ İzolasyonu\n• gateway erişemez\n• Dış IP/Port yok\n• Yalnızca api<->DB", fc="#FFFFFF", fontsize=6.9, zorder=4)
    _box(ax, 9.25, 0.8, 2.3, 1.75, "postgres\nPostgreSQL 16\nTCP :5432", fc="#EAEAEA", bold=True, fontsize=7.4, zorder=4)

    _arrow(ax, 10.9, 3.65, 10.9, 2.7, label="5432", double=True, lx_off=0.52)

    fig.savefig(OUT_DIR / "fig2_ag_topolojisi_bw.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def draw_fig3_flowchart() -> None:
    fig, ax = plt.subplots(figsize=(5.0, 5.8), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 12.2)
    ax.axis("off")

    items = [
        (2.4, 11.2, 5.2, 0.65, "BAŞLA (Portala Giriş / Demo JWT)", "#EAEAEA", True),
        (1.6, 10.0, 6.8, 0.72, "1. CSV Seç ve Ayırıcıyı Algıla (/preview-columns)", "#FFFFFF", False),
        (1.6, 8.8, 6.8, 0.72, "2. Sütun Eşleştirmeyi Onayla (Column Mapping)", "#FFFFFF", False),
        (1.6, 7.6, 6.8, 0.72, "3. CSV'yi API Replikasına Yükle (/upload)", "#F2F2F2", False),
        (1.6, 6.25, 6.8, 0.85, "KARAR: Zaman ve (İrtifa veya Basınç)\ngeçerli mi?", "#EAEAEA", True),
    ]
    for x, y, w, h, txt, fc, b in items:
        _box(ax, x, y, w, h, txt, fc=fc, bold=b, fontsize=7.8)

    _arrow(ax, 5.0, 11.08, 5.0, 10.84)
    _arrow(ax, 5.0, 9.88, 5.0, 9.64)
    _arrow(ax, 5.0, 8.68, 5.0, 8.44)
    _arrow(ax, 5.0, 7.48, 5.0, 7.22)

    _box(ax, 7.6, 4.9, 2.1, 0.9, "400 Hata\nUyarısı Döndür", "#FFFFFF", bold=True, fontsize=7.3)
    _arrow(ax, 8.52, 6.65, 8.65, 5.95, label="Hayır", lx_off=0.45)

    items2 = [
        (1.2, 4.9, 5.8, 0.75, "4. Zaman Sırala + Basınçtan ISA İrtifa Türet", "#FFFFFF", False),
        (1.2, 3.7, 5.8, 0.75, "5. MAD Ön Temizleme + Savitzky-Golay Filtre", "#FFFFFF", False),
        (1.2, 2.5, 5.8, 0.75, "6. Apogee, Hız/G, Uçuş Fazları & Anomali Bul", "#F2F2F2", False),
        (1.2, 1.3, 5.8, 0.75, "7. PostgreSQL Kaydet ve Grafik / PDF Sun", "#EAEAEA", True),
        (3.2, 0.25, 3.6, 0.6, "BİTİR", "#EAEAEA", True),
    ]
    for x, y, w, h, txt, fc, b in items2:
        _box(ax, x, y, w, h, txt, fc=fc, bold=b, fontsize=7.6)

    _arrow(ax, 4.1, 6.12, 4.1, 5.77, label="Evet", lx_off=0.45)
    _arrow(ax, 4.1, 4.78, 4.1, 4.57)
    _arrow(ax, 4.1, 3.58, 4.1, 3.37)
    _arrow(ax, 4.1, 2.38, 4.1, 2.17)
    _arrow(ax, 4.9, 1.18, 4.9, 0.97)

    fig.savefig(OUT_DIR / "fig3_flowchart_bw.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def draw_fig4_uml_state() -> None:
    fig, ax = plt.subplots(figsize=(6.0, 4.2), dpi=300)
    ax.set_xlim(0, 14.0)
    ax.set_ylim(0, 9.0)
    ax.axis("off")

    # Ust bolum
    _box(ax, 0.3, 5.7, 13.4, 3.0, "", fc="#FFFFFF", lw=1.0, ls="--", zorder=1, pad=0.05)
    ax.text(0.5, 8.45, "A) Görev İşleme Durumları (Flight.status)", fontsize=8.0, fontweight="bold")
    ax.add_patch(Circle((0.85, 7.1), 0.16, fc="#000000", ec="#000000", zorder=4))
    _box(ax, 1.6, 6.6, 2.6, 1.0, "UPLOADED\nCSV Alındı", fc="#F2F2F2", bold=True, fontsize=7.5)
    _box(ax, 5.4, 6.6, 3.0, 1.0, "PROCESSING\nSinyal Analizi", fc="#EAEAEA", bold=True, fontsize=7.5)
    _box(ax, 9.8, 7.35, 3.5, 0.9, "COMPLETED\nRapor Hazır", fc="#FFFFFF", bold=True, fontsize=7.5)
    _box(ax, 9.8, 6.0, 3.5, 0.85, "FAILED\nGeçersiz Veri", fc="#FFFFFF", bold=True, fontsize=7.5)

    _arrow(ax, 1.03, 7.1, 1.48, 7.1)
    _arrow(ax, 4.32, 7.1, 5.28, 7.1)
    _arrow(ax, 8.52, 7.3, 9.68, 7.75, label="OK")
    _arrow(ax, 8.52, 6.85, 9.68, 6.45, label="Hata")

    # Alt bolum
    _box(ax, 0.3, 0.3, 13.4, 5.0, "", fc="#F9F9F9", lw=1.0, zorder=1, pad=0.05)
    ax.text(0.5, 5.05, "B) Aviyonik Uçuş Fazları Durum Makinesi", fontsize=8.0, fontweight="bold")
    ax.add_patch(Circle((0.75, 3.85), 0.15, fc="#000000", ec="#000000", zorder=4))
    _box(ax, 1.3, 3.25, 2.8, 1.2, "PAD_IDLE\nİrtifa <= 1.5 m", fc="#FFFFFF", bold=True, fontsize=7.2)
    _box(ax, 5.6, 3.25, 3.2, 1.2, "POWERED_ASCENT\nİtkili Tırmanış", fc="#EAEAEA", bold=True, fontsize=7.2)
    _box(ax, 10.3, 3.25, 3.1, 1.2, "COASTING\nMotor Sonu Süzülme", fc="#F2F2F2", bold=True, fontsize=7.2)

    _box(ax, 10.3, 0.75, 3.1, 1.2, "APOGEE\nArgMax(İrtifa)", fc="#EAEAEA", bold=True, fontsize=7.2)
    _box(ax, 5.6, 0.75, 3.2, 1.2, "DESCENT\nParaşüt / Alçalma", fc="#F2F2F2", bold=True, fontsize=7.2)
    _box(ax, 1.3, 0.75, 2.8, 1.2, "LANDED\nİniş Tamamlandı", fc="#FFFFFF", bold=True, fontsize=7.2)

    _arrow(ax, 0.92, 3.85, 1.18, 3.85)
    _arrow(ax, 4.22, 3.85, 5.48, 3.85, label="Kalkış", fontsize=7.0)
    _arrow(ax, 8.92, 3.85, 10.18, 3.85, label="Maks Vz", fontsize=7.0)
    _arrow(ax, 11.85, 3.12, 11.85, 2.08, label="Tepe", lx_off=0.55)
    _arrow(ax, 10.18, 1.35, 8.92, 1.35, label="Vz < 0", fontsize=7.0)
    _arrow(ax, 5.48, 1.35, 4.22, 1.35, label="Temas", fontsize=7.0)

    fig.savefig(OUT_DIR / "fig4_uml_durum_bw.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def _erd_entity(ax, x: float, y: float, w: float, title: str, fields: list[str]) -> None:
    rh = 0.28
    hh = 0.42
    th = hh + len(fields) * rh + 0.14
    _box(ax, x, y, w, th, "", fc="#FFFFFF", lw=1.0, pad=0.02, zorder=2)
    _box(ax, x, y + th - hh, w, hh, title, fc="#E5E5E5", lw=1.0, bold=True, fontsize=7.2, pad=0.02, zorder=3)
    cy = y + th - hh - 0.2
    for f in fields:
        ax.text(x + 0.12, cy, f, ha="left", va="center", fontsize=6.1, color="#000000", zorder=4)
        cy -= rh


def draw_fig5_erd() -> None:
    fig, ax = plt.subplots(figsize=(6.0, 4.0), dpi=300)
    ax.set_xlim(0, 15.2)
    ax.set_ylim(0, 9.4)
    ax.axis("off")

    _erd_entity(ax, 0.3, 6.2, 3.8, "USERS", ["PK id : INT", "UK email : VARCHAR", "   full_name : VARCHAR", "   password_hash : VARCHAR"])
    _erd_entity(ax, 0.3, 2.5, 3.8, "VEHICLES", ["PK id : INT", "FK user_id -> users.id", "   name : VARCHAR", "   vehicle_type : VARCHAR", "   dry_mass_kg : FLOAT"])
    _erd_entity(ax, 5.1, 4.3, 4.3, "FLIGHTS", ["PK id : INT", "FK user_id -> users.id", "FK vehicle_id -> vehicles.id", "   title, original_filename", "   row_count, sample_rate_hz", "   column_mapping : JSON", "   status, processing_time_ms", "   processed_by_container"])
    _erd_entity(ax, 10.5, 4.5, 4.3, "FLIGHT_METRICS", ["PK id : INT", "FK flight_id (1:1)", "   apogee_altitude_m", "   apogee_time_s", "   max_velocity_ms", "   max_accel_g, duration_s", "   downsampled_series : JSON"])
    _erd_entity(ax, 5.1, 0.4, 4.3, "FLIGHT_PHASES", ["PK id : INT", "FK flight_id -> flights.id", "   phase_name : VARCHAR", "   start_time_s, end_time_s", "   start_alt_m, end_alt_m"])
    _erd_entity(ax, 10.5, 0.4, 4.3, "TELEMETRY_ANOMALIES", ["PK id : INT", "FK flight_id -> flights.id", "   anomaly_type : VARCHAR", "   severity : VARCHAR", "   timestamp_s, description"])

    _arrow(ax, 2.2, 6.12, 2.2, 4.5, label="1:N")
    _arrow(ax, 4.18, 6.8, 5.02, 6.8, label="1:N")
    _arrow(ax, 4.18, 3.5, 5.02, 5.2, label="1:N")
    _arrow(ax, 9.48, 6.1, 10.42, 6.1, label="1:1")
    _arrow(ax, 7.2, 4.22, 7.2, 2.38, label="1:N")
    _arrow(ax, 9.48, 4.9, 10.42, 2.1, label="1:N")

    fig.savefig(OUT_DIR / "fig5_erd_bw.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def draw_fig6_deney1_bw() -> None:
    d2 = json.loads((BENCH_DIR / "benchmark_azure_2_replicas.json").read_text(encoding="utf-8"))
    exp1 = d2["experiment_1"]
    rows = [r["rows"] for r in exp1]
    srv = [r["avg_server_ms"] for r in exp1]
    thr = [r["throughput_rows_per_s"] / 1000.0 for r in exp1]  # bin satir/sn
    labels = [f"{r:,}".replace(",", ".") for r in rows]
    x = np.arange(len(rows))

    fig, ax1 = plt.subplots(figsize=(4.6, 2.9), dpi=300)
    bars = ax1.bar(x, srv, width=0.45, color="#D9D9D9", edgecolor="#000000", linewidth=0.9, label="Sunucu Analiz Süresi (ms)")
    ax1.set_xlabel("Telemetri Satır Sayısı", fontsize=8.5)
    ax1.set_ylabel("Sunucu Analiz Süresi (ms)", fontsize=8.5)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=8.0)
    ax1.tick_params(axis="y", labelsize=8.0)
    ax1.grid(axis="y", linestyle=":", color="#888888", alpha=0.6)

    for b in bars:
        h = b.get_height()
        ax1.annotate(f"{h:.0f}", xy=(b.get_x() + b.get_width() / 2, h), xytext=(0, 2), textcoords="offset points", ha="center", fontsize=7.2)

    ax2 = ax1.twinx()
    ax2.plot(x, thr, color="#000000", marker="o", markersize=4.5, linewidth=1.6, linestyle="--", label="Verimlilik (bin satır/sn)")
    ax2.set_ylabel("Verimlilik (bin satır/sn)", fontsize=8.5)
    ax2.tick_params(axis="y", labelsize=8.0)
    ax2.set_ylim(0, max(thr) * 1.25)

    l1, lb1 = ax1.get_legend_handles_labels()
    l2, lb2 = ax2.get_legend_handles_labels()
    ax1.legend(l1 + l2, lb1 + lb2, loc="upper left", fontsize=7.2, frameon=True, facecolor="#FFFFFF", edgecolor="#000000")

    plt.tight_layout()
    fig.savefig(OUT_DIR / "fig6_deney1_bw.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def draw_fig7_scaling_bw() -> None:
    specs = [
        ("azure_1_replica", "1 Replika", "-", "o", "#000000"),
        ("azure_2_replicas", "2 Replika", "--", "s", "#333333"),
        ("azure_4_replicas", "4 Replika", ":", "^", "#555555"),
    ]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(5.2, 2.65), dpi=300)

    for key, lbl, ls, mk, col in specs:
        data = json.loads((BENCH_DIR / f"benchmark_{key}.json").read_text(encoding="utf-8"))
        exp2 = data["experiment_2"]
        concs = [r["concurrency"] for r in exp2]
        p95 = [r["p95_latency_ms"] for r in exp2]
        rps = [r["rps"] for r in exp2]
        ax1.plot(concs, p95, label=lbl, linestyle=ls, marker=mk, markersize=4.5, linewidth=1.5, color=col)
        ax2.plot(concs, rps, label=lbl, linestyle=ls, marker=mk, markersize=4.5, linewidth=1.5, color=col)

    ax1.set_title("P95 Gecikme (ms)", fontsize=8.5, fontweight="bold")
    ax1.set_xlabel("Eşzamanlı İstemci", fontsize=8.0)
    ax1.set_ylabel("Gecikme (ms)", fontsize=8.0)
    ax1.set_xticks([1, 5, 10])
    ax1.tick_params(labelsize=7.5)
    ax1.grid(True, linestyle=":", color="#888888", alpha=0.6)
    ax1.legend(fontsize=7.0, frameon=True, facecolor="#FFFFFF", edgecolor="#000000")

    ax2.set_title("İstek Kapasitesi (RPS)", fontsize=8.5, fontweight="bold")
    ax2.set_xlabel("Eşzamanlı İstemci", fontsize=8.0)
    ax2.set_ylabel("İstek / Saniye", fontsize=8.0)
    ax2.set_xticks([1, 5, 10])
    ax2.tick_params(labelsize=7.5)
    ax2.grid(True, linestyle=":", color="#888888", alpha=0.6)
    ax2.legend(fontsize=7.0, frameon=True, facecolor="#FFFFFF", edgecolor="#000000")

    plt.tight_layout()
    fig.savefig(OUT_DIR / "fig7_deney3_olcekleme_bw.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    draw_fig1_arch()
    draw_fig2_net()
    draw_fig3_flowchart()
    draw_fig4_uml_state()
    draw_fig5_erd()
    draw_fig6_deney1_bw()
    draw_fig7_scaling_bw()
    print(f"[OK] 7 adet siyah-beyaz IEEE sekli uretildi: {OUT_DIR}")


if __name__ == "__main__":
    main()
