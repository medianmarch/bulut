# Teknik Modelleme Diyagramları ve Sözde Kod (Pseudocode)

Bu doküman, TBL345 proje raporunun **2. Kullanılan Materyal, Metot ve Mimari** ile **3. Önerilen Yöntemin Modellenmesi** bölümlerinde doğrudan kullanılmak üzere hazırlanmış teknik diyagram kaynak kodlarını (Mermaid) ve algoritma sözde kodlarını içerir. Yüksek çözünürlüklü (300 DPI) PNG görseller `docs/diagrams/` klasöründedir.

---

## 1. Genel Sistem ve Sanallaştırma Mimarisi (`01_genel_mimari.png`)

```mermaid
flowchart TB
    Client["Web İstemcisi (Tarayıcı)"] -->|"HTTP Port 80"| NSG["Azure VNet & NSG Güvenlik Duvarı"]
    subgraph AzureCloud["Microsoft Azure Bulut Altyapısı (Hyper-V Type-1 Hypervisor)"]
        NSG --> AzureVM
        subgraph AzureVM["Ubuntu LTS Sanal Makine (Sunucu Sanallaştırma)"]
            subgraph DockerEngine["Docker Engine & Compose (Uygulama Sanallaştırma)"]
                subgraph FrontNet["frontend_net (Genel Köprü Ağı)"]
                    Nginx["Nginx Reverse Proxy & Load Balancer"]
                end
                subgraph BackNet["backend_net (İç İzole Ağ)"]
                    API1["telemetry-api Replikası 1 (FastAPI + Pandas/NumPy)"]
                    API2["telemetry-api Replikası 2..N (Yatay Ölçekleme)"]
                    Postgres[("PostgreSQL 16 Veritabanı")]
                end
                Nginx --> API1
                Nginx --> API2
                API1 --> Postgres
                API2 --> Postgres
            end
            subgraph Volumes["Docker Named Volumes (Depolama Sanallaştırma)"]
                VolDB[("pg_data")]
                VolCSV[("csv_uploads")]
            end
            Postgres --- VolDB
            API1 --- VolCSV
            API2 --- VolCSV
        end
    end
```

---

## 2. Ağ Topolojisi (`02_ag_topolojisi.png`)

```mermaid
flowchart LR
    Internet(("İnternet / Kullanıcı")) -->|"TCP 80 (HTTP) / TCP 22 (SSH)"| NSG["Azure NSG Güvenlik Duvarı"]
    NSG -->|"VNet Alt Ağı"| HostNIC["Azure VM Ağ Arayüzü (eth0)"]
    subgraph DockerHost["Docker Ağ Sanallaştırma Katmanı"]
        HostNIC -->|"Port Yönlendirme 80:80"| GW["gateway (Nginx)"]
        subgraph FNet["frontend_net (Bridge)"]
            GW <-->|"DNS Round-Robin /api/*"| API["api:8000 (1..N Replika)"]
        end
        subgraph BNet["backend_net (Internal: true - İnternete Kapalı)"]
            API <-->|"TCP 5432"| PG[("postgres:5432")]
        end
    end
```

---

## 3. Uygulama Akış Şeması — Flowchart (`03_akis_semasi_flowchart.png`)

```mermaid
flowchart TD
    A(["Başla"]) --> B["JWT / Demo Girişi Doğrula"]
    B --> C["Telemetri CSV Dosyası Seç"]
    C --> D["/api/flights/preview-columns ile Sütunları Algıla"]
    D --> E["Kullanıcı Sütun Eşleştirmesini Onayla (Column Mapping)"]
    E --> F["CSV'yi /api/flights/upload Üzerinden Yükle"]
    F --> G{"Zaman ve İrtifa/Basınç Geçerli mi?"}
    G -- "Hayır" --> H["400 Hata Mesajı Döndür"]
    G -- "Evet" --> I["Basınçtan Barometrik İrtifa Türet (Gerekirse ISA)"]
    I --> J["Savitzky-Golay Filtresi ile Gürültü Bastır"]
    J --> K["Apogee, Maks. Hız ve G-Kuvveti Hesapla"]
    K --> L["Uçuş Fazlarını ve Anomalileri Tespit Et"]
    L --> M["Veritabanına Kaydet ve Örneklenmiş Seri Üret"]
    M --> N["İnteraktif Grafikler ve PDF/JSON Rapor Sun"]
    N --> O(["Bitir"])
```

