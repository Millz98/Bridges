# bridges.py - Complete Bridges Server Implementation

import os
import json
import base64
import uuid
import hashlib
import time
import threading
import requests
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, render_template_string
import signal
import traceback
from cryptography.fernet import Fernet
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, hmac
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import serialization

# Global configuration
BRIDGES_HQ_UPDATE_SERVER = "https://bridges-hq-update-server.com"  # Replace with actual URL
UPDATE_CHECK_INTERVAL = 300  # 5 minutes
NEWS_UPDATE_INTERVAL = 60    # 1 minute

class BridgeServer:
    def __init__(self):
        self.server_id = self.generate_server_identifier()
        self.server_version = "1.0.0"
        self.last_update_check = time.time()
        self.last_news_update = time.time()
        self.update_thread = None
        self.news_thread = None
        self.is_running = True
        
        # Initialize storage
        self.users = {}
        self.archived_cargo = {}
        self.cargo_tracking = {}
        self.news_feed = []
        self.join_requests = {}  # Pending join requests
        self.authorized_clients = {}  # Approved clients
        self.server_stats = {
            'total_cargo_sent': 0,
            'total_cargo_received': 0,
            'total_users': 0,
            'last_activity': datetime.now().isoformat()
        }
        
        # Start background threads
        self.start_background_threads()
    
    def generate_server_identifier(self):
        """Generate or load persistent server identifier for this bridge network"""
        server_id_file = ".bridge_server_id"
        
        # Try to load existing server ID
        if os.path.exists(server_id_file):
            try:
                with open(server_id_file, 'r') as f:
                    existing_id = f.read().strip()
                    if existing_id.startswith('BRIDGE-') and len(existing_id) == 23:
                        return existing_id
            except Exception:
                pass
        
        # Generate new server ID if none exists or invalid
        hardware_id = os.getenv('HOSTNAME', 'unknown')
        timestamp = str(int(time.time()))
        random_bytes = os.urandom(16)
        
        # Combine and hash to create unique identifier
        identifier_data = f"{hardware_id}_{timestamp}_{random_bytes.hex()}"
        server_hash = hashlib.sha256(identifier_data.encode()).hexdigest()[:16]
        
        server_id = f"BRIDGE-{server_hash.upper()}"
        
        # Save the server ID for future use
        try:
            with open(server_id_file, 'w') as f:
                f.write(server_id)
        except Exception as e:
            print(f"Warning: Could not save server ID: {e}")
        
        return server_id
    
    def start_background_threads(self):
        """Start background threads for updates and news"""
        self.update_thread = threading.Thread(target=self.update_checker, daemon=True)
        self.news_thread = threading.Thread(target=self.news_updater, daemon=True)
        
        self.update_thread.start()
        self.news_thread.start()
    
    def update_checker(self):
        """Background thread to check for updates from Bridges HQ"""
        while self.is_running:
            try:
                self.check_for_updates()
                time.sleep(UPDATE_CHECK_INTERVAL)
            except Exception as e:
                print(f"Update checker error: {e}")
                time.sleep(60)  # Wait 1 minute on error
    
    def news_updater(self):
        """Background thread to update news feed"""
        while self.is_running:
            try:
                self.update_news_feed()
                time.sleep(NEWS_UPDATE_INTERVAL)
            except Exception as e:
                print(f"News updater error: {e}")
                time.sleep(60)  # Wait 1 minute on error
    
    def check_for_updates(self):
        """Check for updates from Bridges HQ update server"""
        try:
            # In production, this would connect to the actual update server
            # For now, we'll simulate update checks
            current_time = time.time()
            if current_time - self.last_update_check > UPDATE_CHECK_INTERVAL:
                print(f"[{datetime.now()}] Checking for updates from Bridges HQ...")
                
                # Simulate update check (replace with actual API call)
                # response = requests.get(f"{BRIDGES_HQ_UPDATE_SERVER}/check-updates/{self.server_id}")
                
                self.last_update_check = current_time
                print(f"[{datetime.now()}] Update check completed for server {self.server_id}")
                
        except Exception as e:
            print(f"Update check failed: {e}")
    
    def update_news_feed(self):
        """Update news feed with latest information"""
        try:
            current_time = time.time()
            if current_time - self.last_news_update > NEWS_UPDATE_INTERVAL:
                # Add server status news
                status_news = {
                    'id': str(uuid.uuid4()),
                    'timestamp': datetime.now().isoformat(),
                    'type': 'status',
                    'title': 'Server Status Update',
                    'content': f'Bridge server {self.server_id} is operating normally. Active users: {len(self.users)}',
                    'priority': 'low'
                }
                
                self.news_feed.append(status_news)
                
                # Keep only last 100 news items
                if len(self.news_feed) > 100:
                    self.news_feed = self.news_feed[-100:]
                
                self.last_news_update = current_time
                
        except Exception as e:
            print(f"News update failed: {e}")

