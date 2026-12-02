# 🚀 AeroDFS — Adaptive Fault-Tolerant Distributed File Storage

**AeroDFS** adalah sistem penyimpanan file terdistribusi (*Distributed File System*) berbasis arsitektur **Master-Worker** yang dirancang untuk menjamin ketersediaan data (*High Availability*), pemrosesan paralel (*Parallel I/O*), dan pemulihan mandiri (*Self-Healing*) secara otomatis ketika terjadi kegagalan *node*.

---

## ✨ Fitur Utama
1. **Health-Score Adaptive Load Balancing:** Master Node memantau kesehatan dan latensi setiap Data Node setiap 3 detik menggunakan skor dinamis (`0–100`) untuk memilih node tercepat saat operasi baca/tulis.
2. **Data Replication (Factor = 2):** Setiap file yang diunggah otomatis didistribusikan dan direplikasi ke 2 Data Node berbeda untuk mencegah kehilangan data (*zero data loss*).
3. **Automatic Self-Healing:** Ketika salah satu Data Node mengalami kegagalan (*offline*), Master Node segera mendeteksi penurunan replika dan menyalin ulang data secara otomatis ke node lain yang masih sehat.
4. **Real-Time Telemetry Dashboard:** Antarmuka web berbasis Flask untuk memantau status node, skor kesehatan, latensi (ms), distribusi *chunk*, dan log pemulihan secara langsung.

---

## 🏗️ Arsitektur & Struktur Proyek

```text
AeroDFS/
├── master/
│   ├── Dockerfile              # Image container untuk Master Node
│   └── master.py               # Orkestrator, metadata, health-check, self-healing & dashboard
├── datanode/
│   ├── Dockerfile              # Image container untuk Data Node
│   └── datanode.py             # Penyimpanan chunk lokal & endpoint baca/tulis
├── docker-compose.yml          # Orkestrasi cluster (1 Master + 3 DataNodes)
├── benchmark.py                # Skrip pengujian performa paralel & simulasi fault tolerance
├── hasil_benchmark_aerodfs.png # Grafik 2-panel evaluasi throughput & waktu akses
└── README.md                   # Dokumentasi proyek
```

---

## 🛠️ Prasyarat Sistem
* **Docker Desktop** (dengan WSL 2 / Docker Engine aktif)
* **Python 3.9+** (untuk menjalankan skrip pengujian `benchmark.py`)
* Library Python tambahan:
  ```bash
  pip install requests matplotlib
  ```

---

## 🚀 Cara Menjalankan Sistem

### 1. Menyalakan Cluster (1 Master + 3 Data Nodes)
Buka terminal di direktori utama `AeroDFS`, lalu jalankan:
```bash
docker compose up --build -d
```
* **Master Node (Dashboard & API):** `http://localhost:8000`
* **Data Nodes:** `datanode1`, `datanode2`, `datanode3` (berjalan pada jaringan internal Docker port `5000`)

### 2. Membuka Dashboard Monitoring
Buka browser dan kunjungi **`http://localhost:8000`** untuk memantau status seluruh node, *Health-Score*, dan log *Self-Healing* secara *real-time*.

### 3. Menjalankan Pengujian Performa & Simulasi Fault Tolerance
Untuk menguji beban kerja 100 file (50 MB) secara *Sequential* vs *Distributed Parallel* sekaligus menguji skenario kegagalan node:
```bash
python benchmark.py
```
Hasil metrik evaluasi akan tampil di terminal dan grafik perbandingan 2-panel otomatis tersimpan sebagai **`hasil_benchmark_aerodfs.png`**.

### 4. Pengujian Scalability (2 Node vs 3 Node)
Untuk menguji performa dengan jumlah *worker* yang berbeda:
* **Menonaktifkan 1 Data Node (menjadi 2 Data Nodes aktif):**
  ```bash
  docker stop aerodfs-datanode3
  ```
* **Mengaktifkan kembali seluruh Data Node (menjadi 3 Data Nodes aktif):**
  ```bash
  docker start aerodfs-datanode3
  ```

### 5. Menghentikan Seluruh Layanan
```bash
docker compose down
```

---

## 📊 Ringkasan Hasil Pengujian (100 File / 50 MB)

### A. Perbandingan Mode Eksekusi & Fault Tolerance (3 Data Nodes)
| Metrik Evaluasi | Sequential (Baseline) | Distributed Parallel (8 Workers) |
| :--- | :---: | :---: |
| **Waktu Eksekusi Upload** | 2,45 detik | **1,79 detik** |
| **Throughput Upload** | 19,93 MB/s | **27,31 MB/s** |
| **Average Latency Upload** | 24,2 ms | 140,1 ms |
| **Waktu Eksekusi Download** | 1,97 detik | **1,66 detik** |
| **Throughput Download** | 24,84 MB/s | **29,44 MB/s** |
| **Average Latency Download** | 19,4 ms | 130,1 ms |
| **Speedup (Upload)** | 1,00x | **1,37x** |
| **Parallel Efficiency (3 Node)** | — | **45,7%** |
| **Ketersediaan Data Pasca-Kegagalan** | — | **100% (20/20 file sukses)** |

### B. Evaluasi Scalability (Penambahan Worker Node)
| Konfigurasi Sistem | Waktu Upload (50 MB) | Throughput Upload | Speedup Relatif |
| :--- | :---: | :---: | :---: |
| **1 Worker (Sequential Baseline)** | 2,45 detik | 19,93 MB/s | 1,00x |
| **2 Data Nodes (Parallel)** | **1,84 detik** | **26,50 MB/s** | **1,33x** |
| **3 Data Nodes (Parallel)** | **1,79 detik** | **27,31 MB/s** | **1,37x** |

---

## 👥 Tim Pengembang
* **[Auliya Nadya]** — Arsitektur Master Node & Mekanisme Self-Healing
* **[Aam Aminah]** — Implementasi Data Node, Replikasi & Containerization (Docker)
* **[Refa Adinda]** — Benchmarking Performa, Analisis Scalability & Dokumentasi