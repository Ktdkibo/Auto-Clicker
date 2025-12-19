import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import time
import json
import os
from pynput import mouse, keyboard
from pynput.mouse import Button
from pynput.keyboard import Key, Listener as KeyboardListener

class AutoClicker:
    def __init__(self, root):
        self.root = root
        self.root.title("Auto Clicker")
        self.root.geometry("580x480")
        self.root.resizable(False, False)
        
        # Configure root grid
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        
        # Variabel
        self.clicking = False
        self.click_thread = None
        self.locations = []
        self.delay = tk.DoubleVar(value=1.0)
        self.repeat_mode = tk.StringVar(value="finite")
        self.repeat_count = tk.IntVar(value=1)
        self.toggle_hotkey = tk.StringVar(value="ctrl+x")
        
        # Keyboard listener
        self.keyboard_listener = None
        self.hotkey_pressed = {"start": False, "stop": False}
        
        # Mouse capture listener
        self.capture_listener = None
        self.capture_button = None
        
        # Hotkey capture listener (untuk dialog)
        self.hotkey_capture_listener = None
        self.toggle_hotkey_entry = None
        self.hotkey_setting_button = None
        
        # Setup UI
        self.setup_ui()
        self.load_settings()
        
        # Setup keyboard listener SETELAH load settings agar menggunakan hotkey yang benar
        self.setup_keyboard_listener()
        
        # Setup hotkey change callbacks
        self.toggle_hotkey.trace('w', self.update_button_text)
        
    def setup_ui(self):
        # Frame utama
        main_frame = ttk.Frame(self.root, padding="5")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(3, weight=1)
        
        # Section: Koordinat Lokasi
        coord_frame = ttk.LabelFrame(main_frame, text="Koordinat Lokasi Klik", padding="5")
        coord_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 4))
        coord_frame.columnconfigure(0, weight=1)
        
        # Input koordinat
        input_frame = ttk.Frame(coord_frame)
        input_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 4))
        
        # Baris pertama: Field input
        ttk.Label(input_frame, text="Nama:").grid(row=0, column=0, padx=(0, 2))
        self.name_entry = ttk.Entry(input_frame, width=12)
        self.name_entry.grid(row=0, column=1, padx=(0, 3))
        
        ttk.Label(input_frame, text="X:").grid(row=0, column=2, padx=(0, 2))
        self.x_entry = ttk.Entry(input_frame, width=7)
        self.x_entry.grid(row=0, column=3, padx=(0, 3))
        
        ttk.Label(input_frame, text="Y:").grid(row=0, column=4, padx=(0, 2))
        self.y_entry = ttk.Entry(input_frame, width=7)
        self.y_entry.grid(row=0, column=5, padx=(0, 3))
        
        ttk.Label(input_frame, text="Delay:").grid(row=0, column=6, padx=(0, 2))
        self.delay_entry = ttk.Spinbox(input_frame, from_=0.1, to=60.0, increment=0.1, 
                                       width=6)
        self.delay_entry.grid(row=0, column=7, padx=(0, 0))
        # Set default value dari delay global
        self.delay_entry.delete(0, tk.END)
        self.delay_entry.insert(0, str(self.delay.get()))
        
        # Baris kedua: Tombol
        button_row_frame = ttk.Frame(coord_frame)
        button_row_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 4))
        
        self.capture_button = ttk.Button(button_row_frame, text="Ambil Posisi", 
                                         command=self.capture_mouse_position)
        self.capture_button.grid(row=0, column=0, padx=(0, 4))
        self.add_location_button = ttk.Button(button_row_frame, text="Tambah", 
                  command=self.add_location)
        self.add_location_button.grid(row=0, column=1, padx=(0, 0))
        
        # List lokasi
        list_frame = ttk.Frame(coord_frame)
        list_frame.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 4))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)
        
        listbox_frame = ttk.Frame(list_frame)
        listbox_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        listbox_frame.columnconfigure(0, weight=1)
        
        self.locations_listbox = tk.Listbox(listbox_frame, height=4, width=50, font=("Consolas", 8))
        self.locations_listbox.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Bind event klik untuk load lokasi ke field input
        self.locations_listbox.bind("<ButtonRelease-1>", self.on_location_select)
        
        scrollbar = ttk.Scrollbar(listbox_frame, orient="vertical", command=self.locations_listbox.yview)
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.locations_listbox.config(yscrollcommand=scrollbar.set)
        
        button_frame = ttk.Frame(list_frame)
        button_frame.grid(row=1, column=0, pady=(2, 0))
        
        ttk.Button(button_frame, text="Hapus", 
                  command=self.remove_location, width=10).grid(row=0, column=0, padx=(0, 4))
        self.update_location_button = ttk.Button(button_frame, text="Update", 
                  command=self.update_location, width=10, state="disabled")
        self.update_location_button.grid(row=0, column=1, padx=(0, 4))
        ttk.Button(button_frame, text="Hapus Semua", 
                  command=self.clear_locations, width=10).grid(row=0, column=2, padx=(0, 0))
        
        # Section: Pengaturan
        settings_frame = ttk.LabelFrame(main_frame, text="Pengaturan", padding="5")
        settings_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 4))
        settings_frame.columnconfigure(0, weight=1)
        
        # Mode pengulangan
        repeat_frame = ttk.Frame(settings_frame)
        repeat_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 4))
        
        ttk.Label(repeat_frame, text="Mode:", width=8, anchor=tk.W).grid(row=0, column=0, sticky=tk.W, padx=(0, 3))
        
        ttk.Radiobutton(repeat_frame, text="X kali", 
                       variable=self.repeat_mode, value="finite",
                       command=self.toggle_repeat_count).grid(row=0, column=1, padx=(0, 3), sticky=tk.W)
        
        self.repeat_count_entry = ttk.Spinbox(repeat_frame, from_=1, to=9999, 
                                              textvariable=self.repeat_count, width=7, state="normal")
        self.repeat_count_entry.grid(row=0, column=2, padx=(0, 6), sticky=tk.W)
        
        ttk.Radiobutton(repeat_frame, text="Tanpa Henti", 
                       variable=self.repeat_mode, value="infinite",
                       command=self.toggle_repeat_count).grid(row=0, column=3, sticky=tk.W)
        
        # Hotkey (Start/Stop Toggle)
        hotkey_frame = ttk.Frame(settings_frame)
        hotkey_frame.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        ttk.Label(hotkey_frame, text="Hotkey:", width=8, anchor=tk.W).grid(
            row=0, column=0, sticky=tk.W, padx=(0, 3)
        )
        self.toggle_hotkey_entry = ttk.Entry(
            hotkey_frame, textvariable=self.toggle_hotkey, width=12, state="readonly"
        )
        self.toggle_hotkey_entry.grid(row=0, column=1, padx=(0, 3), sticky=tk.W)
        
        self.hotkey_setting_button = ttk.Button(
            hotkey_frame, text="Setting",
            command=self.open_hotkey_dialog, width=9
        )
        self.hotkey_setting_button.grid(row=0, column=2, sticky=tk.W)
        
        # Section: Kontrol
        control_frame = ttk.LabelFrame(main_frame, text="Kontrol", padding="5")
        control_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(0, 4))
        control_frame.columnconfigure(0, weight=1)
        control_frame.columnconfigure(1, weight=1)
        
        button_container = ttk.Frame(control_frame)
        button_container.grid(row=0, column=0, columnspan=2, pady=(0, 3))
        button_container.columnconfigure(0, weight=1)
        button_container.columnconfigure(1, weight=1)
        
        hotkey_display = self.format_key_display(self.toggle_hotkey.get()) if self.toggle_hotkey.get() else ""
        self.start_button = ttk.Button(button_container, text=f"Mulai ({hotkey_display})" if hotkey_display else "Mulai", 
                                      command=self.start_clicking, width=14)
        self.start_button.grid(row=0, column=0, padx=(0, 3))
        
        self.stop_button = ttk.Button(button_container, text=f"Stop ({hotkey_display})" if hotkey_display else "Stop", 
                                     command=self.stop_clicking, width=14, state="disabled")
        self.stop_button.grid(row=0, column=1, padx=(3, 0))
        
        # Status
        self.status_label = ttk.Label(control_frame, text="Status: Siap", 
                                      foreground="green", font=("Arial", 8, "bold"))
        self.status_label.grid(row=1, column=0, columnspan=2, pady=(2, 0))
        
        # Log
        log_frame = ttk.LabelFrame(main_frame, text="Log Aktivitas", padding="5")
        log_frame.grid(row=3, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=4, width=50, 
                                                  font=("Consolas", 8), wrap=tk.WORD)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.log_text.config(state="disabled")
        
    def toggle_repeat_count(self):
        if self.repeat_mode.get() == "finite":
            self.repeat_count_entry.config(state="normal")
        else:
            self.repeat_count_entry.config(state="disabled")
    
    def format_key_display(self, combo: str) -> str:
        """Format kombinasi key untuk display (CTRL+X bukan ctrl+x)"""
        if not combo or not combo.strip():
            return ""
        # Bersihkan combo dari karakter yang tidak valid
        combo = combo.strip()
        # Validasi: pastikan tidak ada karakter aneh seperti '[]'
        if '[]' in combo or combo.endswith('+') or combo.startswith('+'):
            return ""
        parts = combo.split("+")
        formatted = []
        for p in parts:
            p = p.strip()
            if not p:
                continue  # Skip empty parts
            p_lower = p.lower()
            if p_lower in ("ctrl", "shift", "alt", "cmd"):
                formatted.append(p_lower.upper())
            else:
                # Untuk main key, capitalize first letter atau uppercase jika single char
                if len(p_lower) == 1:
                    formatted.append(p_lower.upper())
                else:
                    formatted.append(p_lower.capitalize())
        if not formatted:
            return ""
        return "+".join(formatted)
    
    def update_button_text(self, *args):
        """Update button text berdasarkan hotkey toggle yang dipilih"""
        combo = self.toggle_hotkey.get()
        hotkey_display = self.format_key_display(combo) if combo else ""
        self.start_button.config(text=f"Mulai ({hotkey_display})" if hotkey_display else "Mulai")
        self.stop_button.config(text=f"Stop ({hotkey_display})" if hotkey_display else "Stop")
        # Update entry display juga
        if self.toggle_hotkey_entry:
            self.toggle_hotkey_entry.config(state="normal")
            self.toggle_hotkey_entry.delete(0, tk.END)
            self.toggle_hotkey_entry.insert(0, hotkey_display)
            self.toggle_hotkey_entry.config(state="readonly")
    
    def capture_mouse_position(self):
        """Menangkap posisi mouse saat ini"""
        # Cek jika sudah ada listener aktif
        if self.capture_listener and self.capture_listener.running:
            self.log("Sudah ada proses capture yang berjalan!")
            return
        
        self.log("Klik kiri di mana saja untuk menangkap posisi mouse...")
        
        def on_click(x, y, button, pressed):
            if pressed and button == Button.left:
                # Update UI di main thread
                self.root.after(0, lambda: self.update_coordinates(x, y))
                return False  # Stop listener
        
        # Start listener (non-blocking)
        self.capture_listener = mouse.Listener(on_click=on_click)
        self.capture_listener.start()
        
        # Update button untuk feedback visual
        if self.capture_button:
            self.capture_button.config(text="Klik di layar...", state="disabled")
        
        # Timeout setelah 30 detik
        self.root.after(30000, self.reset_capture_button)
    
    def update_coordinates(self, x, y):
        """Update koordinat di UI (thread-safe)"""
        self.x_entry.delete(0, tk.END)
        self.y_entry.delete(0, tk.END)
        self.x_entry.insert(0, str(int(x)))
        self.y_entry.insert(0, str(int(y)))
        
        # Set default delay
        if hasattr(self, 'delay_entry'):
            self.delay_entry.delete(0, tk.END)
            self.delay_entry.insert(0, str(self.delay.get()))
        
        self.log(f"Posisi ditangkap: ({int(x)}, {int(y)})")
        
        # Stop listener dan reset button
        if self.capture_listener and self.capture_listener.running:
            self.capture_listener.stop()
        if self.capture_button:
            self.capture_button.config(state="normal", text="Ambil Posisi Mouse")
    
    def reset_capture_button(self):
        """Reset capture button jika timeout"""
        if self.capture_button and self.capture_button.cget("state") == "disabled":
            self.capture_button.config(state="normal", text="Ambil Posisi Mouse")
            self.log("Capture timeout - silakan coba lagi")
        if self.capture_listener and self.capture_listener.running:
            self.capture_listener.stop()
    
    def open_hotkey_dialog(self):
        """Membuka dialog untuk setting hotkey"""
        # Simpan hotkey lama sebagai backup
        old_hotkey = self.toggle_hotkey.get()
        
        # Buat dialog modal
        dialog = tk.Toplevel(self.root)
        dialog.title("Hotkey Setting")
        dialog.geometry("450x200")
        dialog.resizable(False, False)
        dialog.transient(self.root)  # Modal dialog
        dialog.grab_set()  # Block main window
        
        # Center dialog
        dialog.update_idletasks()
        x = (dialog.winfo_screenwidth() // 2) - (450 // 2)
        y = (dialog.winfo_screenheight() // 2) - (200 // 2)
        dialog.geometry(f"450x200+{x}+{y}")
        
        # Frame utama
        main_frame = ttk.Frame(dialog, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Label
        ttk.Label(main_frame, text="Start / Stop", font=("Arial", 10, "bold")).pack(pady=(0, 10))
        
        # Entry field untuk hotkey (readonly, tapi bisa diklik untuk capture)
        hotkey_var = tk.StringVar(value=self.format_key_display(old_hotkey) if old_hotkey else "")
        hotkey_entry = ttk.Entry(main_frame, textvariable=hotkey_var, width=30, 
                                font=("Arial", 12), state="readonly", justify="center")
        hotkey_entry.pack(pady=(0, 10), ipady=5)
        
        # Instruksi
        instruction_label = ttk.Label(main_frame, 
                                     text="Klik field di atas lalu tekan kombinasi key yang diinginkan",
                                     font=("Arial", 9), foreground="gray")
        instruction_label.pack(pady=(0, 15))
        
        # Frame untuk button
        button_frame = ttk.Frame(main_frame)
        button_frame.pack()
        
        # Variabel untuk menyimpan hotkey baru (format internal)
        new_hotkey = [old_hotkey]  # Gunakan list untuk mutable reference

        # Flag untuk tracking apakah sedang capture (menggunakan event Tkinter,
        # bukan listener global pynput agar hasil lebih stabil)
        is_capturing = [False]

        def start_capture():
            """Mulai capture hotkey menggunakan event Tkinter (saat dialog aktif)."""
            if is_capturing[0]:
                return

            is_capturing[0] = True
            instruction_label.config(text="Tekan kombinasi key...", foreground="blue")
            hotkey_entry.config(state="normal")
            hotkey_entry.delete(0, tk.END)
            hotkey_entry.insert(0, "Tekan key...")
            hotkey_entry.config(state="readonly")

        def on_key_press(event):
            """Menangkap kombinasi key dari event Tkinter."""
            if not is_capturing[0]:
                return

            # Tentukan modifier dari event.state (Tkinter bitmask)
            mods = []
            state = event.state
            # Catatan: bitmask ini cukup untuk Windows; kita fokus ke Ctrl & Shift
            if state & 0x4:  # Control
                mods.append("ctrl")
            if state & 0x1:  # Shift
                mods.append("shift")

            # keysym bisa berupa 'Control_L', 'Shift_L', dll – abaikan jika hanya modifier
            key = event.keysym.lower()
            if key in ("control_l", "control_r", "shift_l", "shift_r",
                       "alt_l", "alt_r", "meta_l", "meta_r"):
                # Hanya modifier, tunggu key utama
                return

            # Gunakan satu huruf / keysym sebagai main key
            main_key = key
            # Untuk huruf, jadikan lowercase internal
            if len(main_key) == 1:
                main_key = main_key.lower()

            # Bentuk string internal: "ctrl+z", "shift+f5", atau hanya "z"
            # Sort modifier agar konsisten dengan format di setup_keyboard_listener
            parts = sorted(mods) + [main_key]
            key_str = "+".join(parts).strip("+")

            if not key_str:
                return

            new_hotkey[0] = key_str
            hotkey_display = self.format_key_display(key_str)

            # Update entry field di dialog
            hotkey_entry.config(state="normal")
            hotkey_entry.delete(0, tk.END)
            hotkey_entry.insert(0, hotkey_display if hotkey_display else key_str)
            hotkey_entry.config(state="readonly")

            instruction_label.config(
                text="Hotkey berhasil ditangkap. Klik OK untuk menyimpan atau Cancel untuk membatalkan.",
                foreground="green"
            )

            # Selesai capture; stop sampai user klik field lagi
            is_capturing[0] = False

        # Bind click event & key press pada dialog
        def on_entry_click(event):
            start_capture()

        hotkey_entry.bind("<Button-1>", on_entry_click)
        dialog.bind("<KeyPress>", on_key_press)
        
        def on_ok():
            """OK button: save hotkey baru"""
            # Stop listener jika masih aktif
            if self.hotkey_capture_listener:
                try:
                    if getattr(self.hotkey_capture_listener, "running", False):
                        self.hotkey_capture_listener.stop()
                except:
                    pass
                self.hotkey_capture_listener = None
            
            # Validasi hotkey
            if not new_hotkey[0] or not new_hotkey[0].strip():
                messagebox.showwarning("Peringatan", "Hotkey tidak valid! Silakan set hotkey terlebih dahulu.")
                return
            
            # Update hotkey - normalisasi ke lowercase untuk konsistensi
            hotkey_to_save = new_hotkey[0].strip().lower()
            self.toggle_hotkey.set(hotkey_to_save)
            
            # Verifikasi hotkey ter-update
            current_hotkey = self.toggle_hotkey.get()
            if current_hotkey != hotkey_to_save:
                self.log(f"Warning: Hotkey tidak ter-update! Expected: '{hotkey_to_save}', Got: '{current_hotkey}'")
            
            # Simpan pengaturan ke file
            self.save_settings()
            
            # Pastikan hotkey ter-set ulang setelah save untuk konsistensi
            self.toggle_hotkey.set(hotkey_to_save)
            
            # Verifikasi hotkey tersimpan
            saved_hotkey = self.toggle_hotkey.get()
            self.log(f"Hotkey tersimpan: '{saved_hotkey}'")
            
            # Update entry field di main window
            self.update_button_text()
            if self.toggle_hotkey_entry:
                combo = self.toggle_hotkey.get()
                hotkey_display = self.format_key_display(combo) if combo else ""
                self.toggle_hotkey_entry.config(state="normal")
                self.toggle_hotkey_entry.delete(0, tk.END)
                if hotkey_display:
                    self.toggle_hotkey_entry.insert(0, hotkey_display)
                self.toggle_hotkey_entry.config(state="readonly")
            
            # Restart keyboard listener
            def restart_listener():
                if self.keyboard_listener:
                    try:
                        self.keyboard_listener.stop()
                        time.sleep(0.1)
                    except:
                        pass
                
                # Baca hotkey dari StringVar
                current_hotkey = self.toggle_hotkey.get()
                
                # Jika kosong, gunakan nilai dari closure sebagai fallback
                if not current_hotkey or not current_hotkey.strip():
                    if hotkey_to_save:
                        self.toggle_hotkey.set(hotkey_to_save)
                        current_hotkey = hotkey_to_save
                        self.log(f"Hotkey di-set dari closure: '{current_hotkey}'")
                    else:
                        # Jika closure juga kosong, load dari file (hanya hotkey)
                        try:
                            if os.path.exists("settings.json"):
                                with open("settings.json", "r") as f:
                                    settings = json.load(f)
                                toggle_hotkey_value = settings.get("toggle_hotkey", "")
                                if toggle_hotkey_value and toggle_hotkey_value.strip():
                                    toggle_hotkey_value = toggle_hotkey_value.strip().lower()
                                    self.toggle_hotkey.set(toggle_hotkey_value)
                                    current_hotkey = toggle_hotkey_value
                                    self.log(f"Hotkey di-load dari file: '{current_hotkey}'")
                        except Exception as e:
                            self.log(f"Error loading hotkey from file: {e}")
                
                # Final check - jika masih kosong, gunakan default
                if not current_hotkey or not current_hotkey.strip():
                    current_hotkey = "ctrl+x"
                    self.toggle_hotkey.set(current_hotkey)
                    self.log(f"Hotkey menggunakan default: '{current_hotkey}'")
                
                self.log(f"Restart listener dengan hotkey: '{current_hotkey}'")
                self.setup_keyboard_listener()
                self.log("Hotkey Start/Stop diatur ke: " + self.format_key_display(current_hotkey))
            
            self.root.after(200, restart_listener)
            
            # Tutup dialog
            dialog.destroy()
        
        def on_cancel():
            """Cancel button: restore hotkey lama"""
            # Stop listener jika masih aktif
            if self.hotkey_capture_listener:
                try:
                    if getattr(self.hotkey_capture_listener, "running", False):
                        self.hotkey_capture_listener.stop()
                except:
                    pass
                self.hotkey_capture_listener = None
            
            # Restore hotkey lama (tidak perlu update karena tidak diubah)
            # Tutup dialog
            dialog.destroy()
        
        # OK dan Cancel button
        ttk.Button(button_frame, text="OK", command=on_ok, width=12).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=on_cancel, width=12).pack(side=tk.LEFT, padx=5)
        
        # Handle ESC key untuk cancel
        dialog.bind("<Escape>", lambda e: on_cancel())
        
        # Focus ke dialog
        dialog.focus_set()
    
    def get_key_name(self, key):
        """Get key name dalam format lowercase untuk tracking (hindari kode kontrol aneh)"""
        try:
            from pynput.keyboard import KeyCode
            if isinstance(key, KeyCode):
                # Regular character keys - gunakan char untuk menghindari \x1a
                if key.char:
                    char = key.char.lower()
                    # Validasi: pastikan char valid (bukan None atau empty)
                    if char and len(char) == 1:
                        return char
                    # Jika char tidak valid, coba dari vk
                    # Untuk karakter khusus, vk mungkin lebih reliable
                    if hasattr(key, 'vk') and key.vk:
                        # Map beberapa virtual key codes ke karakter
                        vk_map = {
                            219: '[',  # VK_OEM_4
                            221: ']',  # VK_OEM_6
                            220: '\\', # VK_OEM_5
                            186: ';',  # VK_OEM_1
                            222: "'",  # VK_OEM_7
                            188: ',',  # VK_OEM_COMMA
                            190: '.',  # VK_OEM_PERIOD
                            191: '/',  # VK_OEM_2
                        }
                        if key.vk in vk_map:
                            return vk_map[key.vk].lower()
                # Jika char tidak ada atau tidak valid, return empty
                return ""
            # Special keys (Key objects)
            if hasattr(key, 'name'):
                key_name = key.name.lower()
                # Normalize modifier names (handle left/right variants)
                if key_name in ['ctrl_l', 'ctrl_r']:
                    return 'ctrl'
                elif key_name in ['shift_l', 'shift_r']:
                    return 'shift'
                elif key_name in ['alt_l', 'alt_r', 'alt_gr']:
                    return 'alt'
                elif key_name == 'cmd':
                    return 'cmd'
                # Function keys dan special keys lainnya
                return key_name
            return ""
        except Exception as e:
            # Log error untuk debugging
            return ""
    
    def format_key_name(self, key):
        """Format key name menjadi string yang readable"""
        try:
            if hasattr(key, 'name'):
                # Special keys
                special_keys = ['space', 'enter', 'tab', 'esc', 'backspace', 'delete', 
                               'shift', 'ctrl', 'alt', 'cmd']
                if key.name in special_keys:
                    return key.name.capitalize()
                elif key.name.startswith('f') and len(key.name) > 1:
                    # Function keys: f1, f2, ..., f12
                    return key.name.upper()  # f1 -> F1
                else:
                    return key.name
            else:
                # Regular character keys (KeyCode)
                key_str = str(key).replace("'", "")
                if key_str.startswith('Key.'):
                    return key_str[4:].lower()  # Key.ctrl -> ctrl
                return key_str
        except:
            return str(key).replace("'", "")
    
    def update_hotkey(self, key_str):
        """Update hotkey toggle di UI (thread-safe)"""
        # Validasi: pastikan key_str tidak kosong
        if not key_str or not key_str.strip():
            self.log("Error: Hotkey tidak valid (kosong)")
            if hasattr(self, 'hotkey_capture_button'):
                self.hotkey_capture_button.config(state="normal", text="Tekan Key")
            return
        
        # Set hotkey
        self.toggle_hotkey.set(key_str.strip())
        if hasattr(self, 'hotkey_capture_button'):
            self.hotkey_capture_button.config(state="normal", text="Tekan Key")
        
        hotkey_display = self.format_key_display(key_str)
        self.log(f"Hotkey Start/Stop diatur ke: {hotkey_display}")
        
        # Stop listener dan reset ke None
        if hasattr(self, 'hotkey_capture_listener') and self.hotkey_capture_listener:
            try:
                if getattr(self.hotkey_capture_listener, "running", False):
                    self.hotkey_capture_listener.stop()
            except Exception as e:
                self.log(f"Error stopping hotkey capture listener: {e}")
            finally:
                # Selalu reset ke None untuk memastikan bisa capture lagi
                self.hotkey_capture_listener = None
        
        # Update button text dan entry field
        self.update_button_text()
        
        # Force update entry field untuk memastikan tampil
        if self.toggle_hotkey_entry:
            combo = self.toggle_hotkey.get()
            hotkey_display = self.format_key_display(combo) if combo else ""
            self.toggle_hotkey_entry.config(state="normal")
            self.toggle_hotkey_entry.delete(0, tk.END)
            if hotkey_display:
                self.toggle_hotkey_entry.insert(0, hotkey_display)
            else:
                # Jika display kosong, tampilkan raw value
                if combo:
                    self.toggle_hotkey_entry.insert(0, combo)
            self.toggle_hotkey_entry.config(state="readonly")
            # Debug log
            self.log(f"Debug: Entry field di-update dengan '{hotkey_display or combo}'")
        
        # Restart keyboard listener dengan hotkey baru (dengan sedikit delay untuk memastikan listener lama benar-benar stop)
        def restart_listener():
            if self.keyboard_listener:
                try:
                    self.keyboard_listener.stop()
                    # Tunggu sebentar untuk memastikan listener benar-benar stop
                    time.sleep(0.1)
                except:
                    pass
            # Setup listener baru dengan hotkey yang sudah di-update
            self.setup_keyboard_listener()
            self.log("Keyboard listener di-restart dengan hotkey baru")
        
        self.root.after(200, restart_listener)  # Delay 200ms untuk memastikan listener lama stop
    
    def reset_hotkey_capture_button(self):
        """Reset capture button jika timeout"""
        if hasattr(self, 'hotkey_capture_button') and self.hotkey_capture_button.cget("state") == "disabled":
            self.hotkey_capture_button.config(state="normal", text="Tekan Key")
            self.log("Capture hotkey timeout - silakan coba lagi")
        
        # Stop listener dan reset ke None
        if hasattr(self, 'hotkey_capture_listener') and self.hotkey_capture_listener:
            try:
                if getattr(self.hotkey_capture_listener, "running", False):
                    self.hotkey_capture_listener.stop()
            except Exception as e:
                self.log(f"Error stopping hotkey capture listener: {e}")
            finally:
                # Selalu reset ke None untuk memastikan bisa capture lagi
                self.hotkey_capture_listener = None
    
    def add_location(self):
        """Menambahkan lokasi ke daftar"""
        try:
            name = self.name_entry.get().strip()
            if not name:
                name = f"Lokasi {len(self.locations) + 1}"  # Default name jika kosong
            
            x = int(self.x_entry.get())
            y = int(self.y_entry.get())
            delay = float(self.delay_entry.get())
            
            if delay < 0.1:
                messagebox.showerror("Error", "Delay minimal 0.1 detik!")
                return
            
            location = {"name": name, "x": x, "y": y, "delay": delay}
            
            # Tidak ada pengecekan duplikat - user bisa menambahkan lokasi sebanyak yang diinginkan
            # bahkan dengan koordinat atau nama yang sama
            self.locations.append(location)
            self.locations_listbox.insert(tk.END, f"{name}: ({x}, {y}) - Delay: {delay}s")
            self.log(f"Lokasi ditambahkan: {name} ({x}, {y}) dengan delay {delay}s")
            
            # Clear field setelah tambah lokasi
            self.name_entry.delete(0, tk.END)
            self.x_entry.delete(0, tk.END)
            self.y_entry.delete(0, tk.END)
            self.delay_entry.delete(0, tk.END)
            self.delay_entry.insert(0, str(self.delay.get()))
            
            # Pastikan update button disabled dan add button enabled
            if hasattr(self, 'update_location_button'):
                self.update_location_button.config(state="disabled")
            if hasattr(self, 'add_location_button'):
                self.add_location_button.config(state="normal")
            
            # Clear editing index jika ada
            if hasattr(self, 'editing_index'):
                delattr(self, 'editing_index')
        except ValueError:
            messagebox.showerror("Error", "Koordinat dan delay harus berupa angka!")
    
    def remove_location(self):
        """Menghapus lokasi terpilih"""
        selection = self.locations_listbox.curselection()
        if selection:
            index = selection[0]
            location = self.locations[index]
            name = location.get('name', f"Lokasi {index + 1}")
            self.locations.pop(index)
            self.locations_listbox.delete(index)
            self.log(f"Lokasi dihapus: {name}")
        else:
            messagebox.showwarning("Peringatan", "Pilih lokasi yang ingin dihapus!")
    
    def clear_locations(self):
        """Menghapus semua lokasi"""
        if messagebox.askyesno("Konfirmasi", "Hapus semua lokasi?"):
            self.locations.clear()
            self.locations_listbox.delete(0, tk.END)
            self.log("Semua lokasi dihapus")
            # Reset update button state
            if hasattr(self, 'update_location_button'):
                self.update_location_button.config(state="disabled")
    
    def on_location_select(self, event):
        """Handler saat lokasi dipilih di listbox"""
        selection = self.locations_listbox.curselection()
        if selection:
            self.load_location_to_fields(selection[0])
    
    def load_location_to_fields(self, index):
        """Mengisi field input dengan data lokasi yang dipilih"""
        if 0 <= index < len(self.locations):
            location = self.locations[index]
            # Isi field Nama, X, Y, dan Delay
            self.name_entry.delete(0, tk.END)
            self.name_entry.insert(0, location.get('name', f"Lokasi {index + 1}"))
            self.x_entry.delete(0, tk.END)
            self.x_entry.insert(0, str(location['x']))
            self.y_entry.delete(0, tk.END)
            self.y_entry.insert(0, str(location['y']))
            self.delay_entry.delete(0, tk.END)
            self.delay_entry.insert(0, str(location['delay']))
            
            # Enable update button dan disable add button
            if hasattr(self, 'update_location_button'):
                self.update_location_button.config(state="normal")
            if hasattr(self, 'add_location_button'):
                self.add_location_button.config(state="disabled")
            
            # Simpan index yang sedang di-edit
            self.editing_index = index
    
    def update_location(self):
        """Update lokasi yang dipilih"""
        if not hasattr(self, 'editing_index'):
            messagebox.showwarning("Peringatan", "Pilih lokasi yang ingin di-update terlebih dahulu!")
            return
        
        index = self.editing_index
        if index < 0 or index >= len(self.locations):
            messagebox.showwarning("Peringatan", "Lokasi tidak valid!")
            return
        
        try:
            name = self.name_entry.get().strip()
            if not name:
                name = f"Lokasi {index + 1}"  # Default name jika kosong
            
            x = int(self.x_entry.get())
            y = int(self.y_entry.get())
            delay = float(self.delay_entry.get())
            
            if delay < 0.1:
                messagebox.showerror("Error", "Delay minimal 0.1 detik!")
                return
            
            # Update lokasi
            self.locations[index]['name'] = name
            self.locations[index]['x'] = x
            self.locations[index]['y'] = y
            self.locations[index]['delay'] = delay
            
            # Update listbox
            self.locations_listbox.delete(index)
            self.locations_listbox.insert(index, f"{name}: ({x}, {y}) - Delay: {delay}s")
            self.locations_listbox.selection_clear(0, tk.END)
            self.locations_listbox.selection_set(index)
            
            self.log(f"Lokasi di-update: {name} ({x}, {y}) dengan delay {delay}s")
            
            # Reset field dan button state
            self.name_entry.delete(0, tk.END)
            self.x_entry.delete(0, tk.END)
            self.y_entry.delete(0, tk.END)
            self.delay_entry.delete(0, tk.END)
            self.delay_entry.insert(0, str(self.delay.get()))
            
            if hasattr(self, 'update_location_button'):
                self.update_location_button.config(state="disabled")
            if hasattr(self, 'add_location_button'):
                self.add_location_button.config(state="normal")
            
            # Clear editing index
            if hasattr(self, 'editing_index'):
                delattr(self, 'editing_index')
                
        except ValueError:
            messagebox.showerror("Error", "Koordinat dan delay harus berupa angka!")
    
    def setup_keyboard_listener(self):
        """Setup keyboard listener untuk hotkey (support kombinasi)"""
        # Stop listener lama jika ada
        if self.keyboard_listener:
            try:
                self.keyboard_listener.stop()
            except:
                pass
        
        # Track modifier keys yang sedang ditekan (global untuk listener)
        pressed_modifiers = set()
        
        def on_press(key):
            nonlocal pressed_modifiers
            try:
                key_name = self.get_key_name(key)
                
                # Skip jika key_name kosong
                if not key_name:
                    return True
                
                # Track modifier keys
                if key_name in ['ctrl', 'shift', 'alt', 'cmd']:
                    pressed_modifiers.add(key_name)
                    return True  # Continue listening
                
                # Ini adalah main key - gunakan get_key_name untuk konsistensi
                main_key = key_name
                
                # Skip jika main_key kosong
                if not main_key:
                    return True
                
                # Format kombinasi key untuk comparison
                if pressed_modifiers:
                    modifiers_str = '+'.join(sorted(pressed_modifiers))
                    key_str = f"{modifiers_str}+{main_key}"
                else:
                    key_str = main_key
                
                # Get current hotkey value (lowercase untuk comparison)
                toggle_hotkey = self.toggle_hotkey.get().lower().strip()
                key_str_lower = key_str.lower().strip()
                
                # Debug log untuk troubleshooting - perbaiki closure issue
                if key_str_lower:
                    def log_debug(k=key_str_lower):
                        current_hotkey = self.toggle_hotkey.get().lower().strip()
                        self.log(f"Debug: Pressed '{k}' vs Saved '{current_hotkey}' - Match: {k == current_hotkey}")
                    self.root.after(0, log_debug)
                
                # Validasi: pastikan toggle_hotkey tidak kosong
                if not toggle_hotkey or not toggle_hotkey.strip():
                    return True  # Skip jika hotkey kosong
                
                # Check if pressed key matches toggle hotkey
                if key_str_lower and toggle_hotkey and key_str_lower == toggle_hotkey:
                    # Toggle behavior: jika belum running -> start, jika sudah running -> stop
                    if not self.clicking:
                        self.root.after(0, self.start_clicking)
                    else:
                        self.root.after(0, self.stop_clicking)
            except Exception as e:
                pass  # Ignore errors
        
        def on_release(key):
            nonlocal pressed_modifiers
            try:
                key_name = self.get_key_name(key)
                # Remove modifier dari set saat dilepas
                if key_name in ['ctrl', 'shift', 'alt', 'cmd']:
                    pressed_modifiers.discard(key_name)
            except:
                pass
        
        self.keyboard_listener = KeyboardListener(on_press=on_press, on_release=on_release)
        self.keyboard_listener.start()
    
    def start_clicking(self):
        """Memulai auto-clicking"""
        if not self.locations:
            messagebox.showwarning("Peringatan", "Tambahkan minimal satu lokasi terlebih dahulu!")
            return
        
        if self.clicking:
            return
        
        self.clicking = True
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")
        self.status_label.config(text="Status: Berjalan", foreground="red")
        
        self.click_thread = threading.Thread(target=self.click_loop, daemon=True)
        self.click_thread.start()
        self.log("Auto-clicker dimulai")
    
    def stop_clicking(self):
        """Menghentikan auto-clicking"""
        if not self.clicking:
            return
        
        self.clicking = False
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")
        self.status_label.config(text="Status: Dihentikan", foreground="orange")
        self.log("Auto-clicker dihentikan")
    
    def click_loop(self):
        """Loop utama untuk clicking"""
        mouse_controller = mouse.Controller()
        
        if self.repeat_mode.get() == "infinite":
            cycles = float('inf')
        else:
            cycles = self.repeat_count.get()
        
        cycle_count = 0
        
        while self.clicking and cycle_count < cycles:
            for i, loc in enumerate(self.locations):
                if not self.clicking:
                    break
                
                x, y = loc["x"], loc["y"]
                delay = loc["delay"]
                name = loc.get("name", f"Lokasi {i+1}")
                
                # Pindah ke posisi dan klik
                mouse_controller.position = (x, y)
                time.sleep(0.05)  # Small delay untuk memastikan mouse sudah di posisi
                mouse_controller.click(Button.left, 1)
                
                self.root.after(0, lambda idx=i+1, total=len(self.locations), 
                               cycle=cycle_count+1, x_coord=x, y_coord=y, loc_name=name: self.log(
                    f"Klik {idx}/{total} pada {loc_name} ({x_coord}, {y_coord}) - Putaran {cycle}"))
                
                # Delay sebelum klik berikutnya
                # Gunakan delay jika: bukan lokasi terakhir ATAU masih ada cycle berikutnya
                is_last_location = (i == len(self.locations) - 1)
                has_next_cycle = (cycle_count < cycles - 1)
                
                if not is_last_location or has_next_cycle:
                    time.sleep(delay)
            
            cycle_count += 1
        
        self.root.after(0, self.stop_clicking)
    
    def log(self, message):
        """Menambahkan log ke text area"""
        self.log_text.config(state="normal")
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        self.log_text.config(state="disabled")
    
    def save_settings(self):
        """Menyimpan pengaturan ke file"""
        # Validasi hotkey sebelum menyimpan
        hotkey_value = self.toggle_hotkey.get()
        if not hotkey_value or not hotkey_value.strip():
            # Jika hotkey kosong, gunakan default
            hotkey_value = "ctrl+x"
            self.toggle_hotkey.set(hotkey_value)
            self.log("Hotkey kosong, menggunakan default: ctrl+x")
        
        # Normalisasi hotkey ke lowercase untuk konsistensi
        hotkey_value = hotkey_value.strip().lower()
        
        # Update StringVar dengan nilai yang sudah dinormalisasi
        self.toggle_hotkey.set(hotkey_value)
        
        settings = {
            "locations": self.locations,
            "delay": self.delay.get(),
            "repeat_mode": self.repeat_mode.get(),
            "repeat_count": self.repeat_count.get(),
            "toggle_hotkey": hotkey_value
        }
        
        try:
            with open("settings.json", "w") as f:
                json.dump(settings, f, indent=4)
            self.log(f"Pengaturan disimpan. Hotkey: '{hotkey_value}'")
        except Exception as e:
            self.log(f"Error menyimpan pengaturan: {e}")
    
    def load_settings(self):
        """Memuat pengaturan dari file"""
        if os.path.exists("settings.json"):
            try:
                with open("settings.json", "r") as f:
                    settings = json.load(f)
                
                # Handle backward compatibility
                locations_raw = settings.get("locations", [])
                self.locations = []
                
                for i, loc in enumerate(locations_raw):
                    if isinstance(loc, dict):
                        # Format baru: sudah dictionary
                        # Pastikan ada field 'name', jika tidak tambahkan default
                        if 'name' not in loc:
                            loc['name'] = f"Lokasi {i + 1}"
                        self.locations.append(loc)
                    elif isinstance(loc, (list, tuple)) and len(loc) >= 2:
                        # Format lama: tuple (x, y)
                        x, y = loc[0], loc[1]
                        delay = settings.get("delay", 1.0)  # Gunakan delay global sebagai default
                        self.locations.append({"name": f"Lokasi {i + 1}", "x": x, "y": y, "delay": delay})
                
                self.delay.set(settings.get("delay", 1.0))
                self.repeat_mode.set(settings.get("repeat_mode", "finite"))
                self.repeat_count.set(settings.get("repeat_count", 1))
                # Load toggle_hotkey dengan backward compatibility
                toggle_hotkey_value = None
                if "toggle_hotkey" in settings:
                    toggle_hotkey_value = settings.get("toggle_hotkey", "ctrl+x")
                elif "start_hotkey" in settings:
                    # Backward compatibility: gunakan start_hotkey sebagai default
                    toggle_hotkey_value = settings.get("start_hotkey", "ctrl+x")
                else:
                    toggle_hotkey_value = "ctrl+x"
                
                # Validasi: pastikan hotkey tidak kosong
                if toggle_hotkey_value and toggle_hotkey_value.strip():
                    # Normalisasi ke lowercase untuk konsistensi
                    toggle_hotkey_value = toggle_hotkey_value.strip().lower()
                    self.toggle_hotkey.set(toggle_hotkey_value)
                else:
                    # Jika kosong, set default
                    self.toggle_hotkey.set("ctrl+x")
                    self.log("Hotkey kosong, menggunakan default: ctrl+x")
                
                # Update listbox dengan format baru (dengan nama)
                for i, loc in enumerate(self.locations):
                    x, y = loc["x"], loc["y"]
                    delay = loc["delay"]
                    name = loc.get("name", f"Lokasi {i+1}")
                    self.locations_listbox.insert(tk.END, f"{name}: ({x}, {y}) - Delay: {delay}s")
                
                self.toggle_repeat_count()
                self.update_button_text()
                
                # Force update entry field setelah load
                if self.toggle_hotkey_entry:
                    combo = self.toggle_hotkey.get()
                    hotkey_display = self.format_key_display(combo) if combo else ""
                    self.toggle_hotkey_entry.config(state="normal")
                    self.toggle_hotkey_entry.delete(0, tk.END)
                    if hotkey_display:
                        self.toggle_hotkey_entry.insert(0, hotkey_display)
                    self.toggle_hotkey_entry.config(state="readonly")
                
                # Note: setup_keyboard_listener() akan dipanggil setelah load_settings() di __init__
                # Jadi tidak perlu restart listener di sini
                
                self.log("Pengaturan dimuat")
            except Exception as e:
                self.log(f"Error memuat pengaturan: {e}")
    
    def on_closing(self):
        """Handler saat aplikasi ditutup"""
        self.save_settings()
        self.clicking = False
        if self.keyboard_listener:
            self.keyboard_listener.stop()
        if self.capture_listener and self.capture_listener.running:
            self.capture_listener.stop()
        if hasattr(self, 'hotkey_capture_listener') and self.hotkey_capture_listener and self.hotkey_capture_listener.running:
            self.hotkey_capture_listener.stop()
        self.root.destroy()

def main():
    root = tk.Tk()
    app = AutoClicker(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()

