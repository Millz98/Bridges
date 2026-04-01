import os
import zipfile
import json
import base64
import uuid
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from datetime import datetime


class CargoContainer:
    MAGIC_HEADER = b'BRIDGES_CARGO_V1'
    
    def __init__(self, file_path=None):
        self.file_path = file_path
        self.contents = {}
        self.metadata = {}
    
    @staticmethod
    def derive_key(password: str, salt: bytes = None) -> bytes:
        if salt is None:
            salt = os.urandom(16)
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key, salt
    
    def create(self, file_path: str, payload: bytes, password: str, 
               sender: str = None, recipient: str = None, cargo_type: str = 'general'):
        self.file_path = file_path
        
        self.metadata = {
            'cargo_id': str(uuid.uuid4()),
            'created_at': datetime.now().isoformat(),
            'sender': sender,
            'recipient': recipient,
            'cargo_type': cargo_type,
            'magic': self.MAGIC_HEADER.decode(),
        }
        
        key, salt = self.derive_key(password)
        f = Fernet(key)
        encrypted_payload = f.encrypt(payload)
        
        cargo_data = {
            'metadata': self.metadata,
            'payload': base64.b64encode(encrypted_payload).decode(),
            'salt': base64.b64encode(salt).decode(),
        }
        
        with zipfile.ZipFile(file_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.writestr('manifest.json', json.dumps(cargo_data, indent=2))
        
        return self.metadata['cargo_id']
    
    def open(self, file_path: str, password: str) -> dict:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Cargo file not found: {file_path}")
        
        with zipfile.ZipFile(file_path, 'r') as zf:
            if 'manifest.json' not in zf.namelist():
                raise ValueError("Invalid .cargo file: missing manifest")
            
            cargo_data = json.loads(zf.read('manifest.json').decode())
            
            if cargo_data['metadata'].get('magic') != self.MAGIC_HEADER.decode():
                raise ValueError("Invalid .cargo file: not a Bridges container")
            
            salt = base64.b64decode(cargo_data['salt'])
            key, _ = self.derive_key(password, salt)
            f = Fernet(key)
            
            try:
                decrypted = f.decrypt(base64.b64decode(cargo_data['payload']))
            except Exception:
                raise ValueError("Invalid password or corrupted cargo file")
            
            self.metadata = cargo_data['metadata']
            self.contents = {
                'data': decrypted,
                'cargo_id': self.metadata['cargo_id'],
                'sender': self.metadata.get('sender'),
                'recipient': self.metadata.get('recipient'),
                'cargo_type': self.metadata.get('cargo_type'),
                'created_at': self.metadata.get('created_at'),
            }
            
            return self.contents
    
    @staticmethod
    def is_cargo_file(file_path: str) -> bool:
        if not file_path.endswith('.cargo'):
            return False
        try:
            with zipfile.ZipFile(file_path, 'r') as zf:
                if 'manifest.json' not in zf.namelist():
                    return False
                cargo_data = json.loads(zf.read('manifest.json').decode())
                return cargo_data['metadata'].get('magic') == 'BRIDGES_CARGO_V1'
        except Exception:
            return False
    
    @staticmethod
    def is_cargo_file_from_bytes(data: bytes) -> bool:
        """Check if bytes represent a valid .cargo file"""
        import io
        try:
            with zipfile.ZipFile(io.BytesIO(data), 'r') as zf:
                if 'manifest.json' not in zf.namelist():
                    return False
                cargo_data = json.loads(zf.read('manifest.json').decode())
                return cargo_data['metadata'].get('magic') == 'BRIDGES_CARGO_V1'
        except Exception:
            return False


def create_cargo_file(file_path, payload, password, sender=None, recipient=None, cargo_type='general'):
    container = CargoContainer()
    return container.create(file_path, payload, password, sender, recipient, cargo_type)


def read_cargo_file(file_path, password):
    container = CargoContainer()
    return container.open(file_path, password)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: cargo.py create <file.cargo> <password> [sender] [recipient]")
        print("       cargo.py read <file.cargo> <password>")
        print("       cargo.py check <file.cargo>")
        sys.exit(1)
    
    action = sys.argv[1]
    
    if action == "create":
        if len(sys.argv) < 4:
            print("Usage: cargo.py create <file.cargo> <password> [sender] [recipient]")
            sys.exit(1)
        file_path = sys.argv[2]
        password = sys.argv[3]
        sender = sys.argv[4] if len(sys.argv) > 4 else None
        recipient = sys.argv[5] if len(sys.argv) > 5 else None
        
        sample_data = b"This is encrypted cargo content!"
        cargo_id = create_cargo_file(file_path, sample_data, password, sender, recipient)
        print(f"Created {file_path} (ID: {cargo_id})")
    
    elif action == "read":
        if len(sys.argv) < 4:
            print("Usage: cargo.py read <file.cargo> <password>")
            sys.exit(1)
        file_path = sys.argv[2]
        password = sys.argv[3]
        
        try:
            contents = read_cargo_file(file_path, password)
            print(f"Cargo ID: {contents['cargo_id']}")
            print(f"Sender: {contents['sender']}")
            print(f"Recipient: {contents['recipient']}")
            print(f"Type: {contents['cargo_type']}")
            print(f"Created: {contents['created_at']}")
            print(f"Payload: {contents['data']}")
        except Exception as e:
            print(f"Error: {e}")
    
    elif action == "check":
        if len(sys.argv) < 3:
            print("Usage: cargo.py check <file.cargo>")
            sys.exit(1)
        file_path = sys.argv[2]
        
        if CargoContainer.is_cargo_file(file_path):
            print(f"{file_path} is a valid Bridges .cargo file")
        else:
            print(f"{file_path} is NOT a valid Bridges .cargo file")