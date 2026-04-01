# server_gui.py - Bridges Server Admin GUI (PySide6)

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import requests
import json
import base64
from datetime import datetime
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTableWidget, QTableWidgetItem, QLineEdit,
    QTextEdit, QTabWidget, QMessageBox, QFileDialog, QProgressBar,
    QStatusBar, QMenuBar, QMenu, QGroupBox, QFrame, QScrollArea,
    QDialog, QDialogButtonBox
)
from PySide6.QtCore import Qt, QTimer, QThread, Signal
from PySide6.QtGui import QAction, QIcon, QPalette, QColor


SERVER_URL = "http://127.0.0.1:8080"
ADMIN_PASSWORD = "admin123"  # Default, should be configured


class ServerStatsThread(QThread):
    """Background thread to fetch server stats"""
    stats_updated = Signal(dict)
    
    def run(self):
        while True:
            try:
                response = requests.get(f"{SERVER_URL}/stats", timeout=5)
                if response.status_code == 200:
                    self.stats_updated.emit(response.json())
            except:
                pass
            self.sleep(5)


class ServerGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.server_info = {}
        self.setup_ui()
        self.fetch_server_info()
        
        self.stats_thread = ServerStatsThread()
        self.stats_thread.stats_updated.connect(self.update_stats)
        self.stats_thread.start()
    
    def setup_ui(self):
        self.setWindowTitle("Bridges Server Admin")
        self.setGeometry(100, 100, 1200, 800)
        
        self.setStyleSheet("""
            QMainWindow { background-color: #1a1a2e; }
            QLabel { color: #e0e0e0; }
            QPushButton {
                background-color: #16213e;
                color: #0f3460;
                border: 1px solid #0f3460;
                padding: 8px 16px;
                border-radius: 4px;
            }
            QPushButton:hover { background-color: #0f3460; }
            QTabWidget::pane { border: 1px solid #0f3460; }
            QTabBar::tab { background: #16213e; color: #e0e0e0; padding: 8px; }
            QTabBar::tab:selected { background: #0f3460; }
            QTableWidget { background-color: #16213e; color: #e0e0e0; }
            QLineEdit { background-color: #16213e; color: #e0e0e0; border: 1px solid #0f3460; padding: 4px; }
            QTextEdit { background-color: #16213e; color: #e0e0e0; border: 1px solid #0f3460; }
            QGroupBox { color: #e0e0e0; border: 1px solid #0f3460; margin-top: 8px; font-weight: bold; }
            QStatusBar { background-color: #16213e; color: #e0e0e0; }
        """)
        
        self.create_menu_bar()
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        header = QLabel("🌉 Bridges Server Admin")
        header.setStyleSheet("font-size: 24px; font-weight: bold; color: #e94560; padding: 10px;")
        layout.addWidget(header)
        
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        
        self.create_dashboard_tab()
        self.create_archiver_tab()
        self.create_users_tab()
        self.create_news_tab()
        self.create_join_requests_tab()
        self.create_settings_tab()
        
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Connected to server")
    
    def create_menu_bar(self):
        menubar = self.menuBar()
        
        file_menu = menubar.addMenu("File")
        refresh_action = QAction("Refresh", self)
        refresh_action.triggered.connect(self.fetch_server_info)
        file_menu.addAction(refresh_action)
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
        
        info_group = QGroupBox("Server Information")
        info_layout = QVBoxLayout()
        
        self.server_id_label = QLabel("Server ID: Loading...")
        self.server_version_label = QLabel("Version: Loading...")
        self.server_status_label = QLabel("Status: Loading...")
        
        info_layout.addWidget(self.server_id_label)
        info_layout.addWidget(self.server_version_label)
        info_layout.addWidget(self.server_status_label)
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)
        
        stats_group = QGroupBox("Statistics")
        stats_layout = QHBoxLayout()
        
        self.total_cargo_sent_label = QLabel("Total Cargo Sent: 0")
        self.total_cargo_sent_label.setStyleSheet("font-size: 18px; color: #e94560;")
        self.total_cargo_received_label = QLabel("Total Cargo Received: 0")
        self.total_cargo_received_label.setStyleSheet("font-size: 18px; color: #e94560;")
        self.total_users_label = QLabel("Total Users: 0")
        self.total_users_label.setStyleSheet("font-size: 18px; color: #e94560;")
        self.last_activity_label = QLabel("Last Activity: N/A")
        
        stats_layout.addWidget(self.total_cargo_sent_label)
        stats_layout.addWidget(self.total_cargo_received_label)
        stats_layout.addWidget(self.total_users_label)
        stats_layout.addWidget(self.last_activity_label)
        
        stats_group.setLayout(stats_layout)
        layout.addWidget(stats_group)
        
        quick_actions = QGroupBox("Quick Actions")
        qa_layout = QHBoxLayout()
        
        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.clicked.connect(self.fetch_server_info)
        
        backup_btn = QPushButton("💾 Backup Archiver")
        backup_btn.clicked.connect(self.backup_archiver)
        
        clear_logs_btn = QPushButton("🗑️ Clear Logs")
        clear_logs_btn.clicked.connect(self.clear_logs)
        
        qa_layout.addWidget(refresh_btn)
        qa_layout.addWidget(backup_btn)
        qa_layout.addWidget(clear_logs_btn)
        
        quick_actions.setLayout(qa_layout)
        layout.addWidget(quick_actions)
        
        layout.addStretch()
        self.tabs.addTab(tab, "📊 Dashboard")
    
    def create_archiver_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        controls = QHBoxLayout()
        
        refresh_archives_btn = QPushButton("🔄 Refresh Archives")
        refresh_archives_btn.clicked.connect(self.load_archives)
        controls.addWidget(refresh_archives_btn)
        
        controls.addStretch()
        
        export_btn = QPushButton("📥 Export Selected")
        export_btn.clicked.connect(self.export_selected_archive)
        controls.addWidget(export_btn)
        
        delete_btn = QPushButton("🗑️ Delete Selected")
        delete_btn.clicked.connect(self.delete_selected_archive)
        controls.addWidget(delete_btn)
        
        layout.addLayout(controls)
        
        self.archives_table = QTableWidget()
        self.archives_table.setColumnCount(4)
        self.archives_table.setHorizontalHeaderLabels(["Archive ID", "File Name", "Archived By", "Timestamp"])
        self.archives_table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.archives_table)
        
        details_group = QGroupBox("Archive Details")
        details_layout = QVBoxLayout()
        
        self.archive_detail_text = QTextEdit()
        self.archive_detail_text.setReadOnly(True)
        self.archive_detail_text.setMaximumHeight(150)
        details_layout.addWidget(self.archive_detail_text)
        
        retrieve_btn = QPushButton("🔓 Retrieve (Decrypt & Export)")
        retrieve_btn.clicked.connect(self.retrieve_archive)
        details_layout.addWidget(retrieve_btn)
        
        details_group.setLayout(details_layout)
        layout.addWidget(details_group)
        
        self.tabs.addTab(tab, "📦 The Archiver")
    
    def create_users_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        controls = QHBoxLayout()
        
        refresh_users_btn = QPushButton("🔄 Refresh Users")
        refresh_users_btn.clicked.connect(self.load_users)
        controls.addWidget(refresh_users_btn)
        
        controls.addStretch()
        
        layout.addLayout(controls)
        
        self.users_table = QTableWidget()
        self.users_table.setColumnCount(3)
        self.users_table.setHorizontalHeaderLabels(["User ID", "Organization", "Registered At"])
        self.users_table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.users_table)
        
        self.tabs.addTab(tab, "👥 Users")
    
    def create_news_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        controls = QHBoxLayout()
        
        refresh_news_btn = QPushButton("🔄 Refresh News")
        refresh_news_btn.clicked.connect(self.load_news)
        controls.addWidget(refresh_news_btn)
        
        controls.addStretch()
        
        post_news_btn = QPushButton("📝 Post News")
        post_news_btn.clicked.connect(self.post_news)
        controls.addWidget(post_news_btn)
        
        layout.addLayout(controls)
        
        self.news_table = QTableWidget()
        self.news_table.setColumnCount(4)
        self.news_table.setHorizontalHeaderLabels(["ID", "Title", "Type", "Timestamp"])
        self.news_table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.news_table)
        
        self.tabs.addTab(tab, "📰 News Feed")
    
    def create_join_requests_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        controls = QHBoxLayout()
        
        refresh_btn = QPushButton("🔄 Refresh Requests")
        refresh_btn.clicked.connect(self.load_join_requests)
        controls.addWidget(refresh_btn)
        
        controls.addStretch()
        
        layout.addLayout(controls)
        
        self.join_requests_table = QTableWidget()
        self.join_requests_table.setColumnCount(4)
        self.join_requests_table.setHorizontalHeaderLabels(["User ID", "Organization", "Requested At", "Status"])
        self.join_requests_table.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.join_requests_table)
        
        action_group = QGroupBox("Actions")
        action_layout = QHBoxLayout()
        
        approve_btn = QPushButton("✅ Approve Selected")
        approve_btn.clicked.connect(self.approve_selected_request)
        action_layout.addWidget(approve_btn)
        
        deny_btn = QPushButton("❌ Deny Selected")
        deny_btn.clicked.connect(self.deny_selected_request)
        action_layout.addWidget(deny_btn)
        
        action_layout.addStretch()
        
        action_group.setLayout(action_layout)
        layout.addWidget(action_group)
        
        self.tabs.addTab(tab, "🔗 Join Requests")
    
    def load_join_requests(self):
        try:
            response = requests.get(
                f"{SERVER_URL}/admin/join-requests",
                params={'password': self.admin_password_input.text()},
                timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                requests_list = data.get('join_requests', [])
                
                self.join_requests_table.setRowCount(0)
                for req in requests_list:
                    row = self.join_requests_table.rowCount()
                    self.join_requests_table.insertRow(row)
                    self.join_requests_table.setItem(row, 0, QTableWidgetItem(req.get('user_id', '')))
                    self.join_requests_table.setItem(row, 1, QTableWidgetItem(req.get('organization', '')))
                    self.join_requests_table.setItem(row, 2, QTableWidgetItem(req.get('requested_at', '')[:19]))
                    self.join_requests_table.setItem(row, 3, QTableWidgetItem(req.get('status', '')))
                
                self.status_bar.showMessage(f"Loaded {len(requests_list)} join requests")
            else:
                QMessageBox.warning(self, "Error", "Failed to load requests")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed: {e}")
    
    def approve_selected_request(self):
        selected = self.join_requests_table.selectedIndexes()
        if not selected:
            QMessageBox.warning(self, "No Selection", "Select a request to approve")
            return
        
        row = selected[0].row()
        user_id = self.join_requests_table.item(row, 0).text()
        
        try:
            response = requests.post(
                f"{SERVER_URL}/admin/approve-join",
                json={'user_id': user_id, 'password': self.admin_password_input.text()},
                timeout=10
            )
            if response.status_code == 200:
                QMessageBox.information(self, "Success", f"Approved {user_id}")
                self.load_join_requests()
            else:
                QMessageBox.warning(self, "Error", "Failed to approve")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed: {e}")
    
    def deny_selected_request(self):
        selected = self.join_requests_table.selectedIndexes()
        if not selected:
            QMessageBox.warning(self, "No Selection", "Select a request to deny")
            return
        
        row = selected[0].row()
        user_id = self.join_requests_table.item(row, 0).text()
        
        try:
            response = requests.post(
                f"{SERVER_URL}/admin/deny-join",
                json={'user_id': user_id, 'password': self.admin_password_input.text()},
                timeout=10
            )
            if response.status_code == 200:
                QMessageBox.information(self, "Success", f"Denied {user_id}")
                self.load_join_requests()
            else:
                QMessageBox.warning(self, "Error", "Failed to deny")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed: {e}")
    
    def create_settings_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        server_group = QGroupBox("Server Settings")
        server_layout = QVBoxLayout()
        
        server_layout.addWidget(QLabel("Server URL:"))
        self.server_url_input = QLineEdit(SERVER_URL)
        server_layout.addWidget(self.server_url_input)
        
        server_layout.addWidget(QLabel("Admin Password:"))
        self.admin_password_input = QLineEdit(ADMIN_PASSWORD)
        self.admin_password_input.setEchoMode(QLineEdit.Password)
        server_layout.addWidget(self.admin_password_input)
        
        save_btn = QPushButton("Save Settings")
        save_btn.clicked.connect(self.save_settings)
        server_layout.addWidget(save_btn)
        
        server_group.setLayout(server_layout)
        layout.addWidget(server_group)
        
        about_group = QGroupBox("About")
        about_layout = QVBoxLayout()
        about_layout.addWidget(QLabel("Bridges Server Admin GUI"))
        about_layout.addWidget(QLabel("Version 1.0.0"))
        about_layout.addWidget(QLabel("Enterprise Secure Communication Platform"))
        about_group.setLayout(about_layout)
        layout.addWidget(about_group)
        
        layout.addStretch()
        self.tabs.addTab(tab, "⚙️ Settings")
    
    def fetch_server_info(self):
        try:
            response = requests.get(f"{SERVER_URL}/", timeout=5)
            if response.status_code == 200:
                self.server_info = response.json()
                self.server_id_label.setText(f"Server ID: {self.server_info.get('server_id', 'N/A')}")
                self.server_version_label.setText(f"Version: {self.server_info.get('version', 'N/A')}")
                self.server_status_label.setText(f"Status: {self.server_info.get('status', 'Unknown')}")
                self.status_bar.showMessage(f"Connected - {self.server_info.get('server_id')}")
        except Exception as e:
            self.status_bar.showMessage(f"Connection failed: {e}")
    
    def update_stats(self, data):
        try:
            stats = data.get('server_stats', {})
            self.total_cargo_sent_label.setText(f"Total Cargo Sent: {stats.get('total_cargo_sent', 0)}")
            self.total_cargo_received_label.setText(f"Total Cargo Received: {stats.get('total_cargo_received', 0)}")
            self.total_users_label.setText(f"Total Users: {stats.get('total_users', 0)}")
            self.last_activity_label.setText(f"Last Activity: {stats.get('last_activity', 'N/A')}")
        except:
            pass
    
    def load_archives(self):
        try:
            response = requests.get(
                f"{SERVER_URL}/admin/archives",
                params={'password': self.admin_password_input.text()},
                timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                archives = data.get('archives', [])
                
                self.archives_table.setRowCount(0)
                for archive in archives:
                    row = self.archives_table.rowCount()
                    self.archives_table.insertRow(row)
                    self.archives_table.setItem(row, 0, QTableWidgetItem(archive.get('archive_id', '')))
                    self.archives_table.setItem(row, 1, QTableWidgetItem(archive.get('file_name', '')))
                    self.archives_table.setItem(row, 2, QTableWidgetItem(archive.get('archived_by', '')))
                    self.archives_table.setItem(row, 3, QTableWidgetItem(archive.get('archived_at', '')))
                
                self.status_bar.showMessage(f"Loaded {len(archives)} archived items")
            else:
                QMessageBox.warning(self, "Error", "Failed to load archives. Check admin password.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to connect: {e}")
    
    def retrieve_archive(self):
        selected = self.archives_table.selectedIndexes()
        if not selected:
            QMessageBox.warning(self, "No Selection", "Select an archive to retrieve")
            return
        
        row = selected[0].row()
        archive_id = self.archives_table.item(row, 0).text()
        
        try:
            response = requests.get(
                f"{SERVER_URL}/archive/{archive_id}",
                params={'password': self.admin_password_input.text()},
                timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                self.archive_detail_text.setPlainText(json.dumps(data, indent=2))
                
                file_name = data.get('file_name', 'archive.cargo')
                cargo_data = base64.b64decode(data.get('cargo_data', ''))
                
                save_path, _ = QFileDialog.getSaveFileName(self, "Save Archive", file_name)
                if save_path:
                    with open(save_path, 'wb') as f:
                        f.write(cargo_data)
                    QMessageBox.information(self, "Success", f"Archive saved to {save_path}")
            else:
                QMessageBox.warning(self, "Error", "Failed to retrieve archive")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed: {e}")
    
    def export_selected_archive(self):
        self.retrieve_archive()
    
    def delete_selected_archive(self):
        QMessageBox.information(self, "Not Implemented", "Delete functionality coming soon")
    
    def load_users(self):
        try:
            response = requests.get(f"{SERVER_URL}/stats", timeout=5)
            if response.status_code == 200:
                data = response.json()
                self.users_table.setRowCount(0)
                QMessageBox.information(self, "Info", "User list available in server logs")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed: {e}")
    
    def load_news(self):
        try:
            response = requests.get(f"{SERVER_URL}/news", timeout=5)
            if response.status_code == 200:
                data = response.json()
                news_items = data.get('news_feed', [])
                
                self.news_table.setRowCount(0)
                for news in news_items:
                    row = self.news_table.rowCount()
                    self.news_table.insertRow(row)
                    self.news_table.setItem(row, 0, QTableWidgetItem(news.get('id', '')[:8]))
                    self.news_table.setItem(row, 1, QTableWidgetItem(news.get('title', '')))
                    self.news_table.setItem(row, 2, QTableWidgetItem(news.get('type', '')))
                    self.news_table.setItem(row, 3, QTableWidgetItem(news.get('timestamp', '')))
                
                self.status_bar.showMessage(f"Loaded {len(news_items)} news items")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed: {e}")
    
    def post_news(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Post News")
        layout = QVBoxLayout(dialog)
        
        layout.addWidget(QLabel("Title:"))
        title_input = QLineEdit()
        layout.addWidget(title_input)
        
        layout.addWidget(QLabel("Content:"))
        content_input = QTextEdit()
        content_input.setMaximumHeight(100)
        layout.addWidget(content_input)
        
        layout.addWidget(QLabel("Priority:"))
        priority_input = QLineEdit("low")
        layout.addWidget(priority_input)
        
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        
        if dialog.exec():
            QMessageBox.information(self, "Info", "News posting coming soon")
    
    def backup_archiver(self):
        QMessageBox.information(self, "Backup", "Archiver backup functionality coming soon")
    
    def clear_logs(self):
        QMessageBox.information(self, "Clear Logs", "Log clearing functionality coming soon")
    
    def save_settings(self):
        global SERVER_URL, ADMIN_PASSWORD
        SERVER_URL = self.server_url_input.text()
        ADMIN_PASSWORD = self.admin_password_input.text()
        QMessageBox.information(self, "Settings", "Settings saved. Restart may be required.")
    
    def show_about(self):
        QMessageBox.about(self, "About Bridges",
            "Bridges Server Admin GUI\n\n"
            "Version 1.0.0\n\n"
            "Enterprise Secure Communication Platform\n"
            "with End-to-End Encryption")


def main():
    app = QApplication(sys.argv)
    window = ServerGUI()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()