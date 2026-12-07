# Microsoft Azure Ubuntu VM Dağıtım ve Deneysel Ölçekleme Rehberi

Bu rehber, **Uçuş Sonrası Telemetri CSV Analiz ve Raporlama Portalı** projesini Microsoft Azure üzerinde IaaS Sanal Makine (VM) ve Docker Compose çoklu konteyner mimarisiyle canlıya almak ve TBL345 dersi için gereken sanallaştırma kanıtlarını/ölçekleme deneylerini toplamak üzere hazırlanmıştır.

---

## 1. Azure Portal Üzerinden Sanal Makine (VM) Oluşturma

1. [Azure Portal](azur) üzerinden **Virtual Machines (Sanal Makineler) → Create → Azure virtual machine** adımlarını izleyin.
2. Temel ayarlar:
   - **Image:** `Ubuntu Server 22.04 LTS` veya `24.04 LTS` (x64)
   - **Size:** `Standard_B2s` (2 vCPU, 4 GB RAM — çoklu API replikası ve 100K satır CSV deneyleri için önerilir; bütçe kısıtlıysa `Standard_B1s` de çalışır)
   - **Authentication type:** SSH public key veya Password
3. **Networking (Ağ) / Inbound port rules:**
   - `SSH (22)` ve `HTTP (80)` portlarını **Allow** olarak seçin.
   - VM oluşturulduktan sonra **Networking → Network Security Group (NSG)** ekranının ekran görüntüsünü raporun **Ağ Sanallaştırma** bölümü için kaydedin.

---

## 2. Proje Dosyalarını Azure VM'e Aktarma ve Kurulum

Windows bilgisayarınızdan PowerShell açıp proje klasörünü SCP ile VM'e gönderin (veya GitHub üzerinden `git clone` yapın):

```powershell
scp -r c:\Users\pc\Desktop\bulut <kullanici>@<AZURE_VM_IP>:~/bulut-telemetri
```

Ardından SSH ile VM'e bağlanıp tek komutluk kurulum betiğini çalıştırın:

```bash
ssh <kullanici>@<AZURE_VM_IP>
cd ~/bulut-telemetri
chmod +x deploy/azure/setup_azure_vm.sh
bash deploy/azure/setup_azure_vm.sh 2
```

Kurulum tamamlandığında tarayıcınızdan `http://<AZURE_VM_IP>` adresine girerek web portalına erişebilirsiniz.

---

## 3. Rapor İçin 4 Sanallaştırma Katmanı Doğrulama Komutları

Aşağıdaki komutların terminal çıktılarını ve ekran görüntülerini proje raporunun 4. ve 5. bölümlerinde kullanabilirsiniz:

| Sanallaştırma Türü | Doğrulama Komutu | Açıklama |
| :--- | :--- | :--- |
| **Sunucu Sanallaştırma (Hyper-V VM)** | `lscpu && free -h && hostnamectl` | Azure Hyper-V hipervizörü üzerinde ayrılmış sanal CPU ve RAM'i gösterir. |
| **Uygulama Sanallaştırma (Docker)** | `docker compose ps` | `gateway` (Nginx), `api` (FastAPI) ve `postgres` konteynerlerinin durumunu gösterir. |
| **Ağ Sanallaştırma (İzole Ağlar)** | `docker network ls && docker network inspect bulut-telemetri_backend_net` | `frontend_net` ve dış erişime kapalı (`Internal: true`) `backend_net` ağlarını kanıtlar. |
| **Depolama Sanallaştırma (Volumes)** | `docker volume ls && df -h` | Kalıcı `pg_data` ve paylaşımlı `csv_uploads` sanal disk birimlerini gösterir. |

---

## 4. Yatay Ölçekleme (1, 2, 4 Konteyner) ve Deneysel Benchmark

Azure VM üzerinde 1, 2 ve 4 `api` konteyneri senaryolarını karşılaştırmak için:

```bash
# Python test ortamini hazirla (yalnizca benchmark calistirmak icin)
sudo apt-get install -y python3-venv
python3 -m venv .bench_venv
.bench_venv/bin/pip install httpx matplotlib pandas numpy scipy

# Senaryo A: 1 API Konteyneri
sudo docker compose up -d --scale api=1
.bench_venv/bin/python benchmarks/run_benchmarks.py --base-url http://localhost --label azure_1_replica --collect-docker-stats

# Senaryo B: 2 API Konteyneri
sudo docker compose up -d --scale api=2
.bench_venv/bin/python benchmarks/run_benchmarks.py --base-url http://localhost --label azure_2_replicas --collect-docker-stats

# Senaryo C: 4 API Konteyneri
sudo docker compose up -d --scale api=4
.bench_venv/bin/python benchmarks/run_benchmarks.py --base-url http://localhost --label azure_4_replicas --collect-docker-stats

# Uc senaryoyu tek karsilastirma grafiginde birlestir
.bench_venv/bin/python benchmarks/run_benchmarks.py --merge-dir benchmarks/results
```

Bu adımlar sonucunda `benchmarks/results/deney3_konteyner_olcekleme.png` dosyası otomatik üretilecektir.
