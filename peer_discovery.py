# peer_discovery.py - Peer discovery for Bridges clients on local network

import socket
import json
import threading
import time
from datetime import datetime

BRIDGES_DISCOVERY_PORT = 45678
BRIDGES_MAGIC = b"BRIDGES_PEER_DISCOVERY_V1"


class PeerDiscovery:
    def __init__(self, user_id, server_id, client_port=0):
        self.user_id = user_id
        self.server_id = server_id
        self.client_port = client_port
        self.peers = {}
        self.running = False
        self.broadcast_socket = None
        self.listen_thread = None
    
    def start_discovery(self):
        """Start peer discovery service"""
        self.running = True
        
        # Create UDP socket for broadcasting
        self.broadcast_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.broadcast_socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        
        # Bind to listen for peer responses
        self.listen_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.listen_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.listen_socket.bind(('', BRIDGES_DISCOVERY_PORT))
        self.listen_socket.settimeout(1.0)
        
        # Start listener thread
        self.listen_thread = threading.Thread(target=self._listen_loop, daemon=True)
        self.listen_thread.start()
        
        # Start periodic broadcast
        self._broadcast_presence()
        
        print(f"🔍 Peer discovery started on port {BRIDGES_DISCOVERY_PORT}")
        return True
    
    def _broadcast_presence(self):
        """Broadcast presence to local network"""
        if not self.running:
            return
        
        try:
            message = {
                'magic': BRIDGES_MAGIC.decode(),
                'type': 'announce',
                'user_id': self.user_id,
                'server_id': self.server_id,
                'port': self.client_port,
                'timestamp': datetime.now().isoformat()
            }
            
            self.broadcast_socket.sendto(
                json.dumps(message).encode(),
                ('<broadcast>', BRIDGES_DISCOVERY_PORT)
            )
        except Exception as e:
            print(f"Broadcast error: {e}")
    
    def _listen_loop(self):
        """Listen for peer announcements"""
        while self.running:
            try:
                data, addr = self.listen_socket.recvfrom(4096)
                self._handle_message(data, addr)
            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    print(f"Listen error: {e}")
    
    def _handle_message(self, data, addr):
        """Handle incoming discovery message"""
        try:
            message = json.loads(data.decode())
            
            if message.get('magic') != BRIDGES_MAGIC.decode():
                return
            
            if message.get('type') == 'announce':
                peer_id = message.get('user_id')
                if peer_id != self.user_id:
                    self.peers[peer_id] = {
                        'ip': addr[0],
                        'port': message.get('port', 0),
                        'server_id': message.get('server_id'),
                        'last_seen': datetime.now().isoformat()
                    }
                    print(f"👤 Discovered peer: {peer_id} at {addr[0]}")
                    
        except Exception as e:
            pass
    
    def get_peers(self):
        """Get list of discovered peers"""
        return self.peers.copy()
    
    def stop_discovery(self):
        """Stop peer discovery"""
        self.running = False
        if self.broadcast_socket:
            self.broadcast_socket.close()
        if self.listen_socket:
            self.listen_socket.close()


def discover_peers(user_id, server_id):
    """Quick peer discovery"""
    discovery = PeerDiscovery(user_id, server_id)
    discovery.start_discovery()
    
    # Wait for responses
    time.sleep(3)
    
    peers = discovery.get_peers()
    discovery.stop_discovery()
    
    return peers


if __name__ == "__main__":
    import sys
    
    user_id = sys.argv[1] if len(sys.argv) > 1 else "test_user"
    server_id = sys.argv[2] if len(sys.argv) > 2 else "BRIDGE-TEST"
    
    print(f"Scanning for peers on local network...")
    peers = discover_peers(user_id, server_id)
    
    if peers:
        print(f"\nFound {len(peers)} peer(s):")
        for peer_id, info in peers.items():
            print(f"  - {peer_id} @ {info['ip']}:{info['port']}")
    else:
        print("No peers found")