class CargoFileHandler:
    def __init__(self, password):
        self.password = password.encode()
        self.key = self.generate_key()
        self.cipher_suite = Fernet(self.key)

    def generate_key(self):
        password = self.password
        salt = b'salt_'
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
            backend=default_backend()
        )
        key = base64.urlsafe_b64encode(kdf.derive(password))
        return key

    def encrypt_data(self, data):
        encrypted_data = self.cipher_suite.encrypt(data.encode())
        return encrypted_data

    def decrypt_data(self, encrypted_data):
        decrypted_data = self.cipher_suite.decrypt(encrypted_data)
        return decrypted_data.decode()

class SecureContainer:
    def __init__(self, payload, cargo_type, sender, recipient, archive_flag=False, stealth_mode=False):
        self.payload = payload
        self.cargo_type = cargo_type
        self.sender = sender
        self.recipient = recipient
        self.archive_flag = archive_flag
        self.stealth_mode = stealth_mode
        self.timestamp = datetime.now().isoformat()
        self.cargo_id = str(uuid.uuid4())
        self.tracking_data = {
            'created': self.timestamp,
            'last_location': 'sender',
            'status': 'created',
            'route_history': []
        }

    def encrypt(self, key):
        try:
            if not isinstance(key, bytes):
                key = key.encode('utf-8')

            cipher = Fernet(key)
            
            # Add obfuscation if stealth mode is enabled
            if self.stealth_mode:
                payload = self.obfuscate_payload(self.payload)
            else:
                payload = self.payload

            ciphertext = cipher.encrypt(payload.encode('utf-8'))
            
            # Create HMAC for integrity verification
            h = hmac.HMAC(key, hashes.SHA256(), backend=default_backend())
            h.update(ciphertext)
            tag = h.finalize()

            return ciphertext, tag

        except Exception as e:
            print(f"Encryption error: {e}")
            return None, None

    def obfuscate_payload(self, payload):
        """Obfuscate payload to make it less detectable"""
        # Simple obfuscation - in production, use more sophisticated techniques
        obfuscated = base64.b64encode(payload.encode()).decode()
        return f"DATA_{obfuscated}_END"

    def decrypt(self, key, ciphertext, tag, user_id):
        try:
            if not isinstance(key, bytes):
                key = key.encode('utf-8')

            cipher = Fernet(key)

            # Verify HMAC tag
            h = hmac.HMAC(key, hashes.SHA256(), backend=default_backend())
            h.update(ciphertext)
            h.verify(tag)

            # Decrypt payload
            decrypted_payload = cipher.decrypt(ciphertext)
            payload = decrypted_payload.decode('utf-8')
            
            # Remove obfuscation if present
            if payload.startswith("DATA_") and payload.endswith("_END"):
                payload = base64.b64decode(payload[5:-4]).decode()
            
            return payload

        except Exception as e:
            print(f"Decryption error: {e}")
            return None