---

## 4. UML Durum Diyagramı — State Diagram (`04_uml_durum_diyagrami.png`)

### A) Sistem İşleme Durumları ve Aviyonik Uçuş Fazları

```mermaid
stateDiagram-v2
    [*] --> UPLOADED : CSV Sunucuya Alındı
    UPLOADED --> PROCESSING : Sütun Eşleştirme ve Analiz Başladı
    PROCESSING --> FAILED : Eksik Sütun / Bozuk Veri
    PROCESSING --> COMPLETED : Metrikler DB'ye Yazıldı

    state "Aviyonik Uçuş Fazları (COMPLETED İçi)" as FlightPhases {
        [*] --> PAD_IDLE : İrtifa <= 1.5m
        PAD_IDLE --> POWERED_ASCENT : Kalkış (İrtifa > Eşik veya Vz > 4 m/s)
        POWERED_ASCENT --> COASTING : Motor Yanma Sonu (Vz Tepe Noktası)
        COASTING --> APOGEE : İrtifa Tepe Penceresi
        APOGEE --> DESCENT : Alçalma Başladı (Vz < 0)
        DESCENT --> LANDED : İrtifa <= Eşik ve |Vz| < 2 m/s
        LANDED --> [*]
    }
```

---

## 5. Veritabanı Varlık-İlişki Diyagramı — ERD (`05_veritabani_erd.png`)

```mermaid
erDiagram
    USERS ||--o{ VEHICLES : "sahiptir"
    USERS ||--o{ FLIGHTS : "yukler"
    VEHICLES ||--o{ FLIGHTS : "gerceklestirir"
    FLIGHTS ||--|| FLIGHT_METRICS : "ozetlenir"
    FLIGHTS ||--o{ FLIGHT_PHASES : "fazlara_ayrilir"
    FLIGHTS ||--o{ TELEMETRY_ANOMALIES : "icerir"
```

---

## 6. Önerilen Algoritmaların Sözde Kodu (Pseudocode)

### Algoritma 1: Barometrik İrtifa Normalizasyonu ve Savitzky-Golay Gürültü Filtreleme

```text
ALGORİTMA TelemetriSinyalIsleme(CSV_Dosyasi, SutunEslestirme, PencereBoyutu)
GİRDİ:  Ham CSV verisi, kullanıcı sütun eşleştirmesi, Savitzky-Golay pencere boyutu W
ÇIKTI:  Temizlenmiş zaman t, filtrelenmiş irtifa alt_smooth, dikey hız vz, ivme accel_g

1.  BAŞLA
2.  Ayırıcıyı (',', ';', '\t') otomatik algıla ve CSV tablosunu yükle.
3.  SutunEslestirme içinden 'time' ve ('altitude' VEYA 'pressure') sütunlarını doğrula;
    eksikse HataFırlat("Zorunlu sütun eksik").
4.  Zaman vektörünü saniyeye dönüştür (milisaniye veya ISO tarih ise ölçekle),
    sırala ve tekrar eden zaman damgalarını temizle.
5.  t <- t - t[0]  // Uçuş başlangıcını t = 0 sn yap
6.  EĞER 'altitude' sütunu yoksa:
        P0 <- Medyan(pressure[0..9])
        alt_asl <- 44330 * (1 - (pressure / P0) ^ 0.190295)   // ISA Barometrik Formülü
    DEĞİLSE:
        alt_asl <- SayısalDeğer(altitude)
7.  pad_irtifa <- Medyan(alt_asl[0..9])
8.  alt_agl_raw <- alt_asl - pad_irtifa
9.  // Tekil aşırı sensör sıçramalarının filtreyi bozmasını önlemek için MAD tabanlı ön temizleme:
    alt_med <- KayanMedyan(alt_agl_raw, pencere=7)
    sigma_robust <- 1.4826 * Medyan(|alt_agl_raw - alt_med|)
    despiked <- alt_agl_raw içinde |alt_agl_raw - alt_med| > max(6 * sigma_robust, 20) olanları alt_med ile değiştir
10. EĞER Uzunluk(t) >= 7 İSE:
        W_uygun <- TekSayıyaYuvarla(Min(PencereBoyutu, Uzunluk(t) - 1))
        alt_smooth <- SavitzkyGolayFiltre(despiked, pencere=W_uygun, derece=2)
    DEĞİLSE:
        alt_smooth <- despiked
11. EĞER 'velocity_z' varsa vz <- SayısalDeğer(velocity_z)
    DEĞİLSE vz <- SayısalTürev(alt_smooth, t)
12. EĞER 'accel_z' varsa accel_g <- G_BirimineDönüştür(accel_z)
    DEĞİLSE accel_g <- SayısalTürev(vz, t) / 9.80665 + 1.0
13. DÖNDÜR (t, alt_agl_raw, alt_smooth, vz, accel_g)
14. BİTİR
```

