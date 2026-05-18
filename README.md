# PeletCalc — Kalkulator Formulasi Pakan Ikan

Aplikasi web untuk menghitung dan menyimpan formulasi pakan ikan (pelet) berdasarkan kandungan nutrisi bahan baku. Dirancang untuk dijalankan di server lokal/VPS sebagai layanan systemd.

## Fitur

- **Kalkulator nutrisi** — hitung protein, lemak, dan karbohidrat dari campuran bahan baku secara real-time
- **Preset jenis ikan** — target protein otomatis untuk berbagai jenis ikan (lele, nila, gurame, dll.)
- **Manajemen bahan baku** — tambah, edit, dan hapus bahan baku beserta kandungan nutrisinya
- **Simpan formulasi** — simpan resep formulasi ke database server dan bandingkan antar formulasi
- **Asisten AI** — integrasi Groq API untuk saran formulasi via chat
- **Proteksi PIN** — semua operasi tulis dilindungi PIN (default: `5882`)

## Struktur Proyek

```
pelet_calculator/
├── app.py          # Backend Flask + REST API
├── patch_api.py    # Skrip migrasi localStorage → API (dijalankan sekali)
├── pelet.db        # Database SQLite (dibuat otomatis)
├── pelet.service   # Systemd service file
└── static/
    └── index.html  # Frontend single-page application
```

## Instalasi

### Prasyarat

- Python 3.x
- pip

### Install dependensi

```bash
pip install flask
```

### Jalankan langsung

```bash
python3 app.py
```

Aplikasi akan berjalan di `http://0.0.0.0:9191`.

### Deploy sebagai systemd service

1. Salin file ke direktori web:

```bash
sudo cp -r . /var/www/pelet
```

2. Salin service file:

```bash
sudo cp pelet.service /etc/systemd/system/pelet.service
```

3. Aktifkan dan jalankan service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable pelet
sudo systemctl start pelet
```

4. Cek status:

```bash
sudo systemctl status pelet
```

## API Endpoints

| Method | Endpoint | Keterangan |
|--------|----------|------------|
| `POST` | `/api/verify-pin` | Verifikasi PIN |
| `GET` | `/api/bahan` | Ambil semua bahan baku |
| `POST` | `/api/bahan` | Simpan daftar bahan baku *(PIN required)* |
| `GET` | `/api/formulasi` | Ambil semua formulasi tersimpan |
| `POST` | `/api/formulasi` | Simpan formulasi baru *(PIN required)* |
| `DELETE` | `/api/formulasi/<id>` | Hapus formulasi *(PIN required)* |

### Contoh request

```bash
# Verifikasi PIN
curl -X POST http://localhost:9191/api/verify-pin \
  -H "Content-Type: application/json" \
  -d '{"pin": "5882"}'

# Ambil daftar bahan
curl http://localhost:9191/api/bahan
```

## Konfigurasi

### Ganti PIN

Edit `app.py`, ganti nilai `PIN_HASH` dengan SHA-256 dari PIN baru:

```python
import hashlib
print(hashlib.sha256("PIN_BARU".encode()).hexdigest())
```

### Groq API (Asisten AI)

Masukkan API key Groq melalui menu pengaturan di UI aplikasi. Key disimpan di `localStorage` browser.

## Migrasi dari localStorage

Jika sebelumnya data tersimpan di `localStorage` browser, jalankan skrip patch untuk migrasi ke API:

```bash
sudo python3 patch_api.py
sudo systemctl restart pelet
```