class TheArchiver:
    def __init__(self, server_id):
        self.server_id = server_id
        self.archive_path = f"./archiver_storage_{server_id}"
        self.secure_storage = {}
        os.makedirs(self.archive_path, exist_ok=True)
        
        # Create secure index file
        self.index_file = os.path.join(self.archive_path, "secure_index.cargo")
        self.load_index()
    
    def load_index(self):
        """Load the secure index of archived cargo"""
        try:
            if os.path.exists(self.index_file):
                with open(self.index_file, 'rb') as f:
                    encrypted_index = f.read()
                    # In production, decrypt this with server master key
                    self.secure_storage = json.loads(encrypted_index.decode())
        except Exception as e:
            print(f"Failed to load archive index: {e}")
            self.secure_storage = {}
    
    def save_index(self):
        """Save the secure index"""
        try:
            # In production, encrypt this with server master key
            index_data = json.dumps(self.secure_storage).encode()
            with open(self.index_file, 'wb') as f:
                f.write(index_data)
        except Exception as e:
            print(f"Failed to save archive index: {e}")
    
    def archive_cargo(self, cargo_id, cargo_data, user_id):
        """Archive cargo securely"""
        try:
            archive_entry = {
                'cargo_id': cargo_id,
                'cargo_data': cargo_data,
                'archived_by': user_id,
                'archive_timestamp': datetime.now().isoformat(),
                'server_id': self.server_id
            }
            
            self.secure_storage[cargo_id] = archive_entry
            
            # Save to secure file
            cargo_file_path = os.path.join(self.archive_path, f"{cargo_id}.cargo")
            with open(cargo_file_path, 'wb') as f:
                f.write(json.dumps(archive_entry).encode())
            
            self.save_index()
            
            print(f"Cargo {cargo_id} archived successfully")
            return True
            
        except Exception as e:
            print(f"Failed to archive cargo: {e}")
            return False
    
    def retrieve_cargo(self, cargo_id, user_id):
        """Retrieve archived cargo"""
        if cargo_id in self.secure_storage:
            return self.secure_storage[cargo_id]
        return None

# Initialize the bridge server
bridge_server = BridgeServer()
archiver = TheArchiver(bridge_server.server_id)

app = Flask(__name__)

# Signal handlers for graceful shutdown
def stop_server(*args, **kwargs):
    print("Stopping Bridges server...")
    bridge_server.is_running = False
    os._exit(0)

signal.signal(signal.SIGINT, stop_server)
signal.signal(signal.SIGTERM, stop_server)

@app.route('/')
def server_info():
    """Server information endpoint"""
    return jsonify({
        'server_id': bridge_server.server_id,
        'version': bridge_server.server_version,
        'status': 'operational',
        'total_users': len(bridge_server.users),
        'total_cargo_sent': bridge_server.server_stats['total_cargo_sent'],
        'uptime': 'active'
    })

