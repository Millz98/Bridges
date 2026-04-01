# client_gui.py - Bridges Client GUI (PySide6)

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import requests
import json
import base64
import threading
from datetime import datetime
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTableWidget, QTableWidgetItem, QLineEdit,
    QTextEdit, QTabWidget, QMessageBox, QFileDialog, QProgressBar,
    QStatusBar, QMenuBar, QMenu, QGroupBox, QFrame, QScrollArea,
    QDialog, QDialogButtonBox, QListWidget, QListWidgetItem, QComboBox,
    QCheckBox, QSlider, QSpinBox, QGraphicsView, QGraphicsScene
)
from PySide6.QtCore import Qt, QTimer, Signal, QPropertyAnimation, QSize, QMetaObject
from PySide6.QtGui import QAction, QIcon, QPalette, QColor, QFont, QPainter, QBrush


SERVER_URL = "http://127.0.0.1:8080"


class BridgesClientGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.user_id = None
        self.server_id = None
        self.encryption_key = None
        self.cargo_history = []
        self.peers = {}
        self.news_feed = []
        
        self.setup_ui()
        self.connect_to_server()
    
    def setup_ui(self):
        self.setWindowTitle("Bridges Client")
        self.setGeometry(100, 100, 1000, 700)
        
        self.setStyleSheet("""
            QMainWindow { background-color: #0d1117; }
            QLabel { color: #c9d1d9; }
            QPushButton {
                background-color: #238636;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #2ea043; }
            QPushButton#secondary {
                background-color: #30363d;
                color: #c9d1d9;
            }
            QPushButton#secondary:hover { background-color: #3d444d; }
            QPushButton#danger {
                background-color: #da3633;
            }
            QPushButton#danger:hover { background-color: #f85149; }
            QTabWidget::pane { border: none; background-color: #161b22; }
            QTabBar::tab { 
                background: #21262d; 
                color: #8b949e; 
                padding: 12px 24px;
                border: none;
            }
            QTabBar::tab:selected { 
                background: #0d1117; 
                color: #c9d1d9;
                border-bottom: 2px solid #238636;
            }
            QTableWidget { 
                background-color: #0d1117; 
                color: #c9d1d9; 
                border: none;
                gridline-color: #30363d;
            }
            QTableWidget::item { padding: 8px; }
            QTableWidget::item:selected { background-color: #1f6feb; }
            QHeaderView::section { 
                background-color: #21262d; 
                color: #8b949e; 
                padding: 8px;
                border: none;
            }
            QLineEdit { 
                background-color: #0d1117; 
                color: #c9d1d9; 
                border: 1px solid #30363d;
                padding: 8px;
                border-radius: 4px;
            }
            QLineEdit:focus { border: 1px solid #238636; }
            QTextEdit { 
                background-color: #0d1117; 
                color: #c9d1d9; 
                border: 1px solid #30363d;
                border-radius: 4px;
            }
            QGroupBox { 
                color: #c9d1d9; 
                border: 1px solid #30363d; 
                margin-top: 16px; 
                font-weight: bold;
                border-radius: 8px;
                padding-top: 8px;
            }
            QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 4px; }
            QStatusBar { background-color: #161b22; color: #8b949e; }
            QMenuBar { background-color: #161b22; color: #c9d1d9; }
            QMenu { background-color: #161b22; color: #c9d1d9; border: 1px solid #30363d; }
            QMenu::item:selected { background-color: #1f6feb; }
            QListWidget { 
                background-color: #0d1117; 
                color: #c9d1d9; 
                border: none;
            }
            QListWidget::item:selected { background-color: #1f6feb; }
            QCheckBox { color: #c9d1d9; }
            QComboBox {
                background-color: #0d1117;
                color: #c9d1d9;
                border: 1px solid #30363d;
                padding: 6px;
                border-radius: 4px;
            }
            QComboBox::drop-down { border: none; }
            QComboBox QAbstractItemView {
                background-color: #161b22;
                color: #c9d1d9;
                selection-background-color: #1f6feb;
            }
        """)
        
        self.create_menu_bar()
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.create_header()
        layout.addWidget(self.header)
        
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        layout.addWidget(self.tabs)
        
        self.create_dashboard_tab()
        self.create_cargo_tab()
        self.create_peers_tab()
        self.create_archiver_tab()
        self.create_news_tab()
        
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        self.news_thread = threading.Thread(target=self._poll_news, daemon=True)
        self.news_thread.start()
    
    def create_header(self):
        self.header = QFrame()
        self.header.setStyleSheet("background-color: #161b22; padding: 16px;")
        header_layout = QHBoxLayout(self.header)
        
        logo = QLabel("🌉  Bridges")
        logo.setStyleSheet("font-size: 24px; font-weight: bold; color: #58a6ff;")
        header_layout.addWidget(logo)
        
        header_layout.addStretch()
        
        self.user_label = QLabel("Not connected")
        self.user_label.setStyleSheet("color: #8b949e;")
        header_layout.addWidget(self.user_label)
        
        self.server_label = QLabel("")
        self.server_label.setStyleSheet("color: #8b949e;")
        header_layout.addWidget(self.server_label)
    
    def create_menu_bar(self):
        menubar = self.menuBar()
        
        file_menu = menubar.addMenu("File")
        connect_action = QAction("Connect to Server", self)
        connect_action.triggered.connect(self.connect_to_server)
        file_menu.addAction(connect_action)
        file_menu.addSeparator()
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        help_menu = menubar.addMenu("Help")
        about_action = QAction("About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def create_dashboard_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(24, 24, 24, 24)
        
        welcome = QLabel("Welcome to Bridges")
        welcome.setStyleSheet("font-size: 28px; font-weight: bold; color: #c9d1d9; margin-bottom: 8px;")
        layout.addWidget(welcome)
        
        subtitle = QLabel("Secure Communication Platform")
        subtitle.setStyleSheet("font-size: 14px; color: #8b949e; margin-bottom: 24px;")
        layout.addWidget(subtitle)
        
        login_group = QGroupBox("Connect")
        login_layout = QVBoxLayout()
        
        user_layout = QHBoxLayout()
        user_layout.addWidget(QLabel("User ID:"))
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("Enter your user ID")
        user_layout.addWidget(self.user_input)
        login_layout.addLayout(user_layout)
        
        server_layout = QHBoxLayout()
        server_layout.addWidget(QLabel("Server ID:"))
        self.server_id_input = QLineEdit()
        self.server_id_input.setPlaceholderText("BRIDGE-XXXXXXXXXXXX (from admin)")
        server_layout.addWidget(self.server_id_input)
        login_layout.addLayout(server_layout)
        
        org_layout = QHBoxLayout()
        org_layout.addWidget(QLabel("Organization:"))
        self.org_input = QLineEdit()
        self.org_input.setPlaceholderText("Enter organization name")
        org_layout.addWidget(self.org_input)
        login_layout.addLayout(org_layout)
        
        login_btn = QPushButton("🔑 Connect")
        login_btn.clicked.connect(self.do_register)
        login_layout.addWidget(login_btn)
        
        help_label = QLabel("💡 Tip: Use your email (e.g., john.smith@company.com) or employee ID as your User ID")
        help_label.setStyleSheet("color: #8b949e; font-size: 11px; margin-top: 8px;")
        login_layout.addWidget(help_label)
        
        info_label = QLabel("Your admin will receive your request and must approve your access.")
        info_label.setStyleSheet("color: #8b949e; font-size: 11px;")
        login_layout.addWidget(info_label)
        
        login_group.setLayout(login_layout)
        layout.addWidget(login_group)
        
        stats_group = QGroupBox("Quick Stats")
        stats_layout = QHBoxLayout()
        
        self.sent_label = QLabel("📤 Sent: 0")
        self.sent_label.setStyleSheet("font-size: 16px; padding: 8px;")
        self.received_label = QLabel("📥 Received: 0")
        self.received_label.setStyleSheet("font-size: 16px; padding: 8px;")
        self.peers_label = QLabel("👥 Peers: 0")
        self.peers_label.setStyleSheet("font-size: 16px; padding: 8px;")
        
        stats_layout.addWidget(self.sent_label)
        stats_layout.addWidget(self.received_label)
        stats_layout.addWidget(self.peers_label)
        stats_layout.addStretch()
        
        stats_group.setLayout(stats_layout)
        layout.addWidget(stats_group)
        
        news_group = QGroupBox("Recent News")
        news_layout = QVBoxLayout()
        
        self.news_list = QListWidget()
        self.news_list.setMaximumHeight(150)
        news_layout.addWidget(self.news_list)
        
        news_group.setLayout(news_layout)
        layout.addWidget(news_group)
        
        layout.addStretch()
        self.tabs.addTab(tab, "🏠 Dashboard")
    
    def create_cargo_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(24, 24, 24, 24)
        
        create_group = QGroupBox("Create .Cargo File")
        create_layout = QVBoxLayout()
        
        file_layout = QHBoxLayout()
        file_layout.addWidget(QLabel("File Name:"))
        self.cargo_file_input = QLineEdit()
        self.cargo_file_input.setPlaceholderText("my_document.cargo")
        file_layout.addWidget(self.cargo_file_input)
        create_layout.addLayout(file_layout)
        
        content_layout = QHBoxLayout()
        content_layout.addWidget(QLabel("Content:"))
        self.cargo_content_input = QLineEdit()
        self.cargo_content_input.setPlaceholderText("Enter message or data")
        content_layout.addWidget(self.cargo_content_input)
        create_layout.addLayout(content_layout)
        
        pass_layout = QHBoxLayout()
        pass_layout.addWidget(QLabel("Password:"))
        self.cargo_password_input = QLineEdit()
        self.cargo_password_input.setEchoMode(QLineEdit.Password)
        self.cargo_password_input.setPlaceholderText("Set encryption password")
        pass_layout.addWidget(self.cargo_password_input)
        create_layout.addLayout(pass_layout)
        
        create_btn = QPushButton("📦 Create Cargo")
        create_btn.clicked.connect(self.create_cargo_file)
        create_layout.addWidget(create_btn)
        
        create_group.setLayout(create_layout)
        layout.addWidget(create_group)
        
        transfer_group = QGroupBox("Transfer Cargo")
        transfer_layout = QVBoxLayout()
        
        transfer_btn = QPushButton("📤 Send to Peer")
        transfer_btn.clicked.connect(self.send_to_peer)
        transfer_layout.addWidget(transfer_btn)
        
        archive_btn = QPushButton("🏢 Send to Server Archive")
        archive_btn.clicked.connect(self.send_to_archive)
        transfer_layout.addWidget(archive_btn)
        
        transfer_group.setLayout(transfer_layout)
        layout.addWidget(transfer_group)
        
        history_group = QGroupBox("Cargo History")
        history_layout = QVBoxLayout()
        
        self.cargo_history_table = QTableWidget()
        self.cargo_history_table.setColumnCount(5)
        self.cargo_history_table.setHorizontalHeaderLabels(["ID", "File", "Recipient", "Status", "Time"])
        self.cargo_history_table.setSelectionBehavior(QTableWidget.SelectRows)
        history_layout.addWidget(self.cargo_history_table)
        
        history_group.setLayout(history_layout)
        layout.addWidget(history_group)
        
        self.tabs.addTab(tab, "📦 Cargo")
    
    def create_peers_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(24, 24, 24, 24)
        
        scan_group = QGroupBox("Peer Discovery")
        scan_layout = QHBoxLayout()
        
        scan_btn = QPushButton("🔍 Scan Network for Peers")
        scan_btn.clicked.connect(self.scan_for_peers)
        scan_layout.addWidget(scan_btn)
        
        scan_layout.addStretch()
        
        scan_group.setLayout(scan_layout)
        layout.addWidget(scan_group)
        
        peers_list_group = QGroupBox("Discovered Peers")
        peers_layout = QVBoxLayout()
        
        self.peers_list = QListWidget()
        self.peers_list.setSelectionMode(QListWidget.SingleSelection)
        peers_layout.addWidget(self.peers_list)
        
        peers_layout.addWidget(QLabel("Or enter peer manually:"))
        
        peer_layout = QHBoxLayout()
        peer_layout.addWidget(QLabel("IP:"))
        self.peer_ip_input = QLineEdit()
        self.peer_ip_input.setPlaceholderText("192.168.1.100")
        peer_layout.addWidget(self.peer_ip_input)
        peer_layout.addWidget(QLabel("Port:"))
        self.peer_port_input = QLineEdit("45679")
        self.peer_port_input.setFixedWidth(80)
        peer_layout.addWidget(self.peer_port_input)
        
        peers_layout.addLayout(peer_layout)
        
        peers_list_group.setLayout(peers_layout)
        layout.addWidget(peers_list_group)
        
        received_group = QGroupBox("Received Files")
        received_layout = QVBoxLayout()
        
        self.received_list = QListWidget()
        received_layout.addWidget(self.received_list)
        
        open_btn = QPushButton("🔓 Open Selected")
        open_btn.clicked.connect(self.open_received_file)
        received_layout.addWidget(open_btn)
        
        received_group.setLayout(received_layout)
        layout.addWidget(received_group)
        
        self.tabs.addTab(tab, "👥 Peers")
    
    def create_archiver_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(24, 24, 24, 24)
        
        info = QLabel("Archived cargo can only be retrieved by a server administrator with the correct password.")
        info.setStyleSheet("color: #8b949e; padding: 8px;")
        layout.addWidget(info)
        
        refresh_btn = QPushButton("🔄 Refresh Archive List")
        refresh_btn.clicked.connect(self.load_archived_cargo)
        layout.addWidget(refresh_btn)
        
        self.archived_table = QTableWidget()
        self.archived_table.setColumnCount(4)
        self.archived_table.setHorizontalHeaderLabels(["Archive ID", "File Name", "Archived By", "Time"])
        self.archived_table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.archived_table)
        
        self.tabs.addTab(tab, "🏢 Archiver")
    
    def create_news_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(24, 24, 24, 24)
        
        header_group = QGroupBox("📰 News Feed")
        header_layout = QHBoxLayout()
        
        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.clicked.connect(self.refresh_news_feed)
        header_layout.addWidget(refresh_btn)
        
        header_layout.addStretch()
        
        auto_refresh_check = QCheckBox("Auto-refresh (10s)")
        auto_refresh_check.setChecked(True)
        header_layout.addWidget(auto_refresh_check)
        
        header_group.setLayout(header_layout)
        layout.addWidget(header_group)
        
        self.news_table = QTableWidget()
        self.news_table.setColumnCount(4)
        self.news_table.setHorizontalHeaderLabels(["Time", "Title", "Type", "Priority"])
        self.news_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.news_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.news_table.itemSelectionChanged.connect(self.on_news_selected)
        layout.addWidget(self.news_table)
        
        details_group = QGroupBox("News Details")
        details_layout = QVBoxLayout()
        
        self.news_detail_text = QTextEdit()
        self.news_detail_text.setReadOnly(True)
        self.news_detail_text.setMaximumHeight(120)
        details_layout.addWidget(self.news_detail_text)
        
        details_group.setLayout(details_layout)
        layout.addWidget(details_group)
        
        info = QLabel("Note: News feed is read-only. Updates are pushed from the server.")
        info.setStyleSheet("color: #8b949e; font-size: 11px; padding: 8px;")
        layout.addWidget(info)
        
        self.tabs.addTab(tab, "📰 News")
    
    def refresh_news_feed(self):
        if not self.user_id:
            QMessageBox.warning(self, "Not Connected", "Please connect first")
            return
        
        try:
            response = requests.get(f"{SERVER_URL}/news", params={'user_id': self.user_id}, timeout=10)
            if response.status_code == 200:
                data = response.json()
                news_items = data.get('news_feed', [])
                
                self.news_data = news_items
                
                self.news_table.setRowCount(0)
                for news in news_items:
                    row = self.news_table.rowCount()
                    self.news_table.insertRow(row)
                    
                    timestamp = news.get('timestamp', '')
                    try:
                        time_formatted = datetime.fromisoformat(timestamp).strftime('%Y-%m-%d %H:%M')
                    except:
                        time_formatted = timestamp[:19]
                    
                    self.news_table.setItem(row, 0, QTableWidgetItem(time_formatted))
                    self.news_table.setItem(row, 1, QTableWidgetItem(news.get('title', '')))
                    self.news_table.setItem(row, 2, QTableWidgetItem(news.get('type', '')))
                    self.news_table.setItem(row, 3, QTableWidgetItem(news.get('priority', 'low')))
                
                self.status_bar.showMessage(f"Loaded {len(news_items)} news items")
            else:
                QMessageBox.warning(self, "Error", "Failed to load news")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to connect: {e}")
    
    def on_news_selected(self):
        selected = self.news_table.selectedIndexes()
        if not selected or not hasattr(self, 'news_data'):
            return
        
        row = selected[0].row()
        if row < len(self.news_data):
            news = self.news_data[row]
            content = f"""Title: {news.get('title', 'N/A')}
Type: {news.get('type', 'N/A')}
Priority: {news.get('priority', 'low')}
Timestamp: {news.get('timestamp', 'N/A')}

{news.get('content', 'No content')}"""
            self.news_detail_text.setPlainText(content)
    
    def connect_to_server(self):
        try:
            response = requests.get(f"{SERVER_URL}/", timeout=5)
            if response.status_code == 200:
                data = response.json()
                self.server_id = data.get('server_id')
                self.status_bar.showMessage(f"Connected to {self.server_id}")
                self.server_label.setText(f"Server: {self.server_id}")
                QMessageBox.information(self, "Connected", f"Connected to Bridges Server\n{self.server_id}")
            else:
                QMessageBox.warning(self, "Error", "Server responded with error")
        except Exception as e:
            QMessageBox.critical(self, "Connection Failed", f"Could not connect to server:\n{e}")
    
    def do_register(self):
        if not self.user_id:
            user_id = self.user_input.text().strip()
            server_id = self.server_id_input.text().strip()
            organization = self.org_input.text().strip() or "Default Org"
            
            if not user_id:
                QMessageBox.warning(self, "Error", "Please enter a user ID")
                return
            
            if not server_id:
                QMessageBox.warning(self, "Error", "Please enter the Server ID provided by your admin")
                return
            
            try:
                # Submit join request
                response = requests.post(
                    f"{SERVER_URL}/register",
                    json={
                        'user_id': user_id,
                        'server_id': server_id,
                        'organization': organization
                    },
                    timeout=10
                )
                
                if response.status_code == 200:
                    data = response.json()
                    self.user_id = data.get('user_id')
                    self.encryption_key = data.get('encryption_key')
                    self.server_id = data.get('server_id')
                    
                    self.user_label.setText(f"User: {self.user_id}")
                    self.status_bar.showMessage(f"Registered as {self.user_id}")
                    QMessageBox.information(self, "Success", f"Connected as {self.user_id}")
                    
                elif response.status_code == 202:
                    data = response.json()
                    status = data.get('status', 'pending')
                    
                    if status == 'pending':
                        QMessageBox.information(self, "Pending Approval",
                            f"Your join request is pending approval.\n\n"
                            f"Server ID: {data.get('server_id')}\n\n"
                            "Contact your administrator to approve your access.")
                        
                        # Start polling for approval
                        self.poll_for_approval(user_id, server_id)
                    else:
                        QMessageBox.warning(self, "Status", f"Status: {status}")
                elif response.status_code == 400:
                    error = response.json().get('error', 'Invalid input')
                    QMessageBox.warning(self, "Invalid Input", error)
                elif response.status_code == 403:
                    error = response.json().get('error', 'Access denied')
                    QMessageBox.warning(self, "Access Denied", error)
                else:
                    error = response.json().get('error', 'Registration failed')
                    QMessageBox.warning(self, "Error", error)
                    
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Connection failed: {e}")
    
    def poll_for_approval(self, user_id, server_id):
        """Poll server for join request approval"""
        def check_approval():
            while True:
                try:
                    response = requests.get(
                        f"{SERVER_URL}/join-request/{user_id}",
                        timeout=5
                    )
                    if response.status_code == 200:
                        data = response.json()
                        if data.get('status') == 'approved':
                            # Get encryption key
                            reg_response = requests.post(
                                f"{SERVER_URL}/register",
                                json={
                                    'user_id': user_id,
                                    'server_id': server_id,
                                    'organization': self.org_input.text().strip()
                                },
                                timeout=10
                            )
                            if reg_response.status_code == 200:
                                reg_data = reg_response.json()
                                self.encryption_key = reg_data.get('encryption_key')
                                self.server_id = reg_data.get('server_id')
                                
                                def update_ui():
                                    self.user_label.setText(f"User: {self.user_id}")
                                    self.status_bar.showMessage("Approved!")
                                    QMessageBox.information(self, "Approved!", 
                                        "Your join request has been approved!\nYou are now connected.")
                                
                                QMetaObject.invokeMethod(self, update_ui, Qt.QueuedConnection)
                            break
                except:
                    pass
                import time
                time.sleep(5)
        
        threading.Thread(target=check_approval, daemon=True).start()
    
    def create_cargo_file(self):
        from cargo import create_cargo_file as make_cargo
        
        file_name = self.cargo_file_input.text().strip()
        if not file_name:
            file_name = f"cargo_{datetime.now().strftime('%Y%m%d_%H%M%S')}.cargo"
        elif not file_name.endswith('.cargo'):
            file_name += '.cargo'
        
        content = self.cargo_content_input.text()
        password = self.cargo_password_input.text()
        
        if not content or not password:
            QMessageBox.warning(self, "Error", "Please enter content and password")
            return
        
        try:
            cargo_id = make_cargo(file_name, content.encode(), password, sender=self.user_id)
            QMessageBox.information(self, "Success", f"Cargo file created:\n{file_name}\nID: {cargo_id}")
            
            self.cargo_history.append({
                'cargo_id': cargo_id,
                'file': file_name,
                'recipient': 'local',
                'status': 'created',
                'time': datetime.now().isoformat()
            })
            self.update_cargo_history()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to create cargo: {e}")
    
    def update_cargo_history(self):
        self.cargo_history_table.setRowCount(0)
        for cargo in self.cargo_history:
            row = self.cargo_history_table.rowCount()
            self.cargo_history_table.insertRow(row)
            self.cargo_history_table.setItem(row, 0, QTableWidgetItem(cargo['cargo_id'][:8] if cargo['cargo_id'] else ''))
            self.cargo_history_table.setItem(row, 1, QTableWidgetItem(cargo.get('file', '')))
            self.cargo_history_table.setItem(row, 2, QTableWidgetItem(cargo.get('recipient', '')))
            self.cargo_history_table.setItem(row, 3, QTableWidgetItem(cargo.get('status', '')))
            self.cargo_history_table.setItem(row, 4, QTableWidgetItem(cargo.get('time', '')[:19]))
    
    def send_to_peer(self):
        if not self.user_id:
            QMessageBox.warning(self, "Not Connected", "Please connect first")
            return
        
        file_path, _ = QFileDialog.getOpenFileName(self, "Select .cargo file", "", "Cargo Files (*.cargo)")
        if not file_path:
            return
        
        peer_ip = self.peer_ip_input.text().strip()
        if not peer_ip:
            QMessageBox.warning(self, "Error", "Please enter peer IP address")
            return
        
        port = int(self.peer_port_input.text().strip() or 45679)
        
        from peer_transfer import send_cargo_to_peer
        result = send_cargo_to_peer(peer_ip, file_path, self.user_id, port)
        
        if result['success']:
            self.cargo_history.append({
                'cargo_id': os.path.basename(file_path),
                'file': file_path,
                'recipient': peer_ip,
                'status': 'sent_to_peer',
                'time': datetime.now().isoformat()
            })
            self.update_cargo_history()
            QMessageBox.information(self, "Success", f"Sent to {peer_ip}")
        else:
            QMessageBox.critical(self, "Error", f"Failed: {result['error']}")
    
    def send_to_archive(self):
        if not self.user_id:
            QMessageBox.warning(self, "Not Connected", "Please connect first")
            return
        
        file_path, _ = QFileDialog.getOpenFileName(self, "Select .cargo file to archive", "", "Cargo Files (*.cargo)")
        if not file_path:
            return
        
        try:
            with open(file_path, 'rb') as f:
                cargo_data = f.read()
            
            response = requests.post(
                f"{SERVER_URL}/archive",
                json={
                    'user_id': self.user_id,
                    'cargo_data': base64.b64encode(cargo_data).decode('utf-8'),
                    'file_name': os.path.basename(file_path)
                },
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                QMessageBox.information(self, "Success", f"Archived successfully\nArchive ID: {result.get('archive_id')}")
                
                self.cargo_history.append({
                    'cargo_id': result.get('archive_id'),
                    'file': file_path,
                    'recipient': 'server',
                    'status': 'archived',
                    'time': datetime.now().isoformat()
                })
                self.update_cargo_history()
            else:
                QMessageBox.warning(self, "Error", "Archive failed")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed: {e}")
    
    def scan_for_peers(self):
        if not self.user_id:
            QMessageBox.warning(self, "Not Connected", "Please connect first")
            return
        
        QMessageBox.information(self, "Scanning", "Scanning network for peers...\nThis may take a few seconds.")
        
        from peer_discovery import discover_peers
        self.peers = discover_peers(self.user_id, self.server_id)
        
        self.peers_list.clear()
        for peer_id, info in self.peers.items():
            self.peers_list.addItem(f"{peer_id} @ {info['ip']}")
        
        self.peers_label.setText(f"👥 Peers: {len(self.peers)}")
    
    def open_received_file(self):
        selected = self.received_list.selectedItems()
        if not selected:
            QMessageBox.warning(self, "No Selection", "Select a file to open")
            return
        
        file_name = selected[0].text()
        file_path = os.path.join("received_cargo", file_name)
        
        if not os.path.exists(file_path):
            QMessageBox.warning(self, "Not Found", "File not found")
            return
        
        password, ok = QInputDialog.getText(self, "Decrypt", "Enter password:", QLineEdit.Password)
        if not ok:
            return
        
        from cargo import read_cargo_file
        try:
            contents = read_cargo_file(file_path, password)
            QMessageBox.information(self, "Cargo Contents",
                f"Cargo ID: {contents['cargo_id']}\n"
                f"From: {contents.get('sender', 'Unknown')}\n"
                f"Type: {contents['cargo_type']}\n"
                f"Content: {contents['data']}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to decrypt: {e}")
    
    def load_archived_cargo(self):
        try:
            response = requests.get(f"{SERVER_URL}/archive", params={'user_id': self.user_id}, timeout=10)
            if response.status_code == 200:
                data = response.json()
                archives = data.get('archived_cargo', [])
                
                self.archived_table.setRowCount(0)
                for archive in archives:
                    row = self.archived_table.rowCount()
                    self.archived_table.insertRow(row)
                    self.archived_table.setItem(row, 0, QTableWidgetItem(archive.get('cargo_id', '')[:8]))
                    self.archived_table.setItem(row, 1, QTableWidgetItem(archive.get('file_name', 'N/A')))
                    self.archived_table.setItem(row, 2, QTableWidgetItem(archive.get('archived_by', '')))
                    self.archived_table.setItem(row, 3, QTableWidgetItem(archive.get('archived_at', '')[:19]))
            else:
                QMessageBox.warning(self, "Error", "Failed to load archives")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed: {e}")
    
    def _poll_news(self):
        while True:
            try:
                if self.user_id:
                    response = requests.get(f"{SERVER_URL}/news", params={'user_id': self.user_id}, timeout=5)
                    if response.status_code == 200:
                        data = response.json()
                        news_items = data.get('news_feed', [])
                        
                        def update_news():
                            self.news_list.clear()
                            for news in news_items[-5:]:
                                timestamp = datetime.fromisoformat(news['timestamp']).strftime('%H:%M')
                                self.news_list.addItem(f"[{timestamp}] {news['title']}")
                        
                        if news_items:
                            QMetaObject.invokeMethod(self, "_update_news", Qt.QueuedConnection)
            except:
                pass
            import time
            time.sleep(10)
    
    def show_about(self):
        QMessageBox.about(self, "About Bridges",
            "Bridges Client GUI\n\n"
            "Version 1.0.0\n\n"
            "Secure Communication Platform")


class QInputDialog:
    @staticmethod
    def getText(parent, title, label, echo=None):
        dialog = QDialog(parent)
        dialog.setWindowTitle(title)
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel(label))
        input_field = QLineEdit()
        if echo == QLineEdit.Password:
            input_field.setEchoMode(QLineEdit.Password)
        layout.addWidget(input_field)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        layout.addWidget(buttons)
        
        result = []
        def accept():
            result.append(input_field.text())
            dialog.accept()
        buttons.accepted.connect(accept)
        buttons.rejected.connect(dialog.reject)
        
        if dialog.exec():
            return result[0] if result else "", True
        return "", False


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = BridgesClientGUI()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()