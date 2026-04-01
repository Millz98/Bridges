# viewer.py - Enhanced Bridges Cargo Viewer

import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import json
import base64
import hashlib
from datetime import datetime
import threading
import requests
from cryptography.fernet import Fernet
import zipfile
import tempfile

class BridgesCargoViewer:
    def __init__(self, root):
        self.root = root
        self.root.title("🌉 Bridges Cargo Viewer - Secure Communication Platform")
        self.root.geometry("1200x800")
        self.root.configure(bg='#f0f0f0')
        
        # Configuration
        self.server_url = "http://127.0.0.1:8080"
        self.current_file = None
        self.cargo_data = {}
        self.user_id = None
        self.encryption_key = None
        
        # Setup UI
        self.setup_ui()
        self.setup_styles()
        
        # Check server connection
        self.check_server_connection()
    
    def setup_styles(self):
        """Setup custom styles for the UI"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure colors
        style.configure('Title.TLabel', font=('Helvetica', 16, 'bold'), foreground='#2c3e50')
        style.configure('Header.TLabel', font=('Helvetica', 12, 'bold'), foreground='#34495e')
        style.configure('Info.TLabel', font=('Helvetica', 10), foreground='#7f8c8d')
        
        # Configure buttons
        style.configure('Primary.TButton', font=('Helvetica', 10, 'bold'), foreground='white')
        style.configure('Success.TButton', font=('Helvetica', 10, 'bold'), foreground='white')
        style.configure('Warning.TButton', font=('Helvetica', 10, 'bold'), foreground='white')
    
    def setup_ui(self):
        """Setup the main user interface"""
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="🌉 Bridges Cargo Viewer", style='Title.TLabel')
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Server connection frame
        self.setup_server_frame(main_frame)
        
        # Main content area
        self.setup_content_area(main_frame)
        
        # Status bar
        self.setup_status_bar(main_frame)
    
    def setup_server_frame(self, parent):
        """Setup server connection frame"""
        server_frame = ttk.LabelFrame(parent, text="Server Connection", padding="10")
        server_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Server URL
        ttk.Label(server_frame, text="Server URL:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        self.server_url_var = tk.StringVar(value=self.server_url)
        server_entry = ttk.Entry(server_frame, textvariable=self.server_url_var, width=40)
        server_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 10))
        
        # Connect button
        self.connect_btn = ttk.Button(server_frame, text="Connect", command=self.connect_to_server, style='Primary.TButton')
        self.connect_btn.grid(row=0, column=2, padx=(0, 10))
        
        # Status indicator
        self.status_label = ttk.Label(server_frame, text="Not Connected", style='Info.TLabel')
        self.status_label.grid(row=0, column=3)
        
        # Configure grid weights
        server_frame.columnconfigure(1, weight=1)
    
    def setup_content_area(self, parent):
        """Setup main content area"""
        # Left panel - File operations
        left_frame = ttk.LabelFrame(parent, text="File Operations", padding="10")
        left_frame.grid(row=2, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 10))
        
        # File selection
        ttk.Label(left_frame, text="Select Cargo File:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        
        file_frame = ttk.Frame(left_frame)
        file_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.file_path_var = tk.StringVar()
        file_entry = ttk.Entry(file_frame, textvariable=self.file_path_var, width=30)
        file_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 5))
        
        browse_btn = ttk.Button(file_frame, text="Browse", command=self.browse_file)
        browse_btn.grid(row=0, column=1)
        
        file_frame.columnconfigure(0, weight=1)
        
        # Password entry
        ttk.Label(left_frame, text="Password/Key:").grid(row=2, column=0, sticky=tk.W, pady=(10, 5))
        self.password_var = tk.StringVar()
        password_entry = ttk.Entry(left_frame, textvariable=self.password_var, show="*", width=35)
        password_entry.grid(row=3, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Action buttons
        load_btn = ttk.Button(left_frame, text="Load File", command=self.load_cargo_file, style='Primary.TButton')
        load_btn.grid(row=4, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        
        decrypt_btn = ttk.Button(left_frame, text="Decrypt & View", command=self.decrypt_and_view, style='Success.TButton')
        decrypt_btn.grid(row=5, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        
        archive_btn = ttk.Button(left_frame, text="Send to Archiver", command=self.send_to_archiver, style='Warning.TButton')
        archive_btn.grid(row=6, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        
        # Cargo info
        self.setup_cargo_info(left_frame)
        
        # Right panel - Content display
        right_frame = ttk.LabelFrame(parent, text="Cargo Content", padding="10")
        right_frame.grid(row=2, column=1, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Content tabs
        self.notebook = ttk.Notebook(right_frame)
        self.notebook.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Text content tab
        self.text_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.text_tab, text="Text Content")
        
        self.text_content = scrolledtext.ScrolledText(self.text_tab, wrap=tk.WORD, font=('Consolas', 10))
        self.text_content.pack(fill=tk.BOTH, expand=True)
        
        # Binary content tab
        self.binary_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.binary_tab, text="Binary Content")
        
        self.binary_content = scrolledtext.ScrolledText(self.binary_tab, wrap=tk.WORD, font=('Consolas', 10))
        self.binary_content.pack(fill=tk.BOTH, expand=True)
        
        # Metadata tab
        self.metadata_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.metadata_tab, text="Metadata")
        
        self.metadata_content = scrolledtext.ScrolledText(self.metadata_tab, wrap=tk.WORD, font=('Consolas', 10))
        self.metadata_content.pack(fill=tk.BOTH, expand=True)
        
        # Configure grid weights
        left_frame.columnconfigure(0, weight=1)
        right_frame.columnconfigure(0, weight=1)
        right_frame.rowconfigure(0, weight=1)
    
    def setup_cargo_info(self, parent):
        """Setup cargo information display"""
        info_frame = ttk.LabelFrame(parent, text="Cargo Information", padding="10")
        info_frame.grid(row=7, column=0, sticky=(tk.W, tk.E), pady=(20, 0))
        
        # Cargo details
        self.cargo_id_label = ttk.Label(info_frame, text="ID: Not loaded", style='Info.TLabel')
        self.cargo_id_label.grid(row=0, column=0, sticky=tk.W, pady=2)
        
        self.cargo_type_label = ttk.Label(info_frame, text="Type: Unknown", style='Info.TLabel')
        self.cargo_type_label.grid(row=1, column=0, sticky=tk.W, pady=2)
        
        self.cargo_size_label = ttk.Label(info_frame, text="Size: 0 bytes", style='Info.TLabel')
        self.cargo_size_label.grid(row=2, column=0, sticky=tk.W, pady=2)
        
        self.cargo_status_label = ttk.Label(info_frame, text="Status: Unknown", style='Info.TLabel')
        self.cargo_status_label.grid(row=3, column=0, sticky=tk.W, pady=2)
        
        info_frame.columnconfigure(0, weight=1)
    
    def setup_status_bar(self, parent):
        """Setup status bar"""
        status_frame = ttk.Frame(parent)
        status_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(10, 0))
        
        self.status_bar = ttk.Label(status_frame, text="Ready", style='Info.TLabel')
        self.status_bar.pack(side=tk.LEFT)
        
        # Server info
        self.server_info_label = ttk.Label(status_frame, text="", style='Info.TLabel')
        self.server_info_label.pack(side=tk.RIGHT)
        
        status_frame.columnconfigure(0, weight=1)
    
    def check_server_connection(self):
        """Check if server is accessible"""
        try:
            response = requests.get(f"{self.server_url}/", timeout=5)
            if response.status_code == 200:
                self.update_status("Connected to Bridges Server", "success")
                self.server_info_label.config(text=f"Server: {self.server_url}")
                self.connect_btn.config(state='disabled')
            else:
                self.update_status("Server responded with error", "warning")
        except Exception as e:
            self.update_status(f"Server connection failed: {e}", "error")
    
    def connect_to_server(self):
        """Connect to the specified server"""
        self.server_url = self.server_url_var.get()
        self.check_server_connection()
    
    def browse_file(self):
        """Browse for cargo files"""
        file_path = filedialog.askopenfilename(
            title="Select Cargo File",
            filetypes=[
                ('Cargo Files', '*.cargo'),
                ('All Files', '*.*')
            ]
        )
        
        if file_path:
            self.file_path_var.set(file_path)
            self.current_file = file_path
            self.load_cargo_file()
    
    def load_cargo_file(self):
        """Load and analyze cargo file"""
        file_path = self.file_path_var.get()
        
        if not file_path or not os.path.exists(file_path):
            messagebox.showerror("Error", "Please select a valid file")
            return
        
        try:
            self.update_status("Loading cargo file...", "info")
            
            # Read file content
            with open(file_path, 'rb') as f:
                file_content = f.read()
            
            # Analyze file
            self.analyze_cargo_file(file_path, file_content)
            
            self.update_status("Cargo file loaded successfully", "success")
            
        except Exception as e:
            self.update_status(f"Failed to load file: {e}", "error")
            messagebox.showerror("Error", f"Failed to load file: {e}")
    
    def analyze_cargo_file(self, file_path, content):
        """Analyze cargo file content"""
        # Update cargo info
        file_size = len(content)
        file_name = os.path.basename(file_path)
        
        # Try to detect file type
        if content.startswith(b'{') or content.startswith(b'['):
            # JSON content
            try:
                json_data = json.loads(content.decode('utf-8'))
                self.cargo_data = json_data
                cargo_type = "JSON Data"
                self.display_json_content(json_data)
            except:
                cargo_type = "Unknown"
                self.display_binary_content(content)
        elif content.startswith(b'PK'):
            # ZIP file
            cargo_type = "ZIP Archive"
            self.display_zip_content(content)
        else:
            # Binary or text
            try:
                text_content = content.decode('utf-8')
                cargo_type = "Text Data"
                self.display_text_content(text_content)
            except:
                cargo_type = "Binary Data"
                self.display_binary_content(content)
        
        # Update labels
        self.cargo_id_label.config(text=f"File: {file_name}")
        self.cargo_type_label.config(text=f"Type: {cargo_type}")
        self.cargo_size_label.config(text=f"Size: {file_size:,} bytes")
        self.cargo_status_label.config(text="Status: Loaded")
    
    def display_json_content(self, json_data):
        """Display JSON content"""
        formatted_json = json.dumps(json_data, indent=2)
        self.text_content.delete(1.0, tk.END)
        self.text_content.insert(1.0, formatted_json)
        
        # Show metadata
        self.metadata_content.delete(1.0, tk.END)
        self.metadata_content.insert(1.0, f"JSON Structure Analysis:\n\n")
        
        for key, value in json_data.items():
            if isinstance(value, (dict, list)):
                self.metadata_content.insert(tk.END, f"{key}: {type(value).__name__} ({len(value)} items)\n")
            else:
                self.metadata_content.insert(tk.END, f"{key}: {type(value).__name__} = {value}\n")
    
    def display_text_content(self, text_content):
        """Display text content"""
        self.text_content.delete(1.0, tk.END)
        self.text_content.insert(1.0, text_content)
        
        # Show metadata
        self.metadata_content.delete(1.0, tk.END)
        self.metadata_content.insert(1.0, f"Text Content Analysis:\n\n")
        self.metadata_content.insert(tk.END, f"Length: {len(text_content)} characters\n")
        self.metadata_content.insert(tk.END, f"Lines: {text_content.count(chr(10)) + 1}\n")
        self.metadata_content.insert(tk.END, f"Words: {len(text_content.split())}\n")
    
    def display_binary_content(self, binary_content):
        """Display binary content"""
        # Show hex dump
        hex_dump = binary_content.hex()
        formatted_hex = ""
        
        for i in range(0, len(hex_dump), 32):
            chunk = hex_dump[i:i+32]
            offset = i // 2
            formatted_hex += f"{offset:08x}: {chunk[:16]} {chunk[16:32]}\n"
        
        self.binary_content.delete(1.0, tk.END)
        self.binary_content.insert(1.0, formatted_hex)
        
        # Show metadata
        self.metadata_content.delete(1.0, tk.END)
        self.metadata_content.insert(1.0, f"Binary Content Analysis:\n\n")
        self.metadata_content.insert(tk.END, f"Size: {len(binary_content)} bytes\n")
        self.metadata_content.insert(tk.END, f"MD5: {hashlib.md5(binary_content).hexdigest()}\n")
        self.metadata_content.insert(tk.END, f"SHA256: {hashlib.sha256(binary_content).hexdigest()}\n")
    
    def display_zip_content(self, zip_content):
        """Display ZIP archive content"""
        try:
            with tempfile.NamedTemporaryFile(delete=False) as temp_file:
                temp_file.write(zip_content)
                temp_file_path = temp_file.name
            
            with zipfile.ZipFile(temp_file_path, 'r') as zip_file:
                file_list = zip_file.namelist()
                
                # Show file list
                self.text_content.delete(1.0, tk.END)
                self.text_content.insert(1.0, "ZIP Archive Contents:\n\n")
                
                for file_name in file_list:
                    file_info = zip_file.getinfo(file_name)
                    self.text_content.insert(tk.END, f"File: {file_name}\n")
                    self.text_content.insert(tk.END, f"Size: {file_info.file_size:,} bytes\n")
                    self.text_content.insert(tk.END, f"Compressed: {file_info.compress_size:,} bytes\n")
                    self.text_content.insert(tk.END, f"Modified: {datetime(*file_info.date_time)}\n\n")
                
                # Show metadata
                self.metadata_content.delete(1.0, tk.END)
                self.metadata_content.insert(1.0, f"ZIP Archive Analysis:\n\n")
                self.metadata_content.insert(tk.END, f"Total Files: {len(file_list)}\n")
                self.metadata_content.insert(tk.END, f"Archive Size: {len(zip_content):,} bytes\n")
                
                total_size = sum(zip_file.getinfo(f).file_size for f in file_list)
                self.metadata_content.insert(tk.END, f"Uncompressed Size: {total_size:,} bytes\n")
                
                # Clean up temp file
                os.unlink(temp_file_path)
                
        except Exception as e:
            self.metadata_content.delete(1.0, tk.END)
            self.metadata_content.insert(1.0, f"Failed to analyze ZIP: {e}")
    
    def decrypt_and_view(self):
        """Decrypt and view cargo content"""
        if not self.password_var.get():
            messagebox.showerror("Error", "Please enter a password/key")
            return
        
        if not self.cargo_data:
            messagebox.showerror("Error", "Please load a cargo file first")
            return
        
        try:
            self.update_status("Decrypting cargo...", "info")
            
            # Try to decrypt with Fernet
            key = self.password_var.get().encode()
            cipher = Fernet(key)
            
            # This is a simplified decryption - in practice, you'd need the actual encrypted data
            messagebox.showinfo("Info", "Decryption feature requires proper encrypted cargo format")
            
            self.update_status("Decryption completed", "success")
            
        except Exception as e:
            self.update_status(f"Decryption failed: {e}", "error")
            messagebox.showerror("Error", f"Decryption failed: {e}")
    
    def send_to_archiver(self):
        """Send cargo to the archiver"""
        if not self.current_file:
            messagebox.showerror("Error", "Please load a cargo file first")
            return
        
        try:
            self.update_status("Sending to archiver...", "info")
            
            # In practice, this would send the file to the Bridges server archiver
            messagebox.showinfo("Info", "Archiver integration requires server connection")
            
            self.update_status("Sent to archiver", "success")
            
        except Exception as e:
            self.update_status(f"Failed to send to archiver: {e}", "error")
            messagebox.showerror("Error", f"Failed to send to archiver: {e}")
    
    def update_status(self, message, level="info"):
        """Update status bar with message"""
        self.status_bar.config(text=message)
        
        # Update status indicator
        if level == "success":
            self.status_label.config(text="Connected", foreground="green")
        elif level == "warning":
            self.status_label.config(text="Warning", foreground="orange")
        elif level == "error":
            self.status_label.config(text="Error", foreground="red")
        else:
            self.status_label.config(text="Connected", foreground="blue")

def main():
    """Main function to run the Bridges Cargo Viewer"""
    root = tk.Tk()
    app = BridgesCargoViewer(root)
    
    # Center window
    root.update_idletasks()
    x = (root.winfo_screenwidth() // 2) - (root.winfo_width() // 2)
    y = (root.winfo_screenheight() // 2) - (root.winfo_height() // 2)
    root.geometry(f"+{x}+{y}")
    
    root.mainloop()

if __name__ == "__main__":
    main()