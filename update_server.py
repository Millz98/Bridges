# update_server.py - Bridges HQ Update Server

import os
import json
import time
import hashlib
import requests
from datetime import datetime, timedelta
from flask import Flask, request, jsonify
import threading
import sqlite3
from cryptography.fernet import Fernet
import base64

class BridgesHQUpdateServer:
    def __init__(self):
        self.app = Flask(__name__)
        self.server_version = "1.0.0"
        self.update_interval = 300  # 5 minutes
        self.is_running = True
        
        # Database for tracking bridge networks
        self.init_database()
        
        # Update management
        self.available_updates = {}
        self.update_history = []
        self.bridge_networks = {}
        
        # Start background tasks
        self.start_background_tasks()
        
        # Setup routes
        self.setup_routes()
    
    def init_database(self):
        """Initialize SQLite database for tracking"""
        self.conn = sqlite3.connect('bridges_hq.db', check_same_thread=False)
        self.cursor = self.conn.cursor()
        
        # Create tables
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS bridge_networks (
                server_id TEXT PRIMARY KEY,
                organization TEXT,
                version TEXT,
                last_seen TIMESTAMP,
                status TEXT,
                ip_address TEXT,
                total_users INTEGER DEFAULT 0,
                total_cargo INTEGER DEFAULT 0
            )
        ''')
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS updates (
                update_id TEXT PRIMARY KEY,
                version TEXT,
                release_date TIMESTAMP,
                description TEXT,
                changelog TEXT,
                critical BOOLEAN DEFAULT FALSE,
                rollback_version TEXT
            )
        ''')
        
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS update_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                server_id TEXT,
                update_id TEXT,
                status TEXT,
                timestamp TIMESTAMP,
                error_message TEXT
            )
        ''')
        
        self.conn.commit()
    
    def start_background_tasks(self):
        """Start background tasks for monitoring and updates"""
        self.monitor_thread = threading.Thread(target=self.monitor_bridge_networks, daemon=True)
        self.update_thread = threading.Thread(target=self.check_for_updates, daemon=True)
        
        self.monitor_thread.start()
        self.update_thread.start()
    
    def monitor_bridge_networks(self):
        """Monitor all registered bridge networks"""
        while self.is_running:
            try:
                current_time = datetime.now()
                
                # Check for inactive networks
                self.cursor.execute('''
                    SELECT server_id, last_seen FROM bridge_networks 
                    WHERE status = 'active'
                ''')
                
                for row in self.cursor.fetchall():
                    server_id, last_seen = row
                    last_seen_dt = datetime.fromisoformat(last_seen)
                    
                    # Mark as inactive if not seen for 1 hour
                    if current_time - last_seen_dt > timedelta(hours=1):
                        self.cursor.execute('''
                            UPDATE bridge_networks 
                            SET status = 'inactive' 
                            WHERE server_id = ?
                        ''', (server_id,))
                        
                        print(f"⚠️  Bridge network {server_id} marked as inactive")
                
                self.conn.commit()
                time.sleep(60)  # Check every minute
                
            except Exception as e:
                print(f"Monitor error: {e}")
                time.sleep(60)
    
    def check_for_updates(self):
        """Check for available updates"""
        while self.is_running:
            try:
                # Simulate checking for updates (in production, this would check external sources)
                self.simulate_update_check()
                time.sleep(self.update_interval)
                
            except Exception as e:
                print(f"Update check error: {e}")
                time.sleep(60)
    
    def simulate_update_check(self):
        """Simulate checking for updates"""
        # In production, this would check external repositories, security advisories, etc.
        current_time = datetime.now()
        
        # Simulate a new update every 24 hours
        if not self.available_updates or (current_time - datetime.fromisoformat(self.update_history[-1]['timestamp'])).days >= 1:
            update_id = f"UPDATE_{int(time.time())}"
            
            new_update = {
                'update_id': update_id,
                'version': f"1.{len(self.update_history) + 1}.0",
                'release_date': current_time.isoformat(),
                'description': f"Security update and performance improvements",
                'changelog': [
                    "Enhanced encryption algorithms",
                    "Improved cargo tracking",
                    "Bug fixes and security patches",
                    "Performance optimizations"
                ],
                'critical': len(self.update_history) % 5 == 0,  # Every 5th update is critical
                'rollback_version': self.server_version
            }
            
            self.available_updates[update_id] = new_update
            self.update_history.append(new_update)
            
            # Store in database
            self.cursor.execute('''
                INSERT OR REPLACE INTO updates 
                (update_id, version, release_date, description, changelog, critical, rollback_version)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                update_id,
                new_update['version'],
                new_update['release_date'],
                new_update['description'],
                json.dumps(new_update['changelog']),
                new_update['critical'],
                new_update['rollback_version']
            ))
            
            self.conn.commit()
            
            print(f"🆕 New update available: {new_update['version']}")
    
    def setup_routes(self):
        """Setup Flask routes"""
        
        @self.app.route('/')
        def hq_info():
            """Bridges HQ information"""
            return jsonify({
                'service': 'Bridges HQ Update Server',
                'version': self.server_version,
                'status': 'operational',
                'active_networks': len([n for n in self.bridge_networks.values() if n['status'] == 'active']),
                'total_networks': len(self.bridge_networks),
                'available_updates': len(self.available_updates)
            })
        
        @self.app.route('/register', methods=['POST'])
        def register_bridge_network():
            """Register a new bridge network"""
            try:
                data = request.get_json()
                server_id = data.get('server_id')
                organization = data.get('organization', 'Unknown')
                version = data.get('version', '1.0.0')
                ip_address = request.remote_addr
                
                if not server_id:
                    return jsonify({'error': 'Server ID is required'}), 400
                
                # Store network information
                self.bridge_networks[server_id] = {
                    'server_id': server_id,
                    'organization': organization,
                    'version': version,
                    'last_seen': datetime.now().isoformat(),
                    'status': 'active',
                    'ip_address': ip_address,
                    'total_users': 0,
                    'total_cargo': 0
                }
                
                # Store in database
                self.cursor.execute('''
                    INSERT OR REPLACE INTO bridge_networks 
                    (server_id, organization, version, last_seen, status, ip_address)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (server_id, organization, version, datetime.now().isoformat(), 'active', ip_address))
                
                self.conn.commit()
                
                print(f"✅ New bridge network registered: {server_id} ({organization})")
                
                return jsonify({
                    'message': 'Bridge network registered successfully',
                    'server_id': server_id,
                    'hq_version': self.server_version
                })
                
            except Exception as e:
                return jsonify({'error': f'Registration failed: {str(e)}'}), 500
        
        @self.app.route('/check-updates/<server_id>', methods=['GET'])
        def check_updates(server_id):
            """Check for updates for a specific bridge network"""
            try:
                # Update last seen timestamp
                if server_id in self.bridge_networks:
                    self.bridge_networks[server_id]['last_seen'] = datetime.now().isoformat()
                    
                    # Update database
                    self.cursor.execute('''
                        UPDATE bridge_networks 
                        SET last_seen = ? 
                        WHERE server_id = ?
                    ''', (datetime.now().isoformat(), server_id))
                    self.conn.commit()
                
                # Check if server needs updates
                current_version = self.bridge_networks.get(server_id, {}).get('version', '1.0.0')
                available_updates = []
                
                for update_id, update_info in self.available_updates.items():
                    if self.is_version_newer(update_info['version'], current_version):
                        available_updates.append({
                            'update_id': update_id,
                            'version': update_info['version'],
                            'description': update_info['description'],
                            'critical': update_info['critical'],
                            'release_date': update_info['release_date']
                        })
                
                return jsonify({
                    'server_id': server_id,
                    'current_version': current_version,
                    'hq_version': self.server_version,
                    'available_updates': available_updates,
                    'last_check': datetime.now().isoformat()
                })
                
            except Exception as e:
                return jsonify({'error': f'Update check failed: {str(e)}'}), 500
        
        @self.app.route('/download-update/<update_id>', methods=['GET'])
        def download_update(update_id):
            """Download a specific update"""
            try:
                if update_id not in self.available_updates:
                    return jsonify({'error': 'Update not found'}), 404
                
                update_info = self.available_updates[update_id]
                
                # In production, this would serve actual update files
                # For now, return update metadata
                return jsonify({
                    'update_id': update_id,
                    'update_info': update_info,
                    'download_url': f"/updates/{update_id}/files",
                    'checksum': self.generate_update_checksum(update_id),
                    'size': '2.5MB'  # Simulated size
                })
                
            except Exception as e:
                return jsonify({'error': f'Download failed: {str(e)}'}), 500
        
        @self.app.route('/update-status', methods=['POST'])
        def update_status():
            """Receive update status from bridge networks"""
            try:
                data = request.get_json()
                server_id = data.get('server_id')
                update_id = data.get('update_id')
                status = data.get('status')
                error_message = data.get('error_message', '')
                
                # Log update status
                self.cursor.execute('''
                    INSERT INTO update_logs 
                    (server_id, update_id, status, timestamp, error_message)
                    VALUES (?, ?, ?, ?, ?)
                ''', (server_id, update_id, status, datetime.now().isoformat(), error_message))
                
                self.conn.commit()
                
                print(f"📊 Update status: {server_id} - {update_id} - {status}")
                
                return jsonify({'message': 'Status received'})
                
            except Exception as e:
                return jsonify({'error': f'Status update failed: {str(e)}'}), 500
        
        @self.app.route('/networks', methods=['GET'])
        def list_networks():
            """List all registered bridge networks"""
            try:
                networks = []
                for server_id, network in self.bridge_networks.items():
                    networks.append({
                        'server_id': server_id,
                        'organization': network['organization'],
                        'version': network['version'],
                        'status': network['status'],
                        'last_seen': network['last_seen'],
                        'ip_address': network['ip_address']
                    })
                
                return jsonify({
                    'networks': networks,
                    'total': len(networks),
                    'active': len([n for n in networks if n['status'] == 'active'])
                })
                
            except Exception as e:
                return jsonify({'error': f'Failed to list networks: {str(e)}'}), 500
        
        @self.app.route('/updates', methods=['GET'])
        def list_updates():
            """List all available updates"""
            try:
                return jsonify({
                    'updates': list(self.available_updates.values()),
                    'total': len(self.available_updates)
                })
                
            except Exception as e:
                return jsonify({'error': f'Failed to list updates: {str(e)}'}), 500
    
    def is_version_newer(self, new_version, current_version):
        """Check if new version is newer than current version"""
        try:
            new_parts = [int(x) for x in new_version.split('.')]
            current_parts = [int(x) for x in current_version.split('.')]
            
            # Pad with zeros if needed
            max_len = max(len(new_parts), len(current_parts))
            new_parts.extend([0] * (max_len - len(new_parts)))
            current_parts.extend([0] * (max_len - len(current_parts)))
            
            return new_parts > current_parts
            
        except Exception:
            return False
    
    def generate_update_checksum(self, update_id):
        """Generate checksum for update verification"""
        if update_id in self.available_updates:
            update_data = json.dumps(self.available_updates[update_id], sort_keys=True)
            return hashlib.sha256(update_data.encode()).hexdigest()
        return None
    
    def run(self, host='0.0.0.0', port=8080):
        """Run the update server"""
        print("🚀 Starting Bridges HQ Update Server...")
        print(f"📊 Version: {self.server_version}")
        print(f"🌐 Listening on {host}:{port}")
        print(f"🔒 Monitoring bridge networks...")
        print(f"🔄 Update interval: {self.update_interval} seconds")
        
        self.app.run(host=host, port=port, debug=False)

if __name__ == '__main__':
    hq_server = BridgesHQUpdateServer()
    hq_server.run()
