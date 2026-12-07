"""Proje raporu icin 300 DPI Turkce teknik modelleme diyagramlari uretir."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch

plt.rcParams["font.family"] = "DejaVu Sans"

OUT_DIR = Path(__file__).resolve().parent.parent / "docs" / "diagrams"


def _box(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str = "",
    fc: str = "#ffffff",
    ec: str = "#334155",
    lw: float = 1.6,
    fontsize: float = 9.5,
    bold: bool = False,
    text_color: str = "#0f172a",
    va: str = "center",
    ha: str = "center",
    ls: str = "-",
    zorder: int = 3,
    pad: float = 0.25,
):
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad={pad},rounding_size=0.35",
        facecolor=fc,
        edgecolor=ec,
        linewidth=lw,
        linestyle=ls,
        zorder=zorder,
    )
    ax.add_patch(patch)
    if text:
        tx = x + w / 2 if ha == "center" else x + 0.35
        ty = y + h / 2 if va == "center" else y + h - 0.35
        ax.text(
            tx,
            ty,
            text,
            ha=ha,
            va=va,
            fontsize=fontsize,
            fontweight="bold" if bold else "normal",
            color=text_color,
            zorder=zorder + 1,
            linespacing=1.35,
        )
    return patch


def _arrow(
    ax,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    label: str = "",
    color: str = "#1e293b",
    lw: float = 1.6,
    rad: float = 0.0,
    lx_off: float = 0.0,
    ly_off: float = 0.0,
    fontsize: float = 8.2,
    double: bool = False,
    zorder: int = 4,
):
    style = "<->" if double else "->"
    arr = FancyArrowPatch(
        (x1, y1),
        (x2, y2),
        arrowstyle=style,
        mutation_scale=13,
        linewidth=lw,
        color=color,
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
            color="#0f172a",
            zorder=zorder + 2,
            bbox=dict(boxstyle="round,pad=0.2", fc="#ffffff", ec="#cbd5e1", lw=0.7),
        )


def draw_01_architecture() -> None:
    fig, ax = plt.subplots(figsize=(14, 10.2), dpi=300)
    ax.set_xlim(0, 28)
    ax.set_ylim(0, 21.5)
    ax.axis("off")

    ax.text(
        14,
        20.8,
        "Şekil 1: Bulut Bilişim ve Çok Katmanlı Sanallaştırma Mimarisi",
        ha="center",
        va="center",
        fontsize=13.5,
        fontweight="bold",
        color="#0f172a",
    )

    # Istemci & NSG (sag tarafa hizali ki dikey ok baslik yazilarini kesmesin)
    _box(ax, 9.2, 18.0, 7.6, 1.7, "Web İstemcisi (Tarayıcı)\nCSV Yükleme • Rapor & PDF", fc="#e0f2fe", ec="#0284c7", bold=True)
    _box(ax, 19.0, 18.0, 7.8, 1.7, "Azure VNet & NSG Güvenlik Duvarı\nİzinli Portlar: TCP 80 (HTTP), 22 (SSH)", fc="#fef3c7", ec="#d97706", bold=True)
    _arrow(ax, 17.05, 18.85, 18.75, 18.85, label="HTTP :80")

    # Azure Cloud cerceve
    _box(ax, 0.8, 0.7, 26.4, 16.3, "", fc="#f8fafc", ec="#1d4ed8", lw=2.0, ls="--", zorder=1, pad=0.1)
    ax.text(1.3, 16.55, "Microsoft Azure Bulut Altyapısı — Type-1 Hypervisor (Microsoft Hyper-V)", fontsize=9.8, fontweight="bold", color="#1e40af", zorder=2)

    # Azure VM cerceve
    _box(ax, 1.5, 1.2, 25.0, 14.8, "", fc="#f1f5f9", ec="#475569", lw=1.6, zorder=1, pad=0.1)
    ax.text(2.0, 15.55, "Ubuntu 22.04 LTS Sanal Makine (Sunucu Sanallaştırma - IaaS VM)", fontsize=9.6, fontweight="bold", color="#334155", zorder=2)

    # Docker Compose cerceve
    _box(ax, 2.2, 4.3, 23.6, 10.6, "", fc="#ffffff", ec="#0f766e", lw=1.6, zorder=2, pad=0.1)
    ax.text(2.7, 14.45, "Docker Engine & Compose (Uygulama / Konteyner Sanallaştırma)", fontsize=9.5, fontweight="bold", color="#0f766e", zorder=3)

    # frontend_net
    _box(ax, 2.8, 11.1, 22.4, 2.8, "", fc="#ecfeff", ec="#0891b2", lw=1.3, ls="--", zorder=2, pad=0.1)
    ax.text(3.2, 13.45, "frontend_net (Ağ Sanallaştırma — Genel Köprü Ağı)", fontsize=8.8, fontweight="bold", color="#0e7490", zorder=3)
    _box(ax, 13.8, 11.4, 10.8, 1.65, "gateway (Nginx Reverse Proxy & Load Balancer)\nReact SPA Statik Sunumu + /api/* Yönlendirme", fc="#cffafe", ec="#0e7490", bold=True, fontsize=9, zorder=4)

    _arrow(ax, 22.8, 17.75, 22.8, 13.3, label="Port 80:80", lx_off=1.35, ly_off=-0.3)

    # backend_net
    _box(ax, 2.8, 4.8, 22.4, 5.2, "", fc="#f5f3ff", ec="#6d28d9", lw=1.3, ls="--", zorder=2, pad=0.1)
    ax.text(24.8, 9.55, "backend_net (İç İzole Ağ — İnternete Kapalı)", ha="right", fontsize=8.8, fontweight="bold", color="#5b21b6", zorder=3)

    _box(ax, 3.4, 6.2, 6.2, 2.3, "telemetry-api (Replika 1)\nFastAPI + Pandas + NumPy\nSavitzky-Golay Analiz", fc="#ede9fe", ec="#6d28d9", bold=True, fontsize=8.8, zorder=4)
    _box(ax, 11.0, 6.2, 6.2, 2.3, "telemetry-api (Replika 2..N)\nYatay Ölçekleme (--scale api=N)\nDurumsuz REST İşleyici", fc="#ede9fe", ec="#6d28d9", bold=True, fontsize=8.8, zorder=4)
    _box(ax, 18.8, 6.2, 5.8, 2.3, "postgres (PostgreSQL 16)\nİlişkisel Veritabanı\n(Uçuş, Faz, Metrik, Anomali)", fc="#dcfce7", ec="#15803d", bold=True, fontsize=8.8, zorder=4)

    _arrow(ax, 16.5, 11.15, 7.2, 8.75, label="DNS Round-Robin", lx_off=2.1, ly_off=0.55)
    _arrow(ax, 19.2, 11.15, 14.8, 8.75, label="Yük Dağıtımı", lx_off=0.6, ly_off=0.45)

    # SQL oklari (Replika 2..N altindaki temiz kanaldan gecer)
    _arrow(ax, 6.5, 5.95, 20.6, 5.95, label="SQL :5432", ly_off=-0.55, rad=0.18)
    _arrow(ax, 17.45, 7.35, 18.55, 7.35)

    # Depolama Volumes (baslik alt kisimda, ustten gelen oklarla cakismaz)
    _box(ax, 2.2, 1.5, 23.6, 2.4, "", fc="#fffbeb", ec="#b45309", lw=1.4, ls="--", zorder=2, pad=0.1)
    ax.text(14.0, 1.82, "Docker Named Volumes (Depolama Sanallaştırma — Azure Managed SSD Üzerinde)", ha="center", fontsize=8.8, fontweight="bold", color="#92400e", zorder=3)
    _box(ax, 4.0, 2.35, 9.6, 1.25, "csv_uploads (Paylaşımlı Volume)\nTüm API replikalarının eriştiği ham CSV deposu", fc="#fef3c7", ec="#b45309", fontsize=8.5, bold=True, zorder=4)
    _box(ax, 16.6, 2.35, 8.0, 1.25, "pg_data (Kalıcı Volume)\nPostgreSQL kalıcı veri dosyaları", fc="#fef3c7", ec="#b45309", fontsize=8.5, bold=True, zorder=4)

    _arrow(ax, 6.0, 5.95, 7.6, 3.85, color="#b45309")
    _arrow(ax, 13.6, 5.95, 11.4, 3.85, color="#b45309")
    _arrow(ax, 21.8, 5.95, 21.0, 3.85, color="#b45309")

    fig.savefig(OUT_DIR / "01_genel_mimari.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def draw_02_network_topology() -> None:
    fig, ax = plt.subplots(figsize=(14, 7.4), dpi=300)
    ax.set_xlim(0, 28)
    ax.set_ylim(0, 14.8)
    ax.axis("off")

    ax.text(
        14,
        14.1,
        "Şekil 2: Azure NSG ve İki Katmanlı İzole Docker Ağ Topolojisi",
        ha="center",
        va="center",
        fontsize=13.5,
        fontweight="bold",
        color="#0f172a",
    )

    _box(ax, 0.8, 6.2, 4.2, 2.4, "İnternet / Kullanıcı\nWeb Tarayıcısı\n& Benchmark İstemcisi", fc="#f1f5f9", ec="#475569", bold=True, fontsize=9)
    _box(ax, 6.7, 6.2, 4.5, 2.4, "Azure NSG\n(Ağ Güvenlik Grubu)\nAçık: TCP 80, 22\nDiğer Portlar: DENY", fc="#fef3c7", ec="#d97706", bold=True, fontsize=8.8)

    _arrow(ax, 5.25, 7.4, 6.45, 7.4, label="TCP 80")

    # Docker Host
    _box(ax, 12.6, 1.0, 14.6, 12.1, "", fc="#f8fafc", ec="#1e40af", lw=1.8, ls="--", zorder=1, pad=0.1)
    ax.text(13.1, 12.65, "Azure VM (eth0) — Docker Ağ Sanallaştırma Katmanı", fontsize=10, fontweight="bold", color="#1e40af")

    # frontend_net
    _box(ax, 13.3, 6.9, 13.2, 4.9, "", fc="#ecfeff", ec="#0891b2", lw=1.4, zorder=2, pad=0.1)
    ax.text(13.8, 11.35, "frontend_net (Bridge Ağı — Dış Erişimli)", fontsize=9.2, fontweight="bold", color="#0e7490")
    _box(ax, 14.0, 7.5, 4.8, 2.7, "gateway\n(Nginx)\nPort: 80 -> 80\nStatik SPA + Proxy", fc="#cffafe", ec="#0e7490", bold=True, fontsize=8.8, zorder=4)
    _box(ax, 21.0, 7.5, 4.8, 2.7, "api (1..N Replika)\nFastAPI :8000\nİç IP: Docker DNS\n(Dışa Port Açmaz)", fc="#ede9fe", ec="#6d28d9", bold=True, fontsize=8.8, zorder=4)

    _arrow(ax, 11.45, 7.4, 13.75, 8.8, label="80:80")
    _arrow(ax, 19.05, 8.85, 20.75, 8.85, label="/api/*", double=True)

    # backend_net
    _box(ax, 13.3, 1.6, 13.2, 4.4, "", fc="#f5f3ff", ec="#6d28d9", lw=1.4, zorder=2, pad=0.1)
    ax.text(13.7, 5.55, "backend_net (Internal: true — Dışa Kapalı)", fontsize=8.8, fontweight="bold", color="#5b21b6")
    _box(ax, 14.0, 2.2, 5.4, 2.3, "Güvenlik İzolasyonu\n• gateway bu ağa bağlı DEĞİL\n• Veritabanı dış IP almaz\n• Yalnızca api <-> postgres", fc="#ffffff", ec="#7c3aed", fontsize=8.5, zorder=4)
    _box(ax, 20.8, 2.2, 5.0, 2.3, "postgres\nPostgreSQL 16\nPort: 5432\n(İç Ağ Erişimi)", fc="#dcfce7", ec="#15803d", bold=True, fontsize=8.8, zorder=4)

    _arrow(ax, 24.4, 7.25, 24.4, 4.75, label="TCP 5432", double=True, lx_off=1.35)

    fig.savefig(OUT_DIR / "02_ag_topolojisi.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def draw_03_flowchart() -> None:
    fig, ax = plt.subplots(figsize=(12.5, 13.5), dpi=300)
    ax.set_xlim(0, 22)
    ax.set_ylim(0, 25)
    ax.axis("off")

    ax.text(
        11,
        24.3,
        "Şekil 3: Telemetri CSV Analiz ve Raporlama Akış Şeması (Flowchart)",
        ha="center",
        va="center",
        fontsize=13,
        fontweight="bold",
        color="#0f172a",
    )

    steps = [
        (7.5, 22.2, 7.0, 1.1, "BAŞLA (Kullanıcı Portala Girer)", "#dcfce7", "#15803d", True),
        (6.2, 20.0, 9.6, 1.2, "1. JWT Girişi / Tek Tıkla Demo Oturumu Aç", "#e0f2fe", "#0284c7", False),
        (6.2, 17.8, 9.6, 1.2, "2. Telemetri CSV Dosyası Seç (/preview-columns)", "#e0f2fe", "#0284c7", False),
        (5.8, 15.6, 10.4, 1.2, "3. Ayırıcı Algıla ve Esnek Sütun Eşleştirme (Mapping)", "#e0f2fe", "#0284c7", False),
        (6.2, 13.4, 9.6, 1.2, "4. CSV'yi Yükle ve API Replikasına Yönlendir (/upload)", "#ede9fe", "#6d28d9", False),
    ]
    for x, y, w, h, txt, fc, ec, b in steps:
        _box(ax, x, y, w, h, txt, fc=fc, ec=ec, bold=b, fontsize=9.2)

    _arrow(ax, 11, 21.95, 11, 21.45)
    _arrow(ax, 11, 19.75, 11, 19.25)
    _arrow(ax, 11, 17.55, 11, 17.05)
    _arrow(ax, 11, 15.35, 11, 14.85)

    # Karar kutusu
    _box(ax, 6.2, 10.9, 9.6, 1.4, "KARAR: Zaman ve (İrtifa veya Basınç)\nsütunları geçerli mi?", "#fef3c7", "#d97706", bold=True, fontsize=9.2)
    _arrow(ax, 11, 13.15, 11, 12.55)

    # Hayir dali
    _box(ax, 17.0, 11.0, 4.4, 1.2, "400 Hata Döndür\n(Sütun Uyarısı)", "#ffe4e6", "#e11d48", bold=True, fontsize=8.8)
    _arrow(ax, 16.05, 11.6, 16.75, 11.6, label="Hayır")

    # Evet dali
    steps2 = [
        (5.5, 8.5, 11.0, 1.2, "5. Zamanı Sırala + Basınç Varsa ISA Barometrik İrtifa Türet", "#e0f2fe", "#0284c7", False),
        (5.5, 6.3, 11.0, 1.2, "6. MAD Ön Temizleme + Savitzky-Golay Gürültü Filtreleme", "#e0f2fe", "#0284c7", False),
        (5.5, 4.1, 11.0, 1.2, "7. Apogee, Maks. Hız/G, Uçuş Fazları & Anomalileri Çıkar", "#ede9fe", "#6d28d9", False),
        (5.5, 1.9, 11.0, 1.2, "8. PostgreSQL'e Kaydet, Grafikleri Çiz ve PDF/JSON Sun", "#dcfce7", "#15803d", True),
    ]
    for x, y, w, h, txt, fc, ec, b in steps2:
        _box(ax, x, y, w, h, txt, fc=fc, ec=ec, bold=b, fontsize=9.1)

    _arrow(ax, 11, 10.65, 11, 9.95, label="Evet", lx_off=0.8)
    _arrow(ax, 11, 8.25, 11, 7.75)
    _arrow(ax, 11, 6.05, 11, 5.55)
    _arrow(ax, 11, 3.85, 11, 3.35)

    _box(ax, 8.2, 0.3, 5.6, 0.85, "BİTİR", "#dcfce7", "#15803d", bold=True, fontsize=9.5)
    _arrow(ax, 11, 1.65, 11, 1.4)

    fig.savefig(OUT_DIR / "03_akis_semasi_flowchart.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def draw_04_state_diagram() -> None:
    fig, ax = plt.subplots(figsize=(14, 9.0), dpi=300)
    ax.set_xlim(0, 28)
    ax.set_ylim(0, 18)
    ax.axis("off")

    ax.text(
        14,
        17.3,
        "Şekil 4: UML Durum Diyagramı — İşlem Yaşam Döngüsü ve Aviyonik Uçuş Fazları",
        ha="center",
        va="center",
        fontsize=13,
        fontweight="bold",
        color="#0f172a",
    )

    # Ust bolum: API islem durumlari
    _box(ax, 1.0, 11.8, 26.0, 4.6, "", fc="#f8fafc", ec="#475569", lw=1.4, ls="--", zorder=1, pad=0.1)
    ax.text(1.5, 15.95, "A) Telemetri Görevi İşleme Durumları (Flight.status)", fontsize=10, fontweight="bold", color="#334155")

    ax.add_patch(Circle((2.4, 14.0), 0.32, fc="#0f172a", ec="#0f172a", zorder=4))
    _box(ax, 4.2, 13.2, 4.3, 1.6, "UPLOADED\nCSV Depolandı", fc="#e0f2fe", ec="#0284c7", bold=True, fontsize=9)
    _box(ax, 11.2, 13.2, 5.0, 1.6, "PROCESSING\nSinyal & Faz Analizi", fc="#fef3c7", ec="#d97706", bold=True, fontsize=9)
    _box(ax, 19.2, 14.1, 5.8, 1.5, "COMPLETED\nRapor & Grafikler Hazır", fc="#dcfce7", ec="#15803d", bold=True, fontsize=9)
    _box(ax, 19.2, 12.1, 5.8, 1.3, "FAILED\nHatalı Sütun / Veri", fc="#ffe4e6", ec="#e11d48", bold=True, fontsize=9)

    _arrow(ax, 2.75, 14.0, 3.95, 14.0)
    _arrow(ax, 8.75, 14.0, 10.95, 14.0, label="Analiz Başlat")
    _arrow(ax, 16.45, 14.3, 18.95, 14.8, label="Başarılı")
    _arrow(ax, 16.45, 13.6, 18.95, 12.8, label="İstisna", ly_off=-0.2)

    # Alt bolum: Aviyonik ucus fazlari durum makinesi
    _box(ax, 1.0, 1.0, 26.0, 9.8, "", fc="#f0f9ff", ec="#0369a1", lw=1.6, zorder=1, pad=0.1)
    ax.text(1.5, 10.35, "B) Aviyonik Uçuş Fazları Durum Makinesi (FlightPhase State Machine)", fontsize=10, fontweight="bold", color="#0369a1")

    ax.add_patch(Circle((2.3, 7.8), 0.3, fc="#0f172a", ec="#0f172a", zorder=4))
    _box(ax, 3.8, 6.8, 4.8, 2.0, "PAD_IDLE\n(Rampa Bekleme)\nİrtifa <= 1.5 m", fc="#f1f5f9", ec="#475569", bold=True, fontsize=8.8)
    _box(ax, 11.4, 6.8, 5.2, 2.0, "POWERED_ASCENT\n(İtkili Tırmanış)\nİvme > 1G, Vz Artıyor", fc="#dbeafe", ec="#2563eb", bold=True, fontsize=8.8)
    _box(ax, 19.8, 6.8, 5.6, 2.0, "COASTING\n(Motor Sonu Süzülme)\nVz Azalıyor, Vz > 0", fc="#ede9fe", ec="#7c3aed", bold=True, fontsize=8.8)

    _box(ax, 19.8, 2.2, 5.6, 2.0, "APOGEE\n(Tepe Noktası)\nArgMax(İrtifa), Vz ≈ 0", fc="#dcfce7", ec="#15803d", bold=True, fontsize=8.8)
    _box(ax, 11.4, 2.2, 5.2, 2.0, "DESCENT\n(Paraşüt / Alçalma)\nVz < 0, İrtifa Azalıyor", fc="#fef3c7", ec="#d97706", bold=True, fontsize=8.8)
    _box(ax, 3.8, 2.2, 4.8, 2.0, "LANDED\n(İniş Tamamlandı)\nİrtifa <= Eşik, |Vz|<2", fc="#ccfbf1", ec="#0f766e", bold=True, fontsize=8.8)

    _arrow(ax, 2.62, 7.8, 3.55, 7.8)
    _arrow(ax, 8.85, 7.8, 11.15, 7.8, label="İrtifa > Eşik")
    _arrow(ax, 16.85, 7.8, 19.55, 7.8, label="Maks. Vz")
    _arrow(ax, 22.6, 6.55, 22.6, 4.45, label="Tepe Penceresi", lx_off=1.7)
    _arrow(ax, 19.55, 3.2, 16.85, 3.2, label="Vz < 0")
    _arrow(ax, 11.15, 3.2, 8.85, 3.2, label="Temas")

    fig.savefig(OUT_DIR / "04_uml_durum_diyagrami.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def _draw_entity(ax, x: float, y: float, w: float, title: str, fields: list[str], hdr_fc: str = "#1e3a8a") -> float:
    row_h = 0.44
    hdr_h = 0.72
    total_h = hdr_h + len(fields) * row_h + 0.25
    # Govde
    _box(ax, x, y, w, total_h, "", fc="#ffffff", ec="#334155", lw=1.4, pad=0.05, zorder=2)
    # Baslik
    _box(ax, x, y + total_h - hdr_h, w, hdr_h, title, fc=hdr_fc, ec="#334155", lw=1.2, text_color="#ffffff", bold=True, fontsize=9.5, pad=0.05, zorder=3)
    # Alanlar
    cur_y = y + total_h - hdr_h - 0.35
    for f in fields:
        ax.text(x + 0.25, cur_y, f, ha="left", va="center", fontsize=8.2, color="#1e293b", family="DejaVu Sans", zorder=4)
        cur_y -= row_h
    return total_h


def draw_05_erd() -> None:
    fig, ax = plt.subplots(figsize=(15, 9.8), dpi=300)
    ax.set_xlim(0, 30)
    ax.set_ylim(0, 19.5)
    ax.axis("off")

    ax.text(
        15,
        18.8,
        "Şekil 5: Veritabanı Varlık-İlişki Diyagramı (ERD — PostgreSQL / SQLAlchemy)",
        ha="center",
        va="center",
        fontsize=13.5,
        fontweight="bold",
        color="#0f172a",
    )

    _draw_entity(
        ax,
        1.0,
        13.0,
        6.6,
        "USERS",
        [
            "PK  id : INTEGER",
            "UK  email : VARCHAR(255)",
            "    full_name : VARCHAR(120)",
            "    password_hash : VARCHAR",
            "    created_at : TIMESTAMP",
        ],
        hdr_fc="#0f766e",
    )

    _draw_entity(
        ax,
        1.0,
        5.8,
        6.6,
        "VEHICLES",
        [
            "PK  id : INTEGER",
            "FK  user_id -> users.id",
            "    name : VARCHAR(120)",
            "    vehicle_type : VARCHAR(32)",
            "    dry_mass_kg : FLOAT",
            "    description : TEXT",
            "    created_at : TIMESTAMP",
        ],
        hdr_fc="#0369a1",
    )

    _draw_entity(
        ax,
        10.5,
        10.3,
        8.0,
        "FLIGHTS",
        [
            "PK  id : INTEGER",
            "FK  user_id -> users.id",
            "FK  vehicle_id -> vehicles.id",
            "    title : VARCHAR(180)",
            "    original_filename : VARCHAR",
            "    stored_path : VARCHAR",
            "    row_count : INTEGER",
            "    sample_rate_hz : FLOAT",
            "    column_mapping : JSON",
            "    status : VARCHAR(32)",
            "    processing_time_ms : FLOAT",
            "    processed_by_container : VARCHAR",
            "    uploaded_at : TIMESTAMP",
        ],
        hdr_fc="#1e3a8a",
    )

    _draw_entity(
        ax,
        21.2,
        10.4,
        7.8,
        "FLIGHT_METRICS",
        [
            "PK  id : INTEGER",
            "FK  flight_id -> flights.id (1:1)",
            "    apogee_altitude_m : FLOAT",
            "    apogee_asl_m : FLOAT",
            "    apogee_time_s : FLOAT",
            "    max_velocity_ms : FLOAT",
            "    max_descent_rate_ms : FLOAT",
            "    avg_recovery_descent_ms : FLOAT",
            "    max_accel_g / min_accel_g : FLOAT",
            "    flight_duration_s : FLOAT",
            "    min_pressure_hpa : FLOAT",
            "    max_temp_c : FLOAT",
            "    has_gps : BOOLEAN",
            "    downsampled_series : JSON",
        ],
        hdr_fc="#6d28d9",
    )

    _draw_entity(
        ax,
        10.5,
        2.0,
        7.8,
        "FLIGHT_PHASES",
        [
            "PK  id : INTEGER",
            "FK  flight_id -> flights.id",
            "    phase_name : VARCHAR(40)",
            "    start_time_s : FLOAT",
            "    end_time_s : FLOAT",
            "    start_alt_m : FLOAT",
            "    end_alt_m : FLOAT",
        ],
        hdr_fc="#b45309",
    )

    _draw_entity(
        ax,
        21.2,
        2.0,
        7.8,
        "TELEMETRY_ANOMALIES",
        [
            "PK  id : INTEGER",
            "FK  flight_id -> flights.id",
            "    anomaly_type : VARCHAR(48)",
            "    severity : VARCHAR(16)",
            "    timestamp_s : FLOAT",
            "    description : VARCHAR(512)",
        ],
        hdr_fc="#be123c",
    )

    # Iliski oklari
    _arrow(ax, 4.3, 12.9, 4.3, 10.0, label="1 : N (sahiptir)")
    _arrow(ax, 7.7, 14.6, 10.35, 14.6, label="1 : N (yükler)")
    _arrow(ax, 7.7, 8.2, 10.35, 11.8, label="1 : N")
    _arrow(ax, 18.6, 14.2, 21.05, 14.2, label="1 : 1 (özet)")
    _arrow(ax, 14.4, 10.15, 14.4, 6.2, label="1 : N (fazlar)")
    _arrow(ax, 18.6, 11.4, 21.05, 5.4, label="1 : N (anomaliler)")

    fig.savefig(OUT_DIR / "05_veritabani_erd.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    draw_01_architecture()
    draw_02_network_topology()
    draw_03_flowchart()
    draw_04_state_diagram()
    draw_05_erd()
    print(f"5 adet 300 DPI diyagram basariyla olusturuldu: {OUT_DIR}")


if __name__ == "__main__":
    main()
