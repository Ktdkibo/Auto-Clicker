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
        # Perbesar lebar window dari 580 ke 680 untuk memberikan lebih banyak ruang
        self.root.geometry("680x480")
        # Tetap fixed size untuk konsistensi (atau ubah ke True jika ingin bisa di-resize)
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
        
        # Drag and drop tracking
        self.drag_start_index = None
        self.drag_original_index = None  # Index awal sebelum drag dimulai
        self.drag_start_y = None
        self.is_dragging = False
        self.drag_threshold = 5
        
        # Setup UI
        self.setup_ui()
        self.load_settings()
        
        # Setup keyboard listener SETELAH load settings agar menggunakan hotkey yang benar
        self.setup_keyboard_listener()
        
        # Setup hotkey change callbacks
        self.toggle_hotkey.trace('w', self.update_button_text)
        
    def setup_modern_style(self):
        """Setup modern UI style dengan font Segoe UI dan spacing konsisten"""
        style = ttk.Style()
        style.theme_use('vista')
        
        # Font size dikurangi ke 9pt untuk compact UI
        default_font = ("Segoe UI", 9)
        style.configure("TLabel", font=default_font)
        # Padding dikurangi: horizontal 10px, vertical 5px untuk height ~30px
        style.configure("TButton", font=default_font, padding=(10, 5))
        # Entry padding dikurangi untuk height ~30px
        style.configure("TEntry", font=default_font, padding=(6, 4))
        style.configure("TSpinbox", font=default_font, padding=(6, 4))
        style.configure("TRadiobutton", font=default_font)
        style.configure("TLabelFrame", font=("Segoe UI", 9, "bold"))
        style.configure("TLabelFrame.Label", font=("Segoe UI", 9, "bold"))
        
        # Custom button styles dengan padding yang lebih compact
        style.configure("Primary.TButton", font=("Segoe UI", 9, "bold"), padding=(12, 6))
        style.configure("Secondary.TButton", font=("Segoe UI", 9), padding=(10, 5))
        style.configure("Danger.TButton", font=("Segoe UI", 9), padding=(10, 5))
        # Style untuk button dengan padding lebih kecil (Capture Position & Add)
        style.configure("Compact.TButton", font=("Segoe UI", 9), padding=(8, 4))
        
    def setup_ui(self):
        # Setup modern style
        self.setup_modern_style()
        
        # Frame utama - 2 kolom layout
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        main_frame.columnconfigure(0, weight=1)  # Kolom kiri
        main_frame.columnconfigure(1, weight=1)  # Kolom kanan
        main_frame.rowconfigure(1, weight=1)    # Row bawah untuk expand
        
        # Section: Control (Left Top)
        control_frame = ttk.LabelFrame(main_frame, text="Control", padding="10")
        control_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N), padx=(0, 8), pady=(0, 6))
        control_frame.columnconfigure(0, weight=1)
        control_frame.columnconfigure(1, weight=1)
        
        button_container = ttk.Frame(control_frame)
        button_container.grid(row=0, column=0, columnspan=2, pady=(0, 4), sticky=(tk.W, tk.E))
        # Tambahkan minsize untuk memastikan "Start (CTRL+Space)" tampil penuh
        button_container.columnconfigure(0, weight=1, minsize=140)
        button_container.columnconfigure(1, weight=1, minsize=140)
        
        hotkey_display = self.format_key_display(self.toggle_hotkey.get()) if self.toggle_hotkey.get() else ""
        
        self.start_button = ttk.Button(button_container, text=f"Start ({hotkey_display})" if hotkey_display else "Start", 
                                      command=self.start_clicking, style="Primary.TButton")
        self.start_button.grid(row=0, column=0, padx=(0, 8), pady=4, sticky=(tk.W, tk.E))
        
        self.stop_button = ttk.Button(button_container, text=f"Stop ({hotkey_display})" if hotkey_display else "Stop", 
                                     command=self.stop_clicking, style="Primary.TButton", state="disabled")
        self.stop_button.grid(row=0, column=1, padx=(8, 0), pady=4, sticky=(tk.W, tk.E))
        
        # Status
        self.status_label = ttk.Label(control_frame, text="Status: Ready", 
                                      foreground="green", font=("Segoe UI", 9, "bold"))
        self.status_label.grid(row=1, column=0, columnspan=2, pady=(4, 0))
        
        # Section: Settings (Right Top)
        settings_frame = ttk.LabelFrame(main_frame, text="Settings", padding="10")
        settings_frame.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.N), padx=(8, 0), pady=(0, 6))
        settings_frame.columnconfigure(0, weight=1)
        
        # Repeat mode
        repeat_frame = ttk.Frame(settings_frame)
        repeat_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 4))
        
        # Row 0: Repeat + spinbox + times
        ttk.Radiobutton(repeat_frame, text="Repeat", 
                       variable=self.repeat_mode, value="finite",
                       command=self.toggle_repeat_count).grid(row=0, column=0, padx=(0, 3), sticky=tk.W)
        
        self.repeat_count_entry = ttk.Spinbox(repeat_frame, from_=1, to=9999, 
                                              textvariable=self.repeat_count, width=6, state="normal")
        self.repeat_count_entry.grid(row=0, column=1, padx=(0, 3), sticky=tk.W)
        
        ttk.Label(repeat_frame, text="times").grid(row=0, column=2, padx=(0, 0), sticky=tk.W)
        
        # Row 1: Repeat until stopped (full width)
        ttk.Radiobutton(repeat_frame, text="Repeat until stopped", 
                       variable=self.repeat_mode, value="infinite",
                       command=self.toggle_repeat_count).grid(row=1, column=0, columnspan=3, sticky=tk.W, pady=(3, 0))
        
        # Hotkey (Start/Stop Toggle)
        hotkey_frame = ttk.Frame(settings_frame)
        hotkey_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(4, 0))
        # Configure columns untuk proper sizing - update minsize
        # Hapus column 2 karena button Settings dipindah ke bawah
        hotkey_frame.columnconfigure(0, weight=0, minsize=55)  # Label: cukup untuk "Hotkey:"
        hotkey_frame.columnconfigure(1, weight=1, minsize=110)  # Entry: dikurangi dari 140 untuk lebih pendek
        
        # Label dengan natural sizing (hapus width=8)
        ttk.Label(hotkey_frame, text="Hotkey:", anchor=tk.W).grid(
            row=0, column=0, sticky=tk.W, padx=(0, 8)
        )
        # Entry dengan width lebih kecil untuk lebih compact
        self.toggle_hotkey_entry = ttk.Entry(
            hotkey_frame, textvariable=self.toggle_hotkey, width=15, state="readonly"
        )
        self.toggle_hotkey_entry.grid(row=0, column=1, padx=(0, 0), sticky=(tk.W, tk.E))
        
        # Settings button dipindahkan ke bawah (row baru) - tetap full width tapi lebih compact
        self.hotkey_setting_button = ttk.Button(
            hotkey_frame, text="⚙ Settings",
            command=self.open_hotkey_dialog, style="Secondary.TButton"
        )
        self.hotkey_setting_button.grid(row=1, column=0, columnspan=2, pady=(4, 0), sticky=(tk.W, tk.E))
        
        # Section: Location List (Left Bottom - below Control)
        listbox_frame = ttk.LabelFrame(main_frame, text="Location List", padding="10")
        listbox_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 8))
        listbox_frame.columnconfigure(0, weight=1)
        listbox_frame.rowconfigure(0, weight=1)
        
        listbox_container = ttk.Frame(listbox_frame)
        listbox_container.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        listbox_container.columnconfigure(0, weight=1)
        listbox_container.rowconfigure(0, weight=1)
        
        self.locations_listbox = tk.Listbox(listbox_container, height=12, width=50, font=("Consolas", 9))
        self.locations_listbox.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Bind event untuk drag and drop dan select
        self.locations_listbox.bind("<Button-1>", self.on_listbox_press)
        self.locations_listbox.bind("<B1-Motion>", self.on_listbox_drag)
        self.locations_listbox.bind("<ButtonRelease-1>", self.on_listbox_release)
        
        scrollbar = ttk.Scrollbar(listbox_container, orient="vertical", command=self.locations_listbox.yview)
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.locations_listbox.config(yscrollcommand=scrollbar.set)
        
        # Buttons for listbox
        listbox_button_frame = ttk.Frame(listbox_frame)
        listbox_button_frame.grid(row=1, column=0, pady=(8, 0), sticky=(tk.W, tk.E))
        # Tambahkan minsize untuk memastikan "Delete All" tampil penuh
        listbox_button_frame.columnconfigure(0, weight=1, minsize=70)  # Delete
        listbox_button_frame.columnconfigure(1, weight=1, minsize=70)  # Update
        listbox_button_frame.columnconfigure(2, weight=1, minsize=90)  # Delete All (lebih besar)
        
        ttk.Button(listbox_button_frame, text="Delete", 
                  command=self.remove_location).grid(row=0, column=0, padx=(0, 8), pady=4, sticky=(tk.W, tk.E))
        self.update_location_button = ttk.Button(listbox_button_frame, text="Update", 
                  command=self.update_location, state="disabled")
        self.update_location_button.grid(row=0, column=1, padx=(0, 8), pady=4, sticky=(tk.W, tk.E))
        ttk.Button(listbox_button_frame, text="Delete All", 
                  command=self.clear_locations, style="Danger.TButton").grid(row=0, column=2, pady=4, sticky=(tk.W, tk.E))
        
        # Section: Input Coordinates (Right Bottom - below Settings)
        coord_frame = ttk.LabelFrame(main_frame, text="Click Location Coordinates", padding="10")
        coord_frame.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(8, 0))
        coord_frame.columnconfigure(0, weight=1)
        
        # Input koordinat
        input_frame = ttk.Frame(coord_frame)
        input_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 8))
        input_frame.columnconfigure(1, weight=1)
        
        # Field input - vertical for more compact
        ttk.Label(input_frame, text="Name:").grid(row=0, column=0, padx=(0, 8), pady=(0, 4), sticky=tk.W)
        self.name_entry = ttk.Entry(input_frame, width=10)  # Dikurangi dari 15 ke 10
        self.name_entry.grid(row=0, column=1, pady=(0, 4), sticky=(tk.W, tk.E))
        
        ttk.Label(input_frame, text="X:").grid(row=1, column=0, padx=(0, 8), pady=(0, 4), sticky=tk.W)
        self.x_entry = ttk.Entry(input_frame, width=10)  # Dikurangi dari 15 ke 10
        self.x_entry.grid(row=1, column=1, pady=(0, 4), sticky=(tk.W, tk.E))
        
        ttk.Label(input_frame, text="Y:").grid(row=2, column=0, padx=(0, 8), pady=(0, 4), sticky=tk.W)
        self.y_entry = ttk.Entry(input_frame, width=10)  # Dikurangi dari 15 ke 10
        self.y_entry.grid(row=2, column=1, pady=(0, 4), sticky=(tk.W, tk.E))
        
        ttk.Label(input_frame, text="Delay:").grid(row=3, column=0, padx=(0, 8), sticky=tk.W)
        self.delay_entry = ttk.Spinbox(input_frame, from_=0.1, to=60.0, increment=0.1, 
                                       width=10)  # Dikurangi dari 15 ke 10
        self.delay_entry.grid(row=3, column=1, sticky=(tk.W, tk.E))
        # Set default value dari delay global
        self.delay_entry.delete(0, tk.END)
        self.delay_entry.insert(0, str(self.delay.get()))
        
        # Buttons
        button_row_frame = ttk.Frame(coord_frame)
        button_row_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(4, 0))
        # Jangan bagi equal width - biarkan natural sizing
        # Column 0 (Capture Position): expand dengan minimum lebih kecil
        button_row_frame.columnconfigure(0, weight=1, minsize=120)  # Dikurangi dari 150 ke 120
        # Column 1 (Add): natural width saja
        button_row_frame.columnconfigure(1, weight=0, minsize=60)  # Dikurangi dari 70 ke 60
        
        # Capture Position button dengan padding lebih kecil
        self.capture_button = ttk.Button(
            button_row_frame, 
            text="Capture Position", 
            command=self.capture_mouse_position,
            style="Compact.TButton"  # Gunakan style dengan padding lebih kecil
        )
        self.capture_button.grid(row=0, column=0, padx=(0, 8), sticky=(tk.W, tk.E))
        
        # Add button dengan padding lebih kecil
        self.add_location_button = ttk.Button(
            button_row_frame, 
            text="Add", 
            command=self.add_location,
            style="Compact.TButton"  # Gunakan style dengan padding lebih kecil
        )
        self.add_location_button.grid(row=0, column=1, sticky=(tk.W, tk.E))
        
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
        self.start_button.config(text=f"Start ({hotkey_display})" if hotkey_display else "Start")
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
        
        self.log("Click left anywhere to capture mouse position...")
        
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
            self.capture_button.config(text="Click on screen...", state="disabled")
        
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
            self.capture_button.config(state="normal", text="Capture Position")
    
    def reset_capture_button(self):
        """Reset capture button jika timeout"""
        if self.capture_button and self.capture_button.cget("state") == "disabled":
            self.capture_button.config(state="normal", text="Capture Position")
            self.log("Capture timeout - please try again")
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
                                     text="Click field above then press desired key combination",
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
            instruction_label.config(text="Press key combination...", foreground="blue")
            hotkey_entry.config(state="normal")
            hotkey_entry.delete(0, tk.END)
            hotkey_entry.insert(0, "Press key...")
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
                text="Hotkey captured successfully. Click OK to save or Cancel to cancel.",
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
                messagebox.showwarning("Warning", "Hotkey is not valid! Please set a hotkey first.")
                return
            
            # Update hotkey - normalisasi ke lowercase untuk konsistensi
            hotkey_to_save = new_hotkey[0].strip().lower()
            self.toggle_hotkey.set(hotkey_to_save)
            
            # Verifikasi hotkey ter-update
            current_hotkey = self.toggle_hotkey.get()
            if current_hotkey != hotkey_to_save:
                self.log(f"Warning: Hotkey not updated! Expected: '{hotkey_to_save}', Got: '{current_hotkey}'")
            
            # Simpan pengaturan ke file
            self.save_settings()
            
            # Pastikan hotkey ter-set ulang setelah save untuk konsistensi
            self.toggle_hotkey.set(hotkey_to_save)
            
            # Verifikasi hotkey tersimpan
            saved_hotkey = self.toggle_hotkey.get()
            self.log(f"Hotkey saved: '{saved_hotkey}'")
            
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
                        self.log(f"Hotkey set from closure: '{current_hotkey}'")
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
                                    self.log(f"Hotkey loaded from file: '{current_hotkey}'")
                        except Exception as e:
                            self.log(f"Error loading hotkey from file: {e}")
                
                # Final check - jika masih kosong, gunakan default
                if not current_hotkey or not current_hotkey.strip():
                    current_hotkey = "ctrl+x"
                    self.toggle_hotkey.set(current_hotkey)
                    self.log(f"Hotkey using default: '{current_hotkey}'")
                
                self.log(f"Restarting listener with hotkey: '{current_hotkey}'")
                self.setup_keyboard_listener()
                self.log("Hotkey Start/Stop set to: " + self.format_key_display(current_hotkey))
            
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
            self.log("Error: Hotkey is not valid (empty)")
            if hasattr(self, 'hotkey_capture_button'):
                self.hotkey_capture_button.config(state="normal", text="Press Key")
            return
        
        # Set hotkey
        self.toggle_hotkey.set(key_str.strip())
        if hasattr(self, 'hotkey_capture_button'):
            self.hotkey_capture_button.config(state="normal", text="Press Key")
        
        hotkey_display = self.format_key_display(key_str)
        self.log(f"Hotkey Start/Stop set to: {hotkey_display}")
        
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
            self.log(f"Debug: Entry field updated with '{hotkey_display or combo}'")
        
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
            self.log("Keyboard listener restarted with new hotkey")
        
        self.root.after(200, restart_listener)  # Delay 200ms untuk memastikan listener lama stop
    
    def reset_hotkey_capture_button(self):
        """Reset capture button jika timeout"""
        if hasattr(self, 'hotkey_capture_button') and self.hotkey_capture_button.cget("state") == "disabled":
            self.hotkey_capture_button.config(state="normal", text="Press Key")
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
                name = f"Location {len(self.locations) + 1}"  # Default name jika kosong
            
            x = int(self.x_entry.get())
            y = int(self.y_entry.get())
            delay = float(self.delay_entry.get())
            
            if delay < 0.1:
                messagebox.showerror("Error", "Delay must be at least 0.1 seconds!")
                return
            
            location = {"name": name, "x": x, "y": y, "delay": delay}
            
            # Tidak ada pengecekan duplikat - user bisa menambahkan lokasi sebanyak yang diinginkan
            # bahkan dengan koordinat atau nama yang sama
            self.locations.append(location)
            self.locations_listbox.insert(tk.END, f"{name}: ({x}, {y}) - Delay: {delay}s")
            self.log(f"Location added: {name} ({x}, {y}) with delay {delay}s")
            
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
            messagebox.showerror("Error", "Coordinates and delay must be numbers!")
    
    def remove_location(self):
        """Menghapus lokasi terpilih"""
        selection = self.locations_listbox.curselection()
        if selection:
            index = selection[0]
            location = self.locations[index]
            name = location.get('name', f"Location {index + 1}")
            self.locations.pop(index)
            self.locations_listbox.delete(index)
            self.log(f"Location deleted: {name}")
        else:
            messagebox.showwarning("Warning", "Please select a location to delete!")
    
    def clear_locations(self):
        """Menghapus semua lokasi"""
        if messagebox.askyesno("Confirm", "Delete all locations?"):
            self.locations.clear()
            self.locations_listbox.delete(0, tk.END)
            self.log("All locations deleted")
            # Reset update button state
            if hasattr(self, 'update_location_button'):
                self.update_location_button.config(state="disabled")
    
    def on_listbox_press(self, event):
        """Handler saat mouse ditekan di listbox (start drag atau klik)"""
        if not self.locations_listbox:
            return
        
        # Dapatkan index item yang diklik
        index = self.locations_listbox.nearest(event.y)
        if 0 <= index < len(self.locations):
            self.drag_start_index = index
            self.drag_original_index = index  # Simpan index awal
            self.drag_start_y = event.y
            self.is_dragging = False
            
            # Select item untuk visual feedback
            self.locations_listbox.selection_clear(0, tk.END)
            self.locations_listbox.selection_set(index)
    
    def on_listbox_drag(self, event):
        """Handler saat mouse bergerak saat drag"""
        if self.drag_start_index is None or self.drag_start_y is None:
            return
        
        # Hitung perbedaan Y
        delta_y = abs(event.y - self.drag_start_y)
        
        # Jika movement melebihi threshold, mulai drag
        if delta_y > self.drag_threshold:
            if not self.is_dragging:
                self.is_dragging = True
            
            # Dapatkan index target
            target_index = self.locations_listbox.nearest(event.y)
            
            # Validasi index
            if 0 <= target_index < len(self.locations) and target_index != self.drag_start_index:
                # Pindahkan item di listbox display
                # Ambil text dari item yang di-drag
                item_text = self.locations_listbox.get(self.drag_start_index)
                
                # Delete dari posisi lama
                self.locations_listbox.delete(self.drag_start_index)
                
                # Insert di posisi baru
                if target_index > self.drag_start_index:
                    # Drag ke bawah, insert setelah target
                    self.locations_listbox.insert(target_index, item_text)
                    # Update drag_start_index untuk tracking selanjutnya
                    self.drag_start_index = target_index
                else:
                    # Drag ke atas, insert di posisi target
                    self.locations_listbox.insert(target_index, item_text)
                    # Update drag_start_index
                    self.drag_start_index = target_index
                
                # Update selection visual
                self.locations_listbox.selection_clear(0, tk.END)
                self.locations_listbox.selection_set(self.drag_start_index)
    
    def on_listbox_release(self, event):
        """Handler saat mouse dilepas (complete drag atau klik normal)"""
        if self.drag_start_index is None or self.drag_original_index is None:
            return
        
        original_index = self.drag_original_index  # Index awal sebelum drag
        
        if self.is_dragging:
            # Commit perubahan urutan
            # Gunakan drag_start_index yang sudah ter-update sebagai final position
            final_index = self.drag_start_index
            
            # Validasi index dan pastikan ada perubahan
            if 0 <= final_index < len(self.locations) and final_index != original_index:
                # Pindahkan item di self.locations dari posisi awal ke posisi final
                if self.move_location_item(original_index, final_index):
                    self.log(f"Location moved to position {final_index + 1}")
            else:
                # Tidak ada perubahan, refresh listbox untuk sync dengan self.locations
                self.refresh_listbox_display()
            
            # Reset drag variables
            self.drag_start_index = None
            self.drag_original_index = None
            self.drag_start_y = None
            self.is_dragging = False
            
            # Select item di posisi baru (atau original jika tidak ada perubahan)
            select_index = final_index if 0 <= final_index < len(self.locations) else original_index
            if 0 <= select_index < len(self.locations):
                self.locations_listbox.selection_clear(0, tk.END)
                self.locations_listbox.selection_set(select_index)
        else:
            # Normal click behavior - load ke field input
            selection = self.locations_listbox.curselection()
            if selection:
                self.load_location_to_fields(selection[0])
        
        # Reset drag tracking
        self.drag_start_index = None
        self.drag_original_index = None
        self.drag_start_y = None
        self.is_dragging = False
    
    def move_location_item(self, from_index, to_index):
        """Memindahkan item dari index lama ke index baru"""
        # Validasi index
        if not (0 <= from_index < len(self.locations) and 0 <= to_index < len(self.locations)):
            return False
        
        if from_index == to_index:
            return False  # Tidak ada perubahan
        
        # Ambil item dari posisi lama
        item = self.locations[from_index]
        
        # Hapus dari posisi lama
        self.locations.pop(from_index)
        
        # Insert di posisi baru
        # Perlu adjust index jika from_index < to_index (karena sudah di-pop)
        if from_index < to_index:
            insert_index = to_index - 1
        else:
            insert_index = to_index
        
        self.locations.insert(insert_index, item)
        
        # Refresh listbox display
        self.refresh_listbox_display()
        
        return True
    
    def refresh_listbox_display(self):
        """Refresh tampilan listbox dengan urutan dari self.locations"""
        # Clear listbox
        self.locations_listbox.delete(0, tk.END)
        
        # Loop melalui locations dan insert ke listbox
        for i, loc in enumerate(self.locations):
            x, y = loc["x"], loc["y"]
            delay = loc["delay"]
            name = loc.get("name", f"Location {i+1}")
            formatted_text = f"{name}: ({x}, {y}) - Delay: {delay}s"
            self.locations_listbox.insert(tk.END, formatted_text)
    
    def on_location_select(self, event=None):
        """Handler saat lokasi dipilih di listbox (untuk backward compatibility)"""
        selection = self.locations_listbox.curselection()
        if selection:
            self.load_location_to_fields(selection[0])
    
    def load_location_to_fields(self, index):
        """Mengisi field input dengan data lokasi yang dipilih"""
        if 0 <= index < len(self.locations):
            location = self.locations[index]
            # Isi field Nama, X, Y, dan Delay
            self.name_entry.delete(0, tk.END)
            self.name_entry.insert(0, location.get('name', f"Location {index + 1}"))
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
            messagebox.showwarning("Warning", "Please select a location to update first!")
            return
        
        index = self.editing_index
        if index < 0 or index >= len(self.locations):
            messagebox.showwarning("Warning", "Location is not valid!")
            return
        
        try:
            name = self.name_entry.get().strip()
            if not name:
                name = f"Location {index + 1}"  # Default name jika kosong
            
            x = int(self.x_entry.get())
            y = int(self.y_entry.get())
            delay = float(self.delay_entry.get())
            
            if delay < 0.1:
                messagebox.showerror("Error", "Delay must be at least 0.1 seconds!")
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
            
            self.log(f"Location updated: {name} ({x}, {y}) with delay {delay}s")
            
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
            messagebox.showerror("Error", "Coordinates and delay must be numbers!")
    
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
            messagebox.showwarning("Warning", "Please add at least one location first!")
            return
        
        if self.clicking:
            return
        
        self.clicking = True
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")
        self.status_label.config(text="Status: Running", foreground="red")
        
        self.click_thread = threading.Thread(target=self.click_loop, daemon=True)
        self.click_thread.start()
        self.log("Auto-clicker started")
    
    def stop_clicking(self):
        """Menghentikan auto-clicking"""
        if not self.clicking:
            return
        
        self.clicking = False
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")
        self.status_label.config(text="Status: Stopped", foreground="orange")
        self.log("Auto-clicker stopped")
    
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
                name = loc.get("name", f"Location {i+1}")
                
                # Pindah ke posisi dan klik
                mouse_controller.position = (x, y)
                time.sleep(0.05)  # Small delay untuk memastikan mouse sudah di posisi
                mouse_controller.click(Button.left, 1)
                
                self.root.after(0, lambda idx=i+1, total=len(self.locations), 
                               cycle=cycle_count+1, x_coord=x, y_coord=y, loc_name=name: self.log(
                    f"Click {idx}/{total} on {loc_name} ({x_coord}, {y_coord}) - Cycle {cycle}"))
                
                # Delay sebelum klik berikutnya
                # Gunakan delay jika: bukan lokasi terakhir ATAU masih ada cycle berikutnya
                is_last_location = (i == len(self.locations) - 1)
                has_next_cycle = (cycle_count < cycles - 1)
                
                if not is_last_location or has_next_cycle:
                    time.sleep(delay)
            
            cycle_count += 1
        
        self.root.after(0, self.stop_clicking)
    
    def log(self, message):
        """Log function - tidak menampilkan UI (log frame sudah dihapus)"""
        # Fungsi kosong karena log frame sudah dihapus
        # Tetap ada untuk backward compatibility dengan kode yang memanggil self.log()
        pass
    
    def save_settings(self):
        """Menyimpan pengaturan ke file"""
        # Validasi hotkey sebelum menyimpan
        hotkey_value = self.toggle_hotkey.get()
        if not hotkey_value or not hotkey_value.strip():
            # Jika hotkey kosong, gunakan default
            hotkey_value = "ctrl+x"
            self.toggle_hotkey.set(hotkey_value)
            self.log("Hotkey is empty, using default: ctrl+x")
        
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
            self.log(f"Settings saved. Hotkey: '{hotkey_value}'")
        except Exception as e:
            self.log(f"Error saving settings: {e}")
    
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
                            loc['name'] = f"Location {i + 1}"
                        self.locations.append(loc)
                    elif isinstance(loc, (list, tuple)) and len(loc) >= 2:
                        # Format lama: tuple (x, y)
                        x, y = loc[0], loc[1]
                        delay = settings.get("delay", 1.0)  # Gunakan delay global sebagai default
                        self.locations.append({"name": f"Location {i + 1}", "x": x, "y": y, "delay": delay})
                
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
                    self.log("Hotkey is empty, using default: ctrl+x")
                
                # Update listbox dengan format baru (dengan nama)
                for i, loc in enumerate(self.locations):
                    x, y = loc["x"], loc["y"]
                    delay = loc["delay"]
                    name = loc.get("name", f"Location {i+1}")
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
                
                self.log("Settings loaded")
            except Exception as e:
                self.log(f"Error loading settings: {e}")
    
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

