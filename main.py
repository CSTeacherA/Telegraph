import tkinter as tk
from tkinter import ttk
from tkinter import scrolledtext
import queue
import time
import string
from telegram_client import TelegramClient

class TelegramGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Classroom Morse Code Telegram Client")
        self.root.geometry("900x600")
        self.root.minsize(800, 500)
        
        self.client = TelegramClient()
        self.client.on_message_received = self.network_callback
        self.queue = queue.Queue()
        
        self.space_pressed = False
        self.press_time = None
        self.release_timer_id = None
        
        self.current_buffer = ""
        self.character_timer_id = None
        self.word_timer_id = None
        
        self.morse_dict = {}
        self.decoder_dict = {}
        
        self.setup_styles()
        self.create_widgets()
        
        self.root.bind("<KeyPress-space>", self.on_space_press)
        self.root.bind("<KeyRelease-space>", self.on_space_release)
        
        self.root.after(100, self.process_queue)
        self.lock_states ={
            "dict_btn": "disabled",
            "standard_presets": "disabled"
        }

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TLabel", font=("Helvetica", 10))
        style.configure("TButton", font=("Helvetica", 10, "bold"), padding=6)
        style.configure("Key.TButton", font=("Helvetica", 12, "bold"), background="#d9d9d9")
        style.configure("KeyPressed.TButton", font=("Helvetica", 12, "bold"), background="#ffcc00")

    def create_widgets(self):
        # --- Top Pane: Connection Settings ---
        conn_frame = ttk.LabelFrame(self.root, text=" Server Connection Settings ")
        conn_frame.pack(fill="x", padx=15, pady=10)
        
        ttk.Label(conn_frame, text="Server IP:").pack(side="left", padx=5, pady=10)
        self.ip_entry = ttk.Entry(conn_frame, width=15)
        self.ip_entry.insert(0, "127.0.0.1")
        self.ip_entry.pack(side="left", padx=5, pady=10)
        
        ttk.Label(conn_frame, text="Port:").pack(side="left", padx=5, pady=10)
        self.port_entry = ttk.Entry(conn_frame, width=6)
        self.port_entry.insert(0, "5000")
        self.port_entry.pack(side="left", padx=5, pady=10)
        
        self.connect_btn = ttk.Button(conn_frame, text="Connect", command=self.toggle_connection)
        self.connect_btn.pack(side="left", padx=10, pady=10)
        
        self.status_var = tk.StringVar(value="Disconnected")
        self.status_label = tk.Label(conn_frame, textvariable=self.status_var, fg="red", font=("Helvetica", 10, "bold"))
        self.status_label.pack(side="left", padx=10, pady=10)
        
        # --- Bottom Split Pane Workspace ---
        workspace = ttk.Frame(self.root)
        workspace.pack(fill="both", expand=True, padx=15, pady=5)
        
        # Left Panel (Inputs and Raw Logs)
        left_panel = ttk.Frame(workspace)
        left_panel.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        self.key_button = ttk.Button(left_panel, text="📻 CLICK & HOLD TO TRANSMIT SIGNAL\n(Or use Keyboard Spacebar)", style="Key.TButton")
        self.key_button.pack(fill="x", ipady=20, pady=(0, 10))
        self.key_button.bind("<ButtonPress-1>", self.on_mouse_press)
        self.key_button.bind("<ButtonRelease-1>", self.on_mouse_release)
        
        ttk.Label(left_panel, text="Raw Network Activity Stream:", font=("Helvetica", 10, "bold")).pack(anchor="w")
        self.activity_log = scrolledtext.ScrolledText(left_panel, height=12, width=35, font=("Courier", 10), bg="#f4f4f4", foreground="#0055ff")
        self.activity_log.pack(fill="both", expand=True, pady=5)
        self.activity_log.config(state="disabled")
        
        # Right Panel (Translation and Decoded Outputs)
        right_panel = ttk.Frame(workspace)
        right_panel.pack(side="right", fill="both", expand=True, padx=(10, 0))
        
        # Store Reference to target button for network intervention lock state controls
        self.dict_btn = ttk.Button(right_panel, text="🔧 Configure Morse Translation Dictionary", command=self.open_dictionary_popup)
        self.dict_btn.pack(fill="x", pady=(0, 10))
        self.dict_btn.config(state="disabled")

        self.buffer_label_var = tk.StringVar(value="Current Buffer Tracking: (Empty)")
        buffer_lbl = ttk.Label(right_panel, textvariable=self.buffer_label_var, font=("Courier", 12, "bold"), foreground="#0055ff")
        buffer_lbl.pack(anchor="w", pady=5)
        
        ttk.Label(right_panel, text="Automated Live Translation Output:", font=("Helvetica", 10, "bold")).pack(anchor="w")
        self.translated_text_widget = scrolledtext.ScrolledText(right_panel, height=12, width=35, font=("Helvetica", 14, "bold"), bg="#eef9ff",foreground="#0055ff")
        self.translated_text_widget.pack(fill="both", expand=True, pady=5)
        self.translated_text_widget.config(state="disabled")
        
        clear_btn = ttk.Button(right_panel, text="Clear Output Window", command=self.clear_translated_text)
        clear_btn.pack(anchor="e", pady=5)

    def toggle_connection(self):
        if not self.client.is_connected:
            ip = self.ip_entry.get().strip()
            port_str = self.port_entry.get().strip()
            if not ip or not port_str:
                return
            try:
                port = int(port_str)
            except ValueError:
                self.log_activity("Local Error: Port must be numeric.")
                return
                
            self.log_activity(f"System: Dialing {ip}:{port}...")
            if self.client.connect(ip, port):
                self.status_var.set("Connected")
                self.status_label.config(fg="green")
                self.connect_btn.config(text="Disconnect")
                self.log_activity("System: Linked to communications node.")
            else:
                self.log_activity("System: Node connection aborted.")
        else:
            self.client.disconnect()
            self.status_var.set("Disconnected")
            self.status_label.config(fg="red")
            self.connect_btn.config(text="Connect")
            self.log_activity("System: Severed connection link.")

    # --- Telegraph Key Event Handling ---
    def on_space_press(self, event):
        if self.release_timer_id:
            self.root.after_cancel(self.release_timer_id)
            self.release_timer_id = None
            return
        if not self.space_pressed:
            self.start_signal()

    def on_space_release(self, event):
        if self.space_pressed:
            if self.release_timer_id:
                self.root.after_cancel(self.release_timer_id)
            self.release_timer_id = self.root.after(25, self.finalize_signal)

    def on_mouse_press(self, event):
        self.start_signal()

    def on_mouse_release(self, event):
        self.finalize_signal()

    def start_signal(self):
        self.space_pressed = True
        self.press_time = time.time()
        self.key_button.configure(style="KeyPressed.TButton")

    def finalize_signal(self):
        self.release_timer_id = None
        if self.space_pressed:
            self.space_pressed = False
            self.key_button.configure(style="Key.TButton")
            
            duration = time.time() - self.press_time
            symbol = "." if duration < 0.3 else "-"
            
            message = f"[KEY] {symbol} ({duration:.2f}s)\n"
            self.log_activity(f"Sent: {symbol} ({duration:.2f}s)")
            self.handle_incoming_symbol(symbol)
            
            if self.client.is_connected:
                self.client.send_message(message)

    # --- Live Decoding Engine ---
    def handle_incoming_symbol(self, symbol):
        if self.character_timer_id:
            self.root.after_cancel(self.character_timer_id)
            self.character_timer_id = None
        if self.word_timer_id:
            self.root.after_cancel(self.word_timer_id)
            self.word_timer_id = None
            
        self.current_buffer += symbol
        self.buffer_label_var.set(f"Current Buffer Tracking: {self.current_buffer}")
        self.character_timer_id = self.root.after(1500, self.decode_character_buffer)

    def decode_character_buffer(self):
        self.character_timer_id = None
        if self.current_buffer:
            letter = self.decoder_dict.get(self.current_buffer, "?")
            
            self.translated_text_widget.config(state="normal")
            self.translated_text_widget.insert(tk.END, letter)
            self.translated_text_widget.config(state="disabled")
            self.translated_text_widget.see(tk.END)
            
            self.current_buffer = ""
            self.buffer_label_var.set("Current Buffer Tracking: (Empty)")
            
        self.word_timer_id = self.root.after(1500, self.decode_word_space)

    def decode_word_space(self):
        self.word_timer_id = None
        self.translated_text_widget.config(state="normal")
        existing_text = self.translated_text_widget.get("1.0", tk.END)
        if existing_text.strip() and not existing_text.endswith("  "):
            self.translated_text_widget.insert(tk.END, " ")
        self.translated_text_widget.config(state="disabled")
        self.translated_text_widget.see(tk.END)

    # --- Dictionary Configuration Popup Frame ---
    def open_dictionary_popup(self):
        popup = tk.Toplevel(self.root)
        popup.title("Custom Translation Key Configuration")
        popup.geometry("420x520")
        popup.grab_set()
        
        tray = ttk.Frame(popup)
        tray.pack(fill="x", padx=10, pady=5)
        
        entries = {}
        
        def load_preset():
            international_standard = {
                'A': '.-', 'B': '-...', 'C': '-.-.', 'D': '-..', 'E': '.', 
                'F': '..-.', 'G': '--.', 'H': '....', 'I': '..', 'J': '.---', 
                'K': '-.-', 'L': '.-..', 'M': '--', 'N': '-.', 'O': '---', 
                'P': '.--.', 'Q': '--.-', 'R': '.-.', 'S': '...', 'T': '-', 
                'U': '..-', 'V': '...-', 'W': '.--', 'X': '-..-', 'Y': '-.--', 
                'Z': '--..'
            }
            for char, code in international_standard.items():
                if char in entries:
                    entries[char].delete(0, tk.END)
                    entries[char].insert(0, code)
                    
        load_standard_presets_btn = ttk.Button(tray, text="Load Standard Presets", command=load_preset)
        load_standard_presets_btn.pack(side="left", padx=5)
        load_standard_presets_btn.config(state=self.lock_states["standard_presets"]) # start as locked by default

        ttk.Button(tray, text="Clear Grid", command=lambda: [e.delete(0, tk.END) for e in entries.values()]).pack(side="left", padx=5)
        canvas = tk.Canvas(popup)
        scrollbar = ttk.Scrollbar(popup, orient="vertical", command=canvas.yview)
        scroll_frame = ttk.Frame(canvas)
        
        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        for idx, char in enumerate(string.ascii_uppercase):
            r = idx // 2
            c = (idx % 2) * 2
            
            lbl = ttk.Label(scroll_frame, text=f" {char} : ", font=("Helvetica", 11, "bold"))
            lbl.grid(row=r, column=c, padx=5, pady=6, sticky="e")
            
            ent = ttk.Entry(scroll_frame, width=8, font=("Courier", 11))
            ent.grid(row=r, column=c+1, padx=5, pady=6, sticky="w")
            
            if char in self.morse_dict:
                ent.insert(0, self.morse_dict[char])
            entries[char] = ent
            
        canvas.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        scrollbar.pack(side="right", fill="y", pady=10)
        
        def save_configuration():
            new_map = {}
            for char, entry in entries.items():
                val = entry.get().strip()
                if val:
                    new_map[char] = val
            self.morse_dict = new_map
            self.decoder_dict = {code: char for char, code in new_map.items()}
            self.log_activity("System: Reconfigured custom dictionary matrix.")
            popup.destroy()
            
        ttk.Button(popup, text="Save & Update Live Receiver Engine", command=save_configuration).pack(fill="x", padx=15, pady=10)

    # --- Helper Thread Utilities ---
    def network_callback(self, data):
        self.queue.put(data)

    def process_queue(self):
        if not self.client.is_connected and self.status_var.get() == "Connected":
            self.status_var.set("Disconnected")
            self.status_label.config(fg="red")
            self.connect_btn.config(text="Connect")
            self.log_activity("System: Lost connection to remote hub.")

        while not self.queue.empty():
            try:
                data = self.queue.get_nowait()
                self.parse_network_data(data)
            except queue.Empty:
                break
        self.root.after(100, self.process_queue)

    def parse_network_data(self, data):
        # Handle multiple commands or messages split by newlines
        lines = data.strip().split('\n')
        for line in lines:
            if not line:
                continue
            
            # Intercept Teacher Admin Command Strings
            if "[CMD]" in line:
                

                if "UNLOCK_PRESETS" in line:
                    self.lock_states["standard_presets"] = "normal"
                    self.log_activity("🔒 SERVER COMMAND: Presets UNLOCKED by instructor.")
                elif "LOCK_PRESETS" in line:
                    self.lock_states["standard_presets"] = "disabled"
                    self.log_activity("🔒 SERVER COMMAND: Presets LOCKED by instructor.")
                
                if "UNLOCK_DICTS" in line:
                    self.lock_states["dict_btn"] = "normal"
                    self.dict_btn.config(state= self.lock_states["dict_btn"])
                    self.log_activity("🔓 SERVER COMMAND: Translation Engine Settings UNLOCKED by instructor.")
                elif "LOCK_DICTS" in line:
                    self.lock_states["dict_btn"] = "disabled"
                    self.dict_btn.config(state= self.lock_states["dict_btn"])
                    self.log_activity("🔒 SERVER COMMAND: Translation Engine Settings LOCKED by instructor.")
                continue

            # Standard Peer Transmission Log
            self.log_activity(f"Recv: {line}")
            if "[KEY]" in line:
                tokens = line.split()
                if len(tokens) >= 2:
                    symbol = tokens[1]
                    if symbol in ['.', '-']:
                        self.handle_incoming_symbol(symbol)

    def log_activity(self, message):
        self.activity_log.config(state="normal")
        self.activity_log.insert(tk.END, message + "\n")
        self.activity_log.see(tk.END)
        self.activity_log.config(state="disabled")

    def clear_translated_text(self):
        self.translated_text_widget.config(state="normal")
        self.translated_text_widget.delete("1.0", tk.END)
        self.translated_text_widget.config(state="disabled")

if __name__ == "__main__":
    root = tk.Tk()
    app = TelegramGUI(root)
    root.mainloop()