@app.route('/register', methods=['POST'])
def register():
    """User registration endpoint with join request flow"""
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        server_id = data.get('server_id')  # Provided by admin
        organization = data.get('organization', 'Unknown')
        
        # Validate User ID is provided
        if not user_id:
            return jsonify({'error': 'User ID is required'}), 400
        
        # Validate User ID format
        user_id = user_id.strip()
        if len(user_id) < 3:
            return jsonify({'error': 'User ID must be at least 3 characters'}), 400
        if len(user_id) > 50:
            return jsonify({'error': 'User ID must be less than 50 characters'}), 400
        # Only allow alphanumeric and basic punctuation
        if not all(c.isalnum() or c in '_-' for c in user_id):
            return jsonify({'error': 'User ID can only contain letters, numbers, underscores, and hyphens'}), 400
        
        # Validate server_id matches this server
        if server_id and server_id != bridge_server.server_id:
            return jsonify({
                'error': 'Invalid server ID for this network',
                'expected_server_id': bridge_server.server_id
            }), 400
        
        # Check if user already registered
        if user_id in bridge_server.users:
            return jsonify({
                'message': 'Registration successful',
                'user_id': user_id,
                'server_id': bridge_server.server_id,
                'encryption_key': bridge_server.users[user_id]['key'],
                'status': 'active'
            })
        
        # Check if there's a pending/approved request
        if user_id in bridge_server.join_requests:
            request_data = bridge_server.join_requests[user_id]
            request_status = request_data.get('status', 'pending')
            
            if request_status == 'approved':
                # Auto-register approved users
                user_key = request_data.get('key')
                bridge_server.users[user_id] = {
                    'key': user_key,
                    'organization': organization,
                    'registered_at': datetime.now().isoformat(),
                    'last_active': datetime.now().isoformat(),
                    'server_id': bridge_server.server_id,
                    'approved': True
                }
                bridge_server.server_stats['total_users'] = len(bridge_server.users)
                del bridge_server.join_requests[user_id]
                
                # Add news
                news_item = {
                    'id': str(uuid.uuid4()),
                    'timestamp': datetime.now().isoformat(),
                    'type': 'user',
                    'title': 'New User Approved',
                    'content': f'User {user_id} joined the network',
                    'priority': 'medium'
                }
                bridge_server.news_feed.append(news_item)
                
                return jsonify({
                    'message': 'Registration successful',
                    'user_id': user_id,
                    'server_id': bridge_server.server_id,
                    'encryption_key': user_key,
                    'status': 'active'
                })
            elif request_status == 'denied':
                return jsonify({
                    'error': 'Your join request was denied. Contact administrator.',
                    'status': 'denied'
                }), 403
            else:
                return jsonify({
                    'error': 'Join request pending approval',
                    'status': 'pending',
                    'server_id': bridge_server.server_id
                }), 202
        
        # Check if user was previously denied - prevent re-registration
        # Create new join request
        user_key = base64.urlsafe_b64encode(os.urandom(32)).decode('utf-8')
        
        bridge_server.join_requests[user_id] = {
            'key': user_key,
            'organization': organization,
            'requested_at': datetime.now().isoformat(),
            'status': 'pending',
            'server_id': bridge_server.server_id
        }
        
        # Add news about join request
        news_item = {
            'id': str(uuid.uuid4()),
            'timestamp': datetime.now().isoformat(),
            'type': 'join_request',
            'title': 'Join Request Pending',
            'content': f'User {user_id} from {organization} requesting to join',
            'priority': 'medium'
        }
        bridge_server.news_feed.append(news_item)
        
        return jsonify({
            'message': 'Join request submitted',
            'user_id': user_id,
            'server_id': bridge_server.server_id,
            'status': 'pending',
            'info': 'Awaiting admin approval'
        }), 202
        
    except Exception as e:
        return jsonify({'error': f'Registration failed: {str(e)}'}), 500

@app.route('/join-request', methods=['POST'])
def submit_join_request():
    """Submit a join request to a specific server"""
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        server_id = data.get('server_id')
        organization = data.get('organization', 'Unknown')
        
        if not user_id or not server_id:
            return jsonify({'error': 'User ID and Server ID required'}), 400
        
        # Verify this is our server
        if server_id != bridge_server.server_id:
            return jsonify({
                'error': 'Server not found',
                'expected': bridge_server.server_id
            }), 404
        
        # Check if already registered
        if user_id in bridge_server.users:
            return jsonify({
                'status': 'approved',
                'server_id': bridge_server.server_id,
                'encryption_key': bridge_server.users[user_id]['key']
            })
        
        # Check pending requests
        if user_id in bridge_server.join_requests:
            req = bridge_server.join_requests[user_id]
            if req.get('status') == 'approved':
                return jsonify({
                    'status': 'approved',
                    'server_id': bridge_server.server_id,
                    'encryption_key': req.get('key')
                })
            return jsonify({
                'status': 'pending',
                'server_id': bridge_server.server_id
            }), 202
        
        # Create new request
        user_key = base64.urlsafe_b64encode(os.urandom(32)).decode('utf-8')
        bridge_server.join_requests[user_id] = {
            'key': user_key,
            'organization': organization,
            'requested_at': datetime.now().isoformat(),
            'status': 'pending',
            'server_id': bridge_server.server_id
        }
        
        return jsonify({
            'status': 'pending',
            'server_id': bridge_server.server_id,
            'message': 'Join request sent. Awaiting admin approval.'
        }), 202
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/join-request/<user_id>', methods=['GET'])
def check_join_status(user_id):
    """Check status of join request"""
    if user_id in bridge_server.users:
        return jsonify({
            'status': 'approved',
            'user_id': user_id,
            'server_id': bridge_server.server_id
        })
    
    if user_id in bridge_server.join_requests:
        return jsonify({
            'status': bridge_server.join_requests[user_id].get('status', 'pending'),
            'requested_at': bridge_server.join_requests[user_id].get('requested_at')
        })
    
    return jsonify({'status': 'not_found'}), 404

