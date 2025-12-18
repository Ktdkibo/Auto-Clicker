# Auto Clicker Desktop Application

Aplikasi auto-clicker desktop yang dapat dikonfigurasi dengan berbagai pengaturan.

## Fitur

- ✅ Klik pada multiple lokasi berdasarkan koordinat
- ✅ Pengaturan waktu jeda antar klik
- ✅ Mode pengulangan: terbatas atau tanpa henti
- ✅ Hotkey global untuk start/stop (F5-F10)
- ✅ Capture posisi mouse secara real-time
- ✅ Log aktivitas
- ✅ Auto-save/load settings

## Instalasi untuk Development

1. Install Python 3.7 atau lebih baru
2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Jalankan aplikasi:
```bash
python auto_clicker.py
```

## Membuat Executable (Untuk Distribusi)

### Windows:
```bash
build.bat
```

### Manual (Windows/Linux/Mac):
```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name "AutoClicker" auto_clicker.py
```

File executable akan ada di folder `dist/`

## Cara Menggunakan

1. **Tambah Lokasi Klik:**
   - Klik "Ambil Posisi Mouse" lalu klik di layar untuk menangkap koordinat
   - Atau masukkan koordinat X dan Y manual
   - Klik "Tambah Lokasi" untuk menambah ke daftar

2. **Atur Pengaturan:**
   - Set waktu jeda (detik) antar klik
   - Pilih mode pengulangan (terbatas atau tanpa henti)
   - Set hotkey untuk start/stop

3. **Mulai Auto-Clicker:**
   - Klik tombol "Mulai" atau tekan hotkey start (default: F6)
   - Untuk stop, klik "Stop" atau tekan hotkey stop (default: F7)

## Catatan

- Aplikasi akan menyimpan pengaturan secara otomatis di file `settings.json`
- Pastikan aplikasi yang ingin diklik tidak terhalang oleh jendela lain
- Hotkey bekerja secara global (dapat digunakan meskipun aplikasi tidak aktif)

## Troubleshooting

### Hotkey tidak berfungsi
- Pastikan tidak ada aplikasi lain yang menggunakan hotkey yang sama
- Coba restart aplikasi

### Mouse tidak bergerak ke posisi yang benar
- Pastikan koordinat yang dimasukkan sesuai dengan resolusi layar Anda
- Gunakan fitur "Ambil Posisi Mouse" untuk mendapatkan koordinat yang akurat

### Executable tidak berjalan
- Pastikan Windows Defender atau antivirus tidak memblokir aplikasi
- Coba jalankan sebagai administrator jika diperlukan

