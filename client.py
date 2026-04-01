# client.py - Complete Bridges Client Implementation

import requests
import base64
import json
import os
import time
import threading
from datetime import datetime
from cryptography.fernet import Fernet
import uuid
import hashlib
import sys

# Import cargo module for .cargo container handling
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cargo import CargoContainer, create_cargo_file, read_cargo_file, CargoContainer
from peer_discovery import PeerDiscovery, discover_peers
from peer_transfer import PeerTransferServer, send_cargo_to_peer, BRIDGES_TRANSFER_PORT

class BridgesClient:
    def __init__(self, server_url="http://127.0.0.1:8080"):
        self.server_url = server_url
        self.user_id = None
        self.encryption_key = None
        self.server_id = None
        self.organization = None
        self.news_thread = None
        self.is_running = True
        
        # Peer-to-peer components
        self.peer_discovery = None
        self.peer_transfer_server = None
        self.discovered_peers = {}
        
        # Client state
        self.cargo_history = []
        self.news_feed = []
        self.last_news_update = 0
        
        # Start news feed updates
        self.start_news_updates()
    
    def start_news_updates(self):
        """Start background thread for news updates"""
        self.news_thread = threading.Thread(target=self.news_updater, daemon=True)
        self.news_thread.start()
    
    def news_updater(self):
        """Background thread to update news feed"""
        while self.is_running:
            try:
                if self.user_id:
                    self.update_news_feed()
                time.sleep(30)  # Update every 30 seconds
            except Exception as e:
                print(f"News update error: {e}")
                time.sleep(60)
    
    def update_news_feed(self):
        """Update local news feed from server"""
        try:
            response = requests.get(f"{self.server_url}/news", params={'user_id': self.user_id})
            if response.status_code == 200:
                data = response.json()
                self.news_feed = data.get('news_feed', [])
                self.last_news_update = time.time()
                
                # Display new news items
                for news in self.news_feed[-5:]:  # Show last 5 news items
                    timestamp = datetime.fromisoformat(news['timestamp']).strftime('%H:%M:%S')
                    print(f"\n📰 [{timestamp}] {news['title']}")
                    print(f"   {news['content']}")
                    
        except Exception as e:
            print(f"Failed to update news: {e}")
    
    def register_user(self, user_id, organization="Unknown"):
        """Register a new user with the Bridges server"""
        try:
            data = {
                'user_id': user_id,
                'organization': organization
            }
            
            response = requests.post(f"{self.server_url}/register", json=data)
            response.raise_for_status()
            
            result = response.json()
            self.user_id = result['user_id']
            self.encryption_key = result['encryption_key']
            self.server_id = result['server_id']
            self.organization = organization
            
            print(f"✅ Registration successful!")
            print(f"   User ID: {self.user_id}")
            print(f"   Server ID: {self.server_id}")
            print(f"   Organization: {self.organization}")
            
            return True
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Registration failed: {e}")
            return False
    
    def send_cargo(self, recipient_id, payload, cargo_type="general", 
                   archive_after_read=False, stealth_mode=False):
        """Send encrypted cargo to another user"""
        try:
            if not self.user_id:
                print("❌ Please register first")
                return None
            
            data = {
                'user_id': self.user_id,
                'recipient_id': recipient_id,
                'payload': payload,
                'cargo_type': cargo_type,
                'archive_after_read': archive_after_read,
                'stealth_mode': stealth_mode
            }
            
            response = requests.post(f"{self.server_url}/send", json=data)
            response.raise_for_status()
            
            result = response.json()
            cargo_id = result['cargo_id']
            
            # Store in cargo history
            cargo_entry = {
                'cargo_id': cargo_id,
                'recipient_id': recipient_id,
                'cargo_type': cargo_type,
                'timestamp': datetime.now().isoformat(),
                'status': 'sent',
                'archive_flag': archive_after_read,
                'stealth_mode': stealth_mode
            }
            self.cargo_history.append(cargo_entry)
            
            print(f"✅ Cargo sent successfully!")
            print(f"   Cargo ID: {cargo_id}")
            print(f"   Recipient: {recipient_id}")
            print(f"   Type: {cargo_type}")
            print(f"   Archive: {'Yes' if archive_after_read else 'No'}")
            print(f"   Stealth: {'Yes' if stealth_mode else 'No'}")
            
            return cargo_id
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Failed to send cargo: {e}")
            return None
    
    def receive_cargo(self, cargo_id, encrypted_data):
        """Receive and decrypt cargo"""
        try:
            if not self.user_id:
                print("❌ Please register first")
                return None
            
            data = {
                'user_id': self.user_id,
                'cargo_id': cargo_id,
                'encrypted_data': encrypted_data
            }
            
            response = requests.post(f"{self.server_url}/receive", json=data)
            response.raise_for_status()
            
            result = response.json()
            decrypted_payload = result['decrypted_payload']
            
            # Update cargo history
            for cargo in self.cargo_history:
                if cargo['cargo_id'] == cargo_id:
                    cargo['status'] = 'received'
                    cargo['received_at'] = datetime.now().isoformat()
                    break
            
            print(f"✅ Cargo received successfully!")
            print(f"   Cargo ID: {cargo_id}")
            print(f"   Decrypted payload: {decrypted_payload}")
            
            return decrypted_payload
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Failed to receive cargo: {e}")
            return None
    
    def track_cargo(self, cargo_id):
        """Track the status of a specific cargo"""
        try:
            response = requests.get(f"{self.server_url}/track/{cargo_id}")
            if response.status_code == 200:
                result = response.json()
                tracking_info = result['tracking_info']
                
                print(f"📦 Cargo Tracking: {cargo_id}")
                print(f"   Status: {tracking_info['status']}")
                print(f"   Sender: {tracking_info['container']['sender']}")
                print(f"   Recipient: {tracking_info['container']['recipient']}")
                print(f"   Type: {tracking_info['container']['cargo_type']}")
                print(f"   Created: {tracking_info['container']['timestamp']}")
                
                if 'sent_at' in tracking_info:
                    print(f"   Sent: {tracking_info['sent_at']}")
                if 'received_at' in tracking_info:
                    print(f"   Received: {tracking_info['received_at']}")
                
                print("   Route History:")
                for route in tracking_info['route_history']:
                    timestamp = datetime.fromisoformat(route['timestamp']).strftime('%H:%M:%S')
                    print(f"     {timestamp}: {route['location']}")
                
                return tracking_info
            else:
                print(f"❌ Cargo not found: {cargo_id}")
                return None
                
        except Exception as e:
            print(f"❌ Failed to track cargo: {e}")
            return None
    
    def get_archived_cargo(self):
        """Get list of archived cargo for the user"""
        try:
            response = requests.get(f"{self.server_url}/archive", params={'user_id': self.user_id})
            if response.status_code == 200:
                result = response.json()
                archived_cargo = result.get('archived_cargo', [])
                
                if archived_cargo:
                    print(f"📦 Archived Cargo ({len(archived_cargo)} items):")
                    for cargo in archived_cargo:
                        timestamp = datetime.fromisoformat(cargo['archived_at']).strftime('%Y-%m-%d %H:%M:%S')
                        print(f"   {cargo['cargo_id']} - {cargo['cargo_type']} - {timestamp}")
                else:
                    print("📦 No archived cargo found")
                
                return archived_cargo
            else:
                print("❌ Failed to retrieve archived cargo")
                return []
                
        except Exception as e:
            print(f"❌ Failed to get archived cargo: {e}")
            return []
    
    def get_server_stats(self):
        """Get server statistics"""
        try:
            response = requests.get(f"{self.server_url}/stats")
            if response.status_code == 200:
                result = response.json()
                stats = result['server_stats']
                
                print(f"📊 Server Statistics:")
                print(f"   Total Cargo Sent: {stats['total_cargo_sent']}")
                print(f"   Total Cargo Received: {stats['total_cargo_received']}")
                print(f"   Total Users: {stats['total_users']}")
                print(f"   Last Activity: {stats['last_activity']}")
                
                return stats
            else:
                print("❌ Failed to retrieve server stats")
                return None
                
        except Exception as e:
            print(f"❌ Failed to get server stats: {e}")
            return None
    
    def create_stealth_cargo(self, payload, obfuscation_level="medium"):
        """Create cargo with enhanced stealth features"""
        try:
            # Apply obfuscation based on level
            if obfuscation_level == "high":
                # Multiple layers of obfuscation
                obfuscated = base64.b64encode(payload.encode()).decode()
                obfuscated = hashlib.md5(obfuscated.encode()).hexdigest() + obfuscated
                obfuscated = f"STEALTH_HIGH_{obfuscated}_END"
            elif obfuscation_level == "medium":
                # Standard obfuscation
                obfuscated = base64.b64encode(payload.encode()).decode()
                obfuscated = f"STEALTH_MED_{obfuscated}_END"
            else:
                # Basic obfuscation
                obfuscated = f"STEALTH_{payload}_END"
            
            return obfuscated
            
        except Exception as e:
            print(f"❌ Failed to create stealth cargo: {e}")
            return payload
    
    def create_cargo_file(self, file_path, payload, password, recipient_id=None, cargo_type='general'):
        """Create a .cargo container file"""
        try:
            cargo_id = create_cargo_file(
                file_path=file_path,
                payload=payload.encode() if isinstance(payload, str) else payload,
                password=password,
                sender=self.user_id,
                recipient=recipient_id,
                cargo_type=cargo_type
            )
            print(f"✅ Created .cargo file: {file_path}")
            print(f"   Cargo ID: {cargo_id}")
            return cargo_id
        except Exception as e:
            print(f"❌ Failed to create cargo file: {e}")
            return None
    
    def read_cargo_file(self, file_path, password):
        """Read and decrypt a .cargo container file"""
        try:
            contents = read_cargo_file(file_path, password)
            print(f"✅ Opened: {file_path}")
            print(f"   Cargo ID: {contents['cargo_id']}")
            print(f"   From: {contents.get('sender', 'Unknown')}")
            print(f"   Type: {contents['cargo_type']}")
            print(f"   Created: {contents['created_at']}")
            print(f"   Payload: {contents['data']}")
            return contents
        except Exception as e:
            print(f"❌ Failed to read cargo file: {e}")
            return None
    
    def start_peer_services(self):
        """Start peer discovery and transfer services"""
        if not self.user_id or not self.server_id:
            print("❌ Please register first")
            return
        
        # Start peer transfer server
        self.peer_transfer_server = PeerTransferServer(self.user_id)
        port = self.peer_transfer_server.start()
        
        # Start peer discovery
        self.peer_discovery = PeerDiscovery(self.user_id, self.server_id, port)
        self.peer_discovery.start_discovery()
        
        print(f"✅ Peer services started")
    
    def stop_peer_services(self):
        """Stop peer services"""
        if self.peer_discovery:
            self.peer_discovery.stop_discovery()
        if self.peer_transfer_server:
            self.peer_transfer_server.stop()
        print("🔒 Peer services stopped")
    
    def discover_peers_on_network(self):
        """Scan network for peers"""
        if not self.user_id or not self.server_id:
            print("❌ Please register first")
            return
        
        print("🔍 Scanning for peers on local network...")
        peers = discover_peers(self.user_id, self.server_id)
        
        if peers:
            print(f"✅ Found {len(peers)} peer(s):")
            for peer_id, info in peers.items():
                print(f"   - {peer_id} @ {info['ip']}")
            self.discovered_peers = peers
        else:
            print("❌ No peers found on network")
        
        return peers
    
    def send_cargo_direct_to_peer(self, file_path, peer_ip, peer_id):
        """Send .cargo file directly to a peer"""
        if not self.user_id:
            print("❌ Please register first")
            return
        
        if not os.path.exists(file_path):
            print("❌ File not found")
            return
        
        if not file_path.endswith('.cargo'):
            print("❌ Not a .cargo file")
            return
        
        print(f"📤 Sending {file_path} to {peer_id} at {peer_ip}...")
        
        result = send_cargo_to_peer(peer_ip, file_path, self.user_id, BRIDGES_TRANSFER_PORT)
        
        if result['success']:
            print(f"✅ Successfully sent to {peer_id}")
            
            self.cargo_history.append({
                'cargo_id': os.path.basename(file_path),
                'recipient_id': peer_id,
                'recipient_ip': peer_ip,
                'file_path': file_path,
                'timestamp': datetime.now().isoformat(),
                'status': 'sent_to_peer',
                'method': 'direct'
            })
        else:
            print(f"❌ Failed: {result['error']}")
    
    def get_received_peers_files(self):
        """Get list of files received from peers"""
        if self.peer_transfer_server:
            return self.peer_transfer_server.get_received_files()
        return []
    
    def is_cargo_file(self, file_path):
        """Check if a file is a valid .cargo container"""
        return CargoContainer.is_cargo_file(file_path)
    
    def display_menu(self):
        print("\n" + "="*50)
        print("🌉 BRIDGES CLIENT - Secure Communication")
        print("="*50)
        print(f"Server: {self.server_url}")
        if self.user_id:
            print(f"User: {self.user_id} | Organization: {self.organization}")
            print(f"Server ID: {self.server_id}")
        else:
            print("Status: Not registered")
        print("="*50)
        print("1. Register User")
        print("2. Send Cargo")
        print("3. Receive Cargo")
        print("4. Track Cargo")
        print("5. View Archived Cargo")
        print("6. Server Statistics")
        print("7. News Feed")
        print("8. Cargo History")
        print("9. Create .Cargo File")
        print("10. Open .Cargo File")
        print("11. Send .Cargo File to Peer")
        print("12. Archive .Cargo to Server")
        print("13. Start Peer Services")
        print("14. Discover Peers")
        print("15. View Received from Peers")
        print("16. Exit")
        print("="*50)
    
    def run_interactive(self):
        """Run the interactive client"""
        while True:
            try:
                self.display_menu()
                choice = input("Select option (1-16): ").strip()
                
                if choice == "1":
                    self.handle_registration()
                elif choice == "2":
                    self.handle_send_cargo()
                elif choice == "3":
                    self.handle_receive_cargo()
                elif choice == "4":
                    self.handle_track_cargo()
                elif choice == "5":
                    self.get_archived_cargo()
                elif choice == "6":
                    self.get_server_stats()
                elif choice == "7":
                    self.display_news_feed()
                elif choice == "8":
                    self.display_cargo_history()
                elif choice == "9":
                    self.handle_create_cargo_file()
                elif choice == "10":
                    self.handle_open_cargo_file()
                elif choice == "11":
                    self.handle_send_cargo_to_peer()
                elif choice == "12":
                    self.handle_archive_to_server()
                elif choice == "13":
                    self.handle_start_peer_services()
                elif choice == "14":
                    self.handle_discover_peers()
                elif choice == "15":
                    self.handle_view_received_peers()
                elif choice == "16":
                    if self.peer_discovery or self.peer_transfer_server:
                        self.stop_peer_services()
                    print("👋 Goodbye!")
                    self.is_running = False
                    break
                else:
                    print("❌ Invalid option. Please try again.")
                
                input("\nPress Enter to continue...")
                
            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
                self.is_running = False
                break
            except Exception as e:
                print(f"❌ Error: {e}")
                input("\nPress Enter to continue...")
    
    def handle_registration(self):
        """Handle user registration"""
        if self.user_id:
            print("ℹ️  Already registered. Use different user ID to register another user.")
            return
        
        user_id = input("Enter user ID: ").strip()
        organization = input("Enter organization: ").strip()
        
        if user_id:
            self.register_user(user_id, organization)
    
    def handle_send_cargo(self):
        """Handle sending cargo"""
        if not self.user_id:
            print("❌ Please register first")
            return
        
        recipient_id = input("Enter recipient user ID: ").strip()
        payload = input("Enter cargo payload: ").strip()
        cargo_type = input("Enter cargo type (default: general): ").strip() or "general"
        
        archive_choice = input("Archive after reading? (y/n, default: n): ").strip().lower()
        archive_flag = archive_choice in ['y', 'yes']
        
        stealth_choice = input("Enable stealth mode? (y/n, default: n): ").strip().lower()
        stealth_mode = stealth_choice in ['y', 'yes']
        
        if recipient_id and payload:
            self.send_cargo(recipient_id, payload, cargo_type, archive_flag, stealth_mode)
    
    def handle_receive_cargo(self):
        """Handle receiving cargo"""
        if not self.user_id:
            print("❌ Please register first")
            return
        
        cargo_id = input("Enter cargo ID: ").strip()
        encrypted_data = input("Enter encrypted data: ").strip()
        
        if cargo_id and encrypted_data:
            self.receive_cargo(cargo_id, encrypted_data)
    
    def handle_track_cargo(self):
        """Handle cargo tracking"""
        if not self.user_id:
            print("❌ Please register first")
            return
        
        cargo_id = input("Enter cargo ID to track: ").strip()
        
        if cargo_id:
            self.track_cargo(cargo_id)
    
    def display_news_feed(self):
        """Display current news feed"""
        if not self.news_feed:
            print("📰 No news available")
            return
        
        print(f"\n📰 News Feed (Last {len(self.news_feed)} items):")
        for i, news in enumerate(self.news_feed[-10:], 1):  # Show last 10 items
            timestamp = datetime.fromisoformat(news['timestamp']).strftime('%Y-%m-%d %H:%M:%S')
            print(f"\n{i}. [{timestamp}] {news['title']}")
            print(f"   Type: {news['type']} | Priority: {news['priority']}")
            print(f"   {news['content']}")
    
    def display_cargo_history(self):
        """Display cargo history"""
        if not self.cargo_history:
            print("📦 No cargo history available")
            return
        
        print(f"\n📦 Cargo History ({len(self.cargo_history)} items):")
        for i, cargo in enumerate(self.cargo_history, 1):
            timestamp = datetime.fromisoformat(cargo['timestamp']).strftime('%Y-%m-%d %H:%M:%S')
            status_icon = "✅" if cargo['status'] == 'received' else "📤"
            print(f"\n{i}. {status_icon} {cargo['cargo_id']}")
            print(f"   Recipient: {cargo['recipient_id']}")
            print(f"   Type: {cargo['cargo_type']}")
            print(f"   Time: {timestamp}")
    
    def handle_create_cargo_file(self):
        """Handle creating a .cargo file"""
        if not self.user_id:
            print("❌ Please register first")
            return
        
        file_path = input("Enter file path for .cargo (e.g., secure_doc.cargo): ").strip()
        if not file_path.endswith('.cargo'):
            file_path += '.cargo'
        
        payload = input("Enter cargo content: ").strip()
        password = input("Set encryption password: ").strip()
        
        if password != input("Confirm password: ").strip():
            print("❌ Passwords don't match")
            return
        
        recipient = input("Recipient (optional): ").strip() or None
        cargo_type = input("Cargo type (default: general): ").strip() or "general"
        
        if file_path and payload and password:
            self.create_cargo_file(file_path, payload, password, recipient, cargo_type)
    
    def handle_open_cargo_file(self):
        """Handle opening a .cargo file"""
        if not self.user_id:
            print("❌ Please register first")
            return
        
        file_path = input("Enter path to .cargo file: ").strip()
        password = input("Enter decryption password: ").strip()
        
        if file_path and password:
            self.read_cargo_file(file_path, password)
    
    def handle_send_cargo_to_peer(self):
        """Handle sending .cargo file directly to a peer"""
        if not self.user_id:
            print("❌ Please register first")
            return
        
        print("\n--- Send .Cargo to Peer ---")
        print("This will prepare a .cargo file to send directly to another client")
        print("The recipient will need the file and password to open it.")
        
        file_path = input("Enter path to .cargo file: ").strip()
        peer_id = input("Enter recipient's user ID (for your reference): ").strip()
        
        if file_path and os.path.exists(file_path):
            if self.is_cargo_file(file_path):
                cargo_entry = {
                    'file_path': file_path,
                    'recipient_id': peer_id,
                    'timestamp': datetime.now().isoformat(),
                    'status': 'sent_to_peer'
                }
                self.cargo_history.append(cargo_entry)
                print(f"✅ .cargo file ready to send to {peer_id}")
                print(f"   File: {file_path}")
                print("   Send this file to your peer via external method (email, USB, etc.)")
            else:
                print("❌ Not a valid .cargo file")
        else:
            print("❌ File not found")
    
    def handle_archive_to_server(self):
        """Handle archiving .cargo file to server"""
        if not self.user_id:
            print("❌ Please register first")
            return
        
        file_path = input("Enter path to .cargo file to archive: ").strip()
        
        if not os.path.exists(file_path):
            print("❌ File not found")
            return
        
        if not self.is_cargo_file(file_path):
            print("❌ Not a valid .cargo file")
            return
        
        try:
            with open(file_path, 'rb') as f:
                cargo_data = f.read()
            
            data = {
                'user_id': self.user_id,
                'cargo_data': base64.b64encode(cargo_data).decode('utf-8'),
                'file_name': os.path.basename(file_path)
            }
            
            response = requests.post(f"{self.server_url}/archive", json=data, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Cargo archived successfully!")
                print(f"   Archive ID: {result.get('archive_id', 'N/A')}")
                
                self.cargo_history.append({
                    'cargo_id': result.get('archive_id'),
                    'file_path': file_path,
                    'timestamp': datetime.now().isoformat(),
                    'status': 'archived'
                })
            else:
                print(f"❌ Archive failed: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Failed to archive: {e}")
    
    def handle_start_peer_services(self):
        """Handle starting peer services"""
        if not self.user_id:
            print("❌ Please register first")
            return
        
        if self.peer_discovery or self.peer_transfer_server:
            print("ℹ️  Peer services already running")
            return
        
        self.start_peer_services()
    
    def handle_discover_peers(self):
        """Handle discovering peers on the network"""
        if not self.user_id:
            print("❌ Please register first")
            return
        
        if not self.peer_discovery:
            print("ℹ️  Starting peer services first...")
            self.start_peer_services()
        
        self.discover_peers_on_network()
    
    def handle_view_received_peers(self):
        """Handle viewing files received from peers"""
        if not self.user_id:
            print("❌ Please register first")
            return
        
        received = self.get_received_peers_files()
        
        if received:
            print(f"\n📥 Received from Peers ({len(received)} files):")
            for f in received:
                timestamp = datetime.fromisoformat(f['timestamp']).strftime('%Y-%m-%d %H:%M:%S')
                print(f"   - {os.path.basename(f['file_path'])} from {f['from_user']} at {timestamp}")
        else:
            print("📥 No files received from peers yet")


def main():
    """Main function to run the Bridges client"""
    print("🌉 Welcome to Bridges - Secure Communication Platform")
    print("Connecting to local server...")
    
    client = BridgesClient()
    
    # Check server connection
    try:
        response = requests.get(f"{client.server_url}/")
        if response.status_code == 200:
            server_info = response.json()
            print(f"✅ Connected to Bridges Server: {server_info['server_id']}")
            print(f"   Version: {server_info['version']}")
            print(f"   Status: {server_info['status']}")
        else:
            print("⚠️  Server responded but with unexpected status")
    except Exception as e:
        print(f"❌ Failed to connect to server: {e}")
        print("Make sure the Bridges server is running on http://127.0.0.1:8080")
        return
    
    # Run interactive client
    client.run_interactive()

if __name__ == "__main__":
    main()