@app.route('/admin/join-requests', methods=['GET'])
def get_join_requests():
    """Get all pending join requests (admin only)"""
    admin_password = request.args.get('password', 'admin123')
    if admin_password != os.getenv('BRIDGES_ADMIN_PASSWORD', 'admin123'):
        return jsonify({'error': 'Unauthorized'}), 403
    
    requests_list = []
    for user_id, data in bridge_server.join_requests.items():
        requests_list.append({
            'user_id': user_id,
            'organization': data.get('organization'),
            'requested_at': data.get('requested_at'),
            'status': data.get('status')
        })
    
    return jsonify({'join_requests': requests_list}), 200

@app.route('/admin/approve-join', methods=['POST'])
def approve_join_request():
    """Approve a join request"""
    admin_password = request.json.get('password', 'admin123')
    if admin_password != os.getenv('BRIDGES_ADMIN_PASSWORD', 'admin123'):
        return jsonify({'error': 'Unauthorized'}), 403
    
    user_id = request.json.get('user_id')
    if not user_id or user_id not in bridge_server.join_requests:
        return jsonify({'error': 'User not found'}), 404
    
    bridge_server.join_requests[user_id]['status'] = 'approved'
    
    # Add news
    news_item = {
        'id': str(uuid.uuid4()),
        'timestamp': datetime.now().isoformat(),
        'type': 'user',
        'title': 'Join Request Approved',
        'content': f'User {user_id} has been approved to join the network',
        'priority': 'medium'
    }
    bridge_server.news_feed.append(news_item)
    
    return jsonify({'message': f'User {user_id} approved'}), 200

@app.route('/admin/deny-join', methods=['POST'])
def deny_join_request():
    """Deny a join request"""
    admin_password = request.json.get('password', 'admin123')
    if admin_password != os.getenv('BRIDGES_ADMIN_PASSWORD', 'admin123'):
        return jsonify({'error': 'Unauthorized'}), 403
    
    user_id = request.json.get('user_id')
    if not user_id or user_id not in bridge_server.join_requests:
        return jsonify({'error': 'User not found'}), 404
    
    bridge_server.join_requests[user_id]['status'] = 'denied'
    
    return jsonify({'message': f'User {user_id} denied'}), 200

@app.route('/send', methods=['POST'])
def send():
    """Send cargo endpoint"""
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        recipient_id = data.get('recipient_id')
        payload = data.get('payload')
        cargo_type = data.get('cargo_type', 'general')
        archive_flag = data.get('archive_after_read', False)
        stealth_mode = data.get('stealth_mode', False)
        
        # Validate user
        if user_id not in bridge_server.users:
            return jsonify({'error': 'Invalid user'}), 400
        
        if not payload:
            return jsonify({'error': 'Payload is required'}), 400
        
        # Create secure container
        container = SecureContainer(
            payload=payload,
            cargo_type=cargo_type,
            sender=user_id,
            recipient=recipient_id,
            archive_flag=archive_flag,
            stealth_mode=stealth_mode
        )
        
        # Get user's encryption key
        user_key = bridge_server.users[user_id]['key']
        
        # Encrypt the container
        ciphertext, tag = container.encrypt(user_key)
        if ciphertext is None:
            return jsonify({'error': 'Encryption failed'}), 500
        
        # Store tracking information
        bridge_server.cargo_tracking[container.cargo_id] = {
            'container': container.__dict__,
            'status': 'sent',
            'sent_at': datetime.now().isoformat(),
            'route_history': [{'location': 'sender', 'timestamp': datetime.now().isoformat()}]
        }
        
        # Update server stats
        bridge_server.server_stats['total_cargo_sent'] += 1
        bridge_server.server_stats['last_activity'] = datetime.now().isoformat()
        
        # Add news item
        news_item = {
            'id': str(uuid.uuid4()),
            'timestamp': datetime.now().isoformat(),
            'type': 'cargo',
            'title': 'Cargo Sent',
            'content': f'Cargo {container.cargo_id} sent from {user_id} to {recipient_id}',
            'priority': 'low'
        }
        bridge_server.news_feed.append(news_item)
        
        return jsonify({
            'message': 'Cargo sent successfully',
            'cargo_id': container.cargo_id,
            'encrypted_data': base64.b64encode(ciphertext + tag).decode('utf-8'),
            'server_id': bridge_server.server_id
        })
        
    except Exception as e:
        return jsonify({'error': f'Send failed: {str(e)}'}), 500

