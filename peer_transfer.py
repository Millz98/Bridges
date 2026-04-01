# peer_transfer.py - Direct peer-to-peer .cargo file transfer for Bridges

import socket
import os
import threading
import json
import time
import base64
from datetime import datetime

BRIDGES_TRANSFER_PORT = 45679
TRANSFER_MAGIC = b"BRIDGES_TRANSFER_V1"


class PeerTransferServer:
    """Server component for receiving files from peers"""
    
    def __init__(self, user_id, save_dir="received_cargo"):
        self.user_id = user_id
        self.save_dir = save_dir
        self.running = False
        self.server_socket = None
        self.received_files = []
        
        os.makedirs(save_dir, exist_ok=True)
    
    def start(self, port=BRIDGES_TRANSFER_PORT):
        """Start the transfer server"""
        self.running = True
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind(('0.0.0.0', port))
        self.server_socket.listen(5)
        self.server_socket.settimeout(1.0)
        
        self.listen_thread = threading.Thread(target=self._listen_loop, daemon=True)
        self.listen_thread.start()
        
        print(f"📥 Peer transfer server started on port {port}")
        return port
    
    def _listen_loop(self):
        """Listen for incoming connections"""
        while self.running:
            try:
                conn, addr = self.server_socket.accept()
                threading.Thread(target=self._handle_connection, args=(conn, addr), daemon=True).start()
            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    print(f"Transfer listen error: {e}")
    
    def _handle_connection(self, conn, addr):
        """Handle incoming file transfer"""
        try:
            # Receive header
            header_data = conn.recv(4096)
            if not header_data:
                return
            
            header = json.loads(header_data.decode())
            
            if header.get('magic') != TRANSFER_MAGIC.decode():
                return
            
            # Receive file data
            file_size = header.get('file_size', 0)
            file_name = header.get('file_name', 'unknown.cargo')
            
            received_data = b''
            while len(received_data) < file_size:
                chunk = conn.recv(min(8192, file_size - len(received_data)))
                if not chunk:
                    break
                received_data += chunk
            
            # Save file
            file_path = os.path.join(self.save_dir, file_name)
            with open(file_path, 'wb') as f:
                f.write(received_data)
            
            self.received_files.append({
                'file_path': file_path,
                'from_user': header.get('sender'),
                'timestamp': datetime.now().isoformat()
            })
            
            print(f"✅ Received {file_name} from {header.get('sender')}")
            
            # Send acknowledgment
            conn.sendall(b"OK")
            
        except Exception as e:
            print(f"Transfer error: {e}")
        finally:
            conn.close()
    
    def get_received_files(self):
        """Get list of received files"""
        return self.received_files.copy()
    
    def stop(self):
        """Stop the transfer server"""
        self.running = False
        if self.server_socket:
            self.server_socket.close()


class PeerTransferClient:
    """Client for sending files to peers"""
    
    def __init__(self):
        self.timeout = 30
    
    def send_file(self, peer_ip, port, file_path, sender_id):
        """Send a .cargo file to a peer"""
        if not os.path.exists(file_path):
            return {'success': False, 'error': 'File not found'}
        
        if not file_path.endswith('.cargo'):
            return {'success': False, 'error': 'Not a .cargo file'}
        
        try:
            with open(file_path, 'rb') as f:
                file_data = f.read()
            
            # Create header
            header = {
                'magic': TRANSFER_MAGIC.decode(),
                'file_name': os.path.basename(file_path),
                'file_size': len(file_data),
                'sender': sender_id,
                'timestamp': datetime.now().isoformat()
            }
            
            # Connect and send
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.timeout)
            sock.connect((peer_ip, port))
            
            # Send header
            sock.sendall(json.dumps(header).encode())
            
            # Send file data
            sock.sendall(file_data)
            
            # Wait for acknowledgment
            ack = sock.recv(1024)
            sock.close()
            
            if ack == b"OK":
                return {'success': True, 'file': file_path, 'peer': peer_ip}
            else:
                return {'success': False, 'error': 'Transfer failed'}
                
        except socket.timeout:
            return {'success': False, 'error': 'Connection timeout'}
        except Exception as e:
            return {'success': False, 'error': str(e)}


def send_cargo_to_peer(peer_ip, file_path, sender_id, port=BRIDGES_TRANSFER_PORT):
    """Quick function to send .cargo file to a peer"""
    client = PeerTransferClient()
    return client.send_file(peer_ip, port, file_path, sender_id)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 3:
        print("Usage: peer_transfer.py send <peer_ip> <file.cargo> <sender_id>")
        print("       peer_transfer.py receive <user_id>")
        sys.exit(1)
    
    action = sys.argv[1]
    
    if action == "send":
        peer_ip = sys.argv[2]
        file_path = sys.argv[3]
        sender_id = sys.argv[4] if len(sys.argv) > 4 else "sender"
        
        result = send_cargo_to_peer(peer_ip, file_path, sender_id)
        if result['success']:
            print(f"✅ File sent successfully to {peer_ip}")
        else:
            print(f"❌ Failed: {result['error']}")
    
    elif action == "receive":
        user_id = sys.argv[2]
        
        server = PeerTransferServer(user_id)
        port = server.start()
        print(f"Listening for incoming .cargo files on port {port}")
        print("Press Ctrl+C to stop")
        
        try:
            while True:
                time.sleep(10)
                received = server.get_received_files()
                if received:
                    print(f"Received {len(received)} file(s)")
        except KeyboardInterrupt:
            server.stop()
            print("Server stopped")