### Algoritma 2: Tepe Noktası (Apogee), Uçuş Fazları Durum Makinesi ve Anomali Tespiti

```text
ALGORİTMA ApogeeVeFazAnalizi(t, alt_raw, alt_smooth, vz, accel_g)
GİRDİ:  Zaman t, ham/filtreli irtifa, dikey hız vz, ivme accel_g
ÇIKTI:  Apogee metrikleri, UcusFazlari listesi, Anomaliler listesi

1.  BAŞLA
2.  apogee_idx <- ArgMax(alt_smooth)
3.  apogee_alt <- alt_smooth[apogee_idx]
4.  apogee_t   <- t[apogee_idx]
5.  esik_irtifa <- Max(3.0, 0.02 * apogee_alt)
6.  // Kalkış (Liftoff) ve İniş (Landed) indekslerini bul:
    liftoff_idx <- (t <= apogee_t) VE (alt_smooth > esik_irtifa VEYA vz > 4.0) sağlayan ilk nokta öncesi
    landed_idx  <- (t > apogee_t) VE (alt_smooth <= esik_irtifa VE |vz| < 2.0) kalıcı başlangıç indeksi
    burnout_idx <- liftoff_idx .. apogee_idx aralığında ArgMax(vz)
7.  Faz segmentlerini sırayla oluştur:
        [0 .. liftoff_idx]          -> PAD_IDLE
        [liftoff_idx .. burnout_idx]-> POWERED_ASCENT
        [burnout_idx .. apogee_p1]  -> COASTING
        [apogee_p1 .. apogee_p2]    -> APOGEE
        [apogee_p2 .. landed_idx]   -> DESCENT
        [landed_idx .. Son]         -> LANDED
8.  Anomali Tarama:
        HER i = 0 .. Uzunluk(t)-2 İÇİN:
            EĞER (t[i+1] - t[i]) > Max(3.5 * Medyan(dt), 0.35) İSE:
                Anomaliler'e ekle ("PACKET_DROP", t[i])
        HER i = 0 .. Uzunluk(t)-1 İÇİN:
            EĞER |alt_raw[i] - alt_med[i]| > Max(6 * sigma_robust, 20.0) İSE:
                Anomaliler'e ekle ("SENSOR_SPIKE", t[i])
        EĞER Ortalama(|vz[DESCENT]|) > 12.0 İSE:
            Anomaliler'e ekle ("HIGH_DESCENT_RATE")
9.  Grafik performans optimizasyonu için kritik indeksleri (Apogee, faz geçişleri)
    koruyarak seriyi ~750 noktaya alt-örnekle (Downsampling).
10. DÖNDÜR (Metrikler, UcusFazlari, Anomaliler, OrneklenmisSeri)
11. BİTİR
```