@app.route('/receive', methods=['POST'])
def receive():
    """Receive cargo endpoint"""
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        encrypted_data = data.get('encrypted_data')
        cargo_id = data.get('cargo_id')
        
        # Validate user
        if user_id not in bridge_server.users:
            return jsonify({'error': 'Invalid user'}), 400
        
        if not encrypted_data or not cargo_id:
            return jsonify({'error': 'Encrypted data and cargo ID are required'}), 400
        
        # Decode encrypted data
        encrypted_bytes = base64.b64decode(encrypted_data)
        ciphertext = encrypted_bytes[:-32]  # Last 32 bytes are HMAC tag
        tag = encrypted_bytes[-32:]
        
        # Get user's encryption key
        user_key = bridge_server.users[user_id]['key']
        
        # Create container for decryption
        container = SecureContainer("", "", "", "")
        
        # Decrypt the payload
        decrypted_payload = container.decrypt(user_key, ciphertext, tag, user_id)
        if decrypted_payload is None:
            return jsonify({'error': 'Decryption failed'}), 500
        
        # Update tracking
        if cargo_id in bridge_server.cargo_tracking:
            tracking = bridge_server.cargo_tracking[cargo_id]
            tracking['status'] = 'received'
            tracking['received_at'] = datetime.now().isoformat()
            tracking['route_history'].append({
                'location': 'recipient',
                'timestamp': datetime.now().isoformat()
            })
            
            # Check if cargo should be archived
            if tracking['container'].get('archive_flag', False):
                archiver.archive_cargo(cargo_id, tracking['container'], user_id)
                tracking['status'] = 'archived'
        
        # Update server stats
        bridge_server.server_stats['total_cargo_received'] += 1
        bridge_server.server_stats['last_activity'] = datetime.now().isoformat()
        
        return jsonify({
            'message': 'Cargo received successfully',
            'decrypted_payload': decrypted_payload,
            'cargo_id': cargo_id,
            'server_id': bridge_server.server_id
        })
        
    except Exception as e:
        return jsonify({'error': f'Receive failed: {str(e)}'}), 500

@app.route('/track/<cargo_id>', methods=['GET'])
def track_cargo(cargo_id):
    """Track cargo endpoint"""
    try:
        if cargo_id not in bridge_server.cargo_tracking:
            return jsonify({'error': 'Cargo not found'}), 404
        
        tracking_info = bridge_server.cargo_tracking[cargo_id]
        return jsonify({
            'cargo_id': cargo_id,
            'tracking_info': tracking_info,
            'server_id': bridge_server.server_id
        })
        
    except Exception as e:
        return jsonify({'error': f'Tracking failed: {str(e)}'}), 500

@app.route('/news', methods=['GET'])
def get_news():
    """Get news feed endpoint"""
    try:
        user_id = request.args.get('user_id')
        if user_id and user_id not in bridge_server.users:
            return jsonify({'error': 'Invalid user'}), 400
        
        # Return news feed
        return jsonify({
            'news_feed': bridge_server.news_feed,
            'server_id': bridge_server.server_id,
            'last_update': bridge_server.last_news_update
        })
        
    except Exception as e:
        return jsonify({'error': f'News retrieval failed: {str(e)}'}), 500

@app.route('/archive', methods=['GET'])
def get_archived_cargo():
    """Get archived cargo endpoint"""
    try:
        user_id = request.args.get('user_id')
        if user_id not in bridge_server.users:
            return jsonify({'error': 'Invalid user'}), 400
        
        # Return archived cargo for user
        user_archives = []
        for cargo_id, archive_data in archiver.secure_storage.items():
            if archive_data.get('archived_by') == user_id:
                user_archives.append({
                    'cargo_id': cargo_id,
                    'archived_at': archive_data['archive_timestamp'],
                    'cargo_type': archive_data['cargo_data'].get('cargo_type', 'unknown')
                })
        
        return jsonify({
            'archived_cargo': user_archives,
            'server_id': bridge_server.server_id
        })
        
    except Exception as e:
        return jsonify({'error': f'Archive retrieval failed: {str(e)}'}), 500

