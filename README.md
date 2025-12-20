# Auto Clicker v1.3

Aplikasi desktop untuk otomatisasi klik mouse dengan berbagai fitur konfigurasi.

## 📥 Download

[Download AutoClicker.exe v1.3](https://github.com/Ktdkibo/Auto-Clicker/releases/latest)

## ✨ Fitur

- ✅ Multiple lokasi klik dengan koordinat custom
- ✅ **Nama lokasi** - Berikan nama custom untuk setiap lokasi agar mudah diidentifikasi
- ✅ Pengaturan delay per lokasi (0.1 - 60 detik)
- ✅ Mode pengulangan: terbatas (X kali) atau tanpa henti
- ✅ Hotkey global untuk start/stop (dapat dikustomisasi)
- ✅ Capture posisi mouse secara real-time
- ✅ Edit lokasi dengan klik (tanpa perlu hapus/tambah)
- ✅ Log aktivitas untuk monitoring dengan nama lokasi
- ✅ Auto-save/load pengaturan
- ✅ **UI modern dan compact** - Font Segoe UI, spacing konsisten, semua teks tampil penuh
- ✅ **Layout responsif** - Window lebih lebar (680px) untuk kenyamanan
- ✅ **Drag & Drop** - Reorder lokasi klik dengan drag and drop di listbox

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

## 🚀 Cara Menggunakan

1. **Tambah Lokasi Klik:**
   - Masukkan nama lokasi (opsional, akan auto-generate jika kosong)
   - Klik "Capture Position" lalu klik di layar untuk menangkap koordinat
   - Atau masukkan koordinat X dan Y manual
   - Set delay (detik) untuk lokasi tersebut
   - Klik "Add"

2. **Edit Lokasi:**
   - Klik lokasi di daftar untuk memuat ke field input
   - Edit nama, koordinat, atau delay
   - Klik "Update"

3. **Reorder Lokasi:**
   - Drag and drop item di listbox untuk mengubah urutan klik
   - Urutan klik akan mengikuti urutan di listbox (atas ke bawah)

4. **Atur Hotkey:**
   - Klik "⚙ Settings" di bawah field Hotkey
   - Tekan kombinasi key yang diinginkan
   - Klik OK

5. **Mulai Auto-Clicker:**
   - Klik "Start" atau tekan hotkey yang sudah diatur
   - Untuk stop, klik "Stop" atau tekan hotkey lagi

## 📋 System Requirements

- Windows 7/8/10/11
- Tidak perlu install Python (standalone executable)

## ⚠️ Catatan

- Aplikasi akan menyimpan pengaturan di file `settings.json` di folder yang sama dengan executable
- Hotkey bekerja secara global (dapat digunakan meskipun aplikasi tidak aktif)
- Beberapa antivirus mungkin mendeteksi sebagai false positive karena menggunakan keyboard/mouse automation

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

## 📝 Changelog

### v1.3 (Latest)
- ✨ **Fitur baru**: Drag & Drop - Reorder lokasi klik dengan drag and drop di listbox
- 🎨 **UI Overhaul**: Font Segoe UI 9pt untuk semua komponen
- 🎨 **UI Improvement**: Padding dan spacing konsisten (8-12px)
- 🎨 **UI Improvement**: Semua teks tombol tampil penuh tanpa terpotong
- 🎨 **UI Improvement**: Button auto-sizing dengan minsize yang tepat
- 🎨 **UI Improvement**: Window lebih lebar (680px) untuk kenyamanan
- 🎨 **UI Improvement**: Button Settings dipindah ke bawah hotkey entry
- 🎨 **UI Improvement**: Input fields lebih compact (width 10)
- 🔧 **Improvement**: Height tombol dan input konsisten (30-32px)
- 🐛 **Fix**: Teks "Capture Position", "Delete All", "Start (CTRL+Space)" tampil penuh
- 🐛 **Fix**: Field Hotkey cukup lebar untuk shortcut panjang

### v1.1
- ✨ **Fitur baru**: Nama lokasi - Berikan nama custom untuk setiap lokasi
- 🎨 **UI Improvement**: Interface lebih compact dan simple
- 🔧 **Improvement**: Multiple lokasi tanpa batasan (bisa duplikat koordinat)
- 📝 **Improvement**: Log menampilkan nama lokasi untuk tracking yang lebih mudah
- 🐛 **Fix**: Backward compatibility untuk lokasi lama tanpa nama

### v1.0 (Initial Release)
- Fitur multiple lokasi klik
- Hotkey global untuk start/stop dengan kustomisasi
- Edit delay lokasi dengan klik
- Auto-save/load settings
- Log aktivitas

## 📄 License

Free to use and distribute.

