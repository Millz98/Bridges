#!/usr/bin/env python3
"""
Standalone Bridges Client
A portable client that can be run on different computers to test cargo distribution
with the Bridges server over the network.

Usage:
    python3 standalone_client.py [server_ip:port]
    
Example:
    python3 standalone_client.py 192.168.1.100:8080
    python3 standalone_client.py 10.0.0.50:8080
"""

import requests
import json
import base64
import time
import sys
import os
from datetime import datetime

class StandaloneBridgesClient:
    def __init__(self, server_url="http://127.0.0.1:8080"):
        self.server_url = server_url
        self.user_id = None
        self.encryption_key = None
        self.server_id = None
        self.organization = None
        
        # Client state
        self.cargo_history = []
        self.news_feed = []
        
        print(f"🌉 Standalone Bridges Client")
        print(f"🔗 Connecting to: {server_url}")
        print("=" * 50)
    
    def test_connection(self):
        """Test connection to the Bridges server"""
        try:
            response = requests.get(f"{self.server_url}/", timeout=10)
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Connected to Bridges Server!")
                print(f"   Server ID: {data.get('server_id', 'Unknown')}")
                print(f"   Version: {data.get('version', 'Unknown')}")
                print(f"   Status: {data.get('status', 'Unknown')}")
                print(f"   Total Users: {data.get('total_users', 0)}")
                return True
            else:
                print(f"❌ Server responded with status {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Failed to connect to server: {e}")
            print(f"   Make sure the server is running and accessible at {self.server_url}")
            return False
    
    def register_user(self, user_id, organization="Test Organization"):
        """Register a new user with the Bridges server"""
        try:
            data = {
                'user_id': user_id,
                'organization': organization
            }
            
            response = requests.post(f"{self.server_url}/register", json=data, timeout=10)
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
    
    def send_cargo(self, recipient_id, payload, cargo_type="test", 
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
            
            response = requests.post(f"{self.server_url}/send", json=data, timeout=10)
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
            
            response = requests.post(f"{self.server_url}/receive", json=data, timeout=10)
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
            response = requests.get(f"{self.server_url}/track/{cargo_id}", timeout=10)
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
    
    def get_news_feed(self):
        """Get the latest news feed"""
        try:
            response = requests.get(f"{self.server_url}/news", timeout=10)
            if response.status_code == 200:
                result = response.json()
                news_feed = result.get('news_feed', [])
                
                if news_feed:
                    print(f"📰 News Feed (Last {len(news_feed)} items):")
                    for i, news in enumerate(news_feed[-5:], 1):  # Show last 5 items
                        timestamp = datetime.fromisoformat(news['timestamp']).strftime('%Y-%m-%d %H:%M:%S')
                        print(f"\n{i}. [{timestamp}] {news['title']}")
                        print(f"   Type: {news['type']} | Priority: {news['priority']}")
                        print(f"   {news['content']}")
                else:
                    print("📰 No news available")
                
                return news_feed
            else:
                print("❌ Failed to retrieve news feed")
                return []
                
        except Exception as e:
            print(f"❌ Failed to get news feed: {e}")
            return []
    
    def get_server_stats(self):
        """Get server statistics"""
        try:
            response = requests.get(f"{self.server_url}/stats", timeout=10)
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
    
    def display_menu(self):
        """Display the main menu"""
        print("\n" + "=" * 50)
        print("🌉 STANDALONE BRIDGES CLIENT")
        print("=" * 50)
        print(f"Server: {self.server_url}")
        if self.user_id:
            print(f"User: {self.user_id} | Organization: {self.organization}")
            print(f"Server ID: {self.server_id}")
        else:
            print("Status: Not registered")
        print("=" * 50)
        print("1. Test Connection")
        print("2. Register User")
        print("3. Send Cargo")
        print("4. Receive Cargo")
        print("5. Track Cargo")
        print("6. View News Feed")
        print("7. Server Statistics")
        print("8. Cargo History")
        print("9. Exit")
        print("=" * 50)
    
    def run_interactive(self):
        """Run the interactive client"""
        while True:
            try:
                self.display_menu()
                choice = input("Select option (1-9): ").strip()
                
                if choice == "1":
                    self.test_connection()
                elif choice == "2":
                    self.handle_registration()
                elif choice == "3":
                    self.handle_send_cargo()
                elif choice == "4":
                    self.handle_receive_cargo()
                elif choice == "5":
                    self.handle_track_cargo()
                elif choice == "6":
                    self.get_news_feed()
                elif choice == "7":
                    self.get_server_stats()
                elif choice == "8":
                    self.display_cargo_history()
                elif choice == "9":
                    print("👋 Goodbye!")
                    break
                else:
                    print("❌ Invalid option. Please try again.")
                
                input("\nPress Enter to continue...")
                
            except KeyboardInterrupt:
                print("\n👋 Goodbye!")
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
        cargo_type = input("Enter cargo type (default: test): ").strip() or "test"
        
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
            print(f"   Status: {cargo['status']}")
            print(f"   Archive: {'Yes' if cargo['archive_flag'] else 'No'}")
            print(f"   Stealth: {'Yes' if cargo['stealth_mode'] else 'No'}")

def main():
    """Main function"""
    # Get server URL from command line argument or use default
    if len(sys.argv) > 1:
        server_url = sys.argv[1]
        if not server_url.startswith('http'):
            server_url = f"http://{server_url}"
    else:
        server_url = "http://127.0.0.1:8080"
    
    print("🌉 Standalone Bridges Client")
    print("=" * 50)
    print("This client can be run on different computers to test")
    print("cargo distribution with the Bridges server over the network.")
    print("=" * 50)
    
    client = StandaloneBridgesClient(server_url)
    
    # Test connection first
    if client.test_connection():
        print("\n✅ Ready to use! Starting interactive mode...")
        client.run_interactive()
    else:
        print("\n❌ Cannot connect to server. Please check:")
        print("   1. Server is running")
        print("   2. Network connectivity")
        print("   3. Firewall settings")
        print("   4. Server IP and port are correct")
        print(f"\n   Current server URL: {server_url}")

if __name__ == "__main__":
    main()