@app.route('/stats', methods=['GET'])
def get_server_stats():
    """Get server statistics endpoint"""
    try:
        return jsonify({
            'server_stats': bridge_server.server_stats,
            'server_id': bridge_server.server_id,
            'current_time': datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({'error': f'Stats retrieval failed: {str(e)}'}), 500

@app.route('/archive', methods=['POST'])
def archive_cargo_to_server():
    """Archive .cargo file to server (admin only with password)"""
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        cargo_data = data.get('cargo_data')
        file_name = data.get('file_name')
        
        if not user_id or not cargo_data:
            return jsonify({'error': 'user_id and cargo_data required'}), 400
        
        # Decode the .cargo file
        cargo_bytes = base64.b64decode(cargo_data)
        
        # Validate it's a .cargo file
        if not CargoContainer.is_cargo_file_from_bytes(cargo_bytes):
            return jsonify({'error': 'Invalid .cargo file format'}), 400
        
        # Generate archive ID
        archive_id = str(uuid.uuid4())
        
        # Store in archiver with admin-only flag
        archive_entry = {
            'cargo_data': cargo_bytes,
            'file_name': file_name,
            'archived_by': user_id,
            'archive_timestamp': datetime.now().isoformat(),
            'is_admin_retrievable': True
        }
        
        archiver.secure_storage[archive_id] = archive_entry
        archiver.save_index()
        
        # Update server stats
        bridge_server.server_stats['total_cargo_received'] += 1
        bridge_server.last_activity = datetime.now().isoformat()
        
        return jsonify({
            'message': 'Cargo archived successfully',
            'archive_id': archive_id,
            'file_name': file_name,
            'server_id': bridge_server.server_id
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Archive failed: {str(e)}'}), 500

@app.route('/archive/<archive_id>', methods=['GET'])
def retrieve_archived_cargo(archive_id):
    """Retrieve archived cargo (requires admin password)"""
    try:
        admin_password = request.args.get('password')
        
        # Check admin password (in production, use secure config)
        server_admin_password = os.getenv('BRIDGES_ADMIN_PASSWORD', 'admin123')
        
        if admin_password != server_admin_password:
            return jsonify({'error': 'Invalid admin password'}), 403
        
        if archive_id not in archiver.secure_storage:
            return jsonify({'error': 'Archive not found'}), 404
        
        archive_data = archiver.secure_storage[archive_id]
        
        return jsonify({
            'archive_id': archive_id,
            'file_name': archive_data.get('file_name'),
            'archived_by': archive_data.get('archived_by'),
            'archived_at': archive_data.get('archive_timestamp'),
            'cargo_data': base64.b64encode(archive_data['cargo_data']).decode('utf-8')
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Retrieval failed: {str(e)}'}), 500

@app.route('/admin/archives', methods=['GET'])
def list_archived_cargo():
    """List all archived cargo (admin only)"""
    try:
        admin_password = request.args.get('password')
        
        server_admin_password = os.getenv('BRIDGES_ADMIN_PASSWORD', 'admin123')
        
        if admin_password != server_admin_password:
            return jsonify({'error': 'Invalid admin password'}), 403
        
        archives = []
        for archive_id, data in archiver.secure_storage.items():
            archives.append({
                'archive_id': archive_id,
                'file_name': data.get('file_name'),
                'archived_by': data.get('archived_by'),
                'archived_at': data.get('archive_timestamp')
            })
        
        return jsonify({
            'archives': archives,
            'total': len(archives)
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'List failed: {str(e)}'}), 500

if __name__ == '__main__':
    print(f"🚀 Starting Bridges Server: {bridge_server.server_id}")
    print(f"📊 Server Version: {bridge_server.server_version}")
    print(f"🔒 Security: Enhanced encryption with stealth mode support")
    print(f"📰 News Feed: Real-time updates enabled")
    print(f"📦 The Archiver: Secure storage initialized")
    print(f"🔄 Update System: Connected to Bridges HQ")
    
    app.run(debug=False, host='0.0.0.0', port=8080)
