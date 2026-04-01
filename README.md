# 🌉 Bridges - Secure Communication Platform

**Bridges** is an enterprise-grade secure communication and archiving platform that implements end-to-end encryption for secure cargo (file) transmission between users within isolated network environments.

## 🏗️ Architecture Overview

Bridges operates on a **federated, isolated network model** where:

- **Each organization** gets their own isolated bridge server with a persistent unique identifier
- **Each server** maintains its identity across restarts using a saved server ID file
- **No cross-network communication** - each bridge network is completely isolated
- **Centralized updates** via Bridges HQ update server for code synchronization
- **Real-time monitoring** and cargo tracking across all networks
- **Persistent archiver storage** that maintains data across server sessions

## 🔐 Key Features

### Security & Encryption
- **End-to-end encryption** using Fernet (symmetric encryption)
- **PBKDF2 key derivation** for secure key generation
- **HMAC verification** for message integrity
- **Stealth mode** with payload obfuscation
- **Base64 encoding** for safe transmission

### Network Management
- **Persistent server identifiers** that survive restarts and updates
- **User authentication** with unique user IDs
- **Organization-based access control**
- **Real-time cargo tracking** and status monitoring
- **Cross-network testing** with standalone clients

### The Archiver System
- **Built-in secure storage** on each server for sensitive data
- **Automatic archiving** based on sender preferences
- **Secure indexing** and retrieval system
- **Audit trails** for all archived cargo

### Real-time Updates
- **Synchronized news feeds** across all clients
- **Automatic updates** from Bridges HQ
- **Background synchronization** (24/7)
- **Version management** across all networks

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Virtual environment (recommended)
- Required packages (see `requirements.txt`)

### Installation & Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd bridges
   ```

2. **Create virtual environment** (recommended)
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   python3 -m pip install -r requirements.txt
   ```

4. **Start the Bridges server**
   ```bash
   python3 bridges.py
   ```
   - Server runs on `http://127.0.0.1:8080` (local) and `http://YOUR_IP:8080` (network)
   - Creates persistent server ID in `.bridge_server_id` file
   - Creates archiver storage folder for secure data

5. **Run the interactive client**
   ```bash
   python3 client.py
   ```
   - Provides full menu-driven interface
   - Supports user registration, cargo operations, tracking, and news

6. **Launch additional components** (optional)
   
   **Bridges HQ Update Server:**
   ```bash
   python3 update_server.py
   ```
   
   **Cargo Viewer (GUI):**
   ```bash
   python3 viewer.py
   ```
   
   **System Test:**
   ```bash
   python3 test_bridges.py
   ```
   
   **System Diagnostics:**
   ```bash
   python3 bridges_diagnostics.py
   ```
   
   **All-in-one Launcher:**
   ```bash
   python3 start_bridges.py
   ```

## 🌐 Standalone Client for Network Testing

The standalone client allows you to test cargo distribution between different computers on your network.

### Creating the Standalone Client

1. **Generate deployment package**
   ```bash
   python3 deploy_standalone_client.py
   ```
   This creates `bridges_standalone_client/` directory with:
   - `standalone_client.py` - The portable client
   - `standalone_requirements.txt` - Minimal dependencies
   - `start_client.sh` / `start_client.bat` - Platform startup scripts
   - `test_connection.py` - Connection testing utility
   - `DEPLOYMENT_INSTRUCTIONS.txt` - Detailed setup guide

### Setting Up Network Access

2. **Configure server for network access**
   - Find your server's IP address: `ifconfig | grep "inet " | grep -v 127.0.0.1`
   - Server automatically runs on all interfaces (`0.0.0.0:8080`)
   - Ensure firewall allows port 8080 connections

3. **Deploy to remote computer**
   - Copy the entire `bridges_standalone_client/` folder to target computer
   - No additional installation required on target machine

### Running the Standalone Client

4. **On the remote computer:**
   
   **Option A - Direct Python:**
   ```bash
   cd bridges_standalone_client
   pip install -r standalone_requirements.txt
   python3 standalone_client.py
   ```
   
   **Option B - Using startup scripts:**
   ```bash
   # Linux/macOS
   ./start_client.sh
   
   # Windows
   start_client.bat
   ```

5. **Test connection first:**
   ```bash
   python3 test_connection.py
   ```

### Standalone Client Features

- **Interactive menu system** with all core functionality
- **Server connection testing** and status monitoring
- **User registration** and authentication
- **Send/receive cargo** with full encryption
- **Cargo tracking** and status updates
- **Real-time news feed** updates
- **Server statistics** and monitoring
- **Archive management** integration

### Network Configuration Tips

- **Find server IP:** Run `ifconfig | grep "inet "` on server machine
- **Test connectivity:** Use `curl http://SERVER_IP:8080/` from client machine
- **Firewall issues:** Ensure port 8080 is open on server
- **Network discovery:** Server shows both local (127.0.0.1) and network IP on startup

## 📁 System Components

### Core Server (`bridges.py`)
- **Flask web server** with REST API endpoints (port 8080)
- **BridgeServer class** for network management and persistent server IDs
- **SecureContainer class** for encryption/decryption with stealth mode
- **TheArchiver class** for secure storage and data persistence
- **Background threads** for updates and news synchronization
- **Production mode** (debug=False) for stable operation

### Interactive Client (`client.py`)
- **Full-featured command-line interface** with menu system
- **User registration** and authentication
- **Cargo operations** (send/receive) with archive and stealth options
- **Real-time news feed** with background updates
- **Cargo tracking** and status monitoring
- **Server statistics** and archiver access

### Standalone Client (`standalone_client.py`)
- **Portable client** for network testing between computers
- **Minimal dependencies** (only `requests` package required)
- **Same functionality** as main client but optimized for deployment
- **Connection testing** and network diagnostics
- **Cross-platform compatibility** with startup scripts

### Update Server (`update_server.py`)
- **Bridges HQ central server** for coordinated updates
- **Network monitoring** and bridge registration
- **Version management** across all bridge networks
- **Update distribution** and deployment tracking
- **SQLite database** for persistent network data

### Cargo Viewer (`viewer.py`)
- **Modern Tkinter GUI** for cargo file management
- **File analysis** and content inspection
- **Multiple format support** (JSON, ZIP, binary, text)
- **Server integration** for archiver communication
- **Real-time server connection** monitoring

### Deployment & Diagnostic Tools
- **`deploy_standalone_client.py`** - Creates portable client packages
- **`start_bridges.py`** - All-in-one system launcher
- **`test_bridges.py`** - Comprehensive system testing
- **`bridges_diagnostics.py`** - Complete system health diagnostics

## 🔧 API Endpoints

### Server Endpoints (Port 8080)
- `GET /` - Server information and status
- `POST /register` - User registration with unique IDs
- `POST /send` - Send encrypted cargo with archive/stealth options
- `POST /receive` - Receive and decrypt cargo with tracking
- `GET /track/<cargo_id>` - Track cargo status and location
- `GET /news` - Get synchronized news feed updates
- `GET /archive` - Get archived cargo from The Archiver
- `GET /stats` - Server statistics and metrics
- `POST /archive` - Archive cargo in secure storage

### Update Server Endpoints (Port 5000)
- `GET /` - Bridges HQ information and status
- `POST /register` - Register bridge network with HQ
- `GET /check-updates/<server_id>` - Check for available updates
- `GET /download-update/<update_id>` - Download specific update
- `POST /update-status` - Report update installation status
- `GET /networks` - List all registered bridge networks
- `GET /updates` - List all available updates

## 📦 Cargo System

### Cargo Types
- **Sensitive Documents** - Legal, contracts, confidential paperwork
- **Encrypted Messages** - Secure communication between parties
- **Digital Certificates** - SSL certificates, cryptographic keys
- **Biometric Data** - Authentication information
- **Medical Records** - Patient information
- **Financial Data** - Transactions, account information
- **Research Data** - Sensitive research information
- **Intellectual Property** - Software code, designs, patents

### Cargo Lifecycle
1. **Creation** - Sender creates cargo with encryption and optional stealth mode
2. **Transmission** - Encrypted cargo sent to recipient with unique tracking ID
3. **Receipt** - Recipient decrypts and processes cargo with integrity verification
4. **Archiving** - Optional secure storage in The Archiver based on sender preference
5. **Tracking** - Real-time status monitoring throughout entire lifecycle

### Cargo Features
- **Unique Cargo IDs** - Each cargo gets a UUID for tracking
- **Stealth Mode** - Payload obfuscation to reduce detectability
- **Archive Flags** - Sender controls whether cargo should be archived
- **Integrity Verification** - HMAC ensures cargo hasn't been tampered with
- **Timestamp Tracking** - Creation and delivery times recorded
- **Metadata Storage** - Sender, recipient, and status information

## 🔒 Security Features

### Encryption Layers
- **Symmetric encryption** with Fernet
- **Key derivation** using PBKDF2
- **Message integrity** with HMAC-SHA256
- **Payload obfuscation** in stealth mode

### Access Control
- **User authentication** with unique IDs per bridge network
- **Organization isolation** - complete separation between bridge networks
- **Server persistence** - unique server IDs survive restarts
- **Permission-based access** to archiver and admin functions
- **Audit logging** for all cargo operations

### Network Security
- **Isolated networks** with no cross-communication between organizations
- **Secure update channels** to Bridges HQ only
- **Encrypted storage** for all sensitive data in The Archiver
- **Production-ready deployment** with debug mode disabled
- **Persistent data storage** that survives server restarts

## 🌐 Network Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Organization A│    │   Organization B│    │   Organization C│
│   Bridge Server │    │   Bridge Server │    │   Bridge Server │
│   BRIDGE-ABC123 │    │   BRIDGE-DEF456 │    │   BRIDGE-GHI789 │
└─────────┬───────┘    └─────────┬───────┘    └─────────┬───────┘
          │                      │                      │
          │                      │                      │
          └──────────────────────┼──────────────────────┘
                                 │
                    ┌─────────────┴─────────────┐
                    │      Bridges HQ            │
                    │    Update Server          │
                    │   (Central Management)    │
                    └───────────────────────────┘
```

## 📊 Monitoring & Analytics

### Real-time Metrics
- **Active users** per network
- **Cargo transmission** statistics
- **Network health** and status
- **Update deployment** progress

### News Feed System
- **Synchronized updates** across all networks
- **Priority-based notifications**
- **Real-time status updates**
- **Historical news** archiving

## 🚧 Development & Testing

### System Testing
```bash
# Test all system components
python3 test_bridges.py

# Test server connection
curl http://127.0.0.1:8080/

# Test standalone client deployment
python3 deploy_standalone_client.py
cd bridges_standalone_client
python3 test_connection.py
```

### Development Setup
```bash
# Create development environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run in development mode (optional - debug enabled)
# Edit bridges.py: change debug=False to debug=True
python3 bridges.py
```

### System Diagnostics & Validation
```bash
# Complete system diagnostics (recommended)
python3 bridges_diagnostics.py

# Quick syntax check (fast)
python3 quick_check.py
# or
./validate.sh

# Individual file checks
python3 -m py_compile filename.py
python3 -c "import filename"
```

### Pre-Deployment Health Check
```bash
# Run comprehensive diagnostics before deploying
python3 bridges_diagnostics.py

# Check the generated report for any issues
# Fix critical issues before running the system
```

### Troubleshooting
```bash
# Check for port conflicts
lsof -i :8080
lsof -i :5000

# Kill existing processes
pkill -f bridges.py
pkill -f update_server.py

# Clean archiver storage (if needed)
rm -rf archiver_storage_*

# Reset server ID (generates new one)
rm .bridge_server_id
```

## 🔮 Future Enhancements

### Planned Features
- **Blockchain integration** for decentralized verification
- **Machine learning** for threat detection
- **Advanced obfuscation** techniques
- **Multi-protocol support** for different networks
- **Cloud deployment** options
- **Mobile client** applications

### Security Improvements
- **Quantum-resistant** encryption algorithms
- **Zero-knowledge proofs** for enhanced privacy
- **Self-destructive payloads** for unauthorized access
- **Adaptive security** measures

## 📚 Documentation

- **API Reference** - Complete endpoint documentation
- **Security Guide** - Encryption and security details
- **Deployment Guide** - Production deployment instructions
- **User Manual** - End-user operation guide
- **Developer Guide** - Contributing and development

## 🤝 Contributing

We welcome contributions to Bridges! Please see our contributing guidelines for:

- **Code standards** and style guide
- **Security review** process
- **Testing requirements**
- **Documentation** standards

## 📄 License

Bridges is licensed under the [MIT License](LICENSE) - see the LICENSE file for details.

## 🆘 Support

### Getting Help
- **Documentation** - Comprehensive guides and references
- **Community Forum** - User discussions and support
- **Issue Tracker** - Bug reports and feature requests
- **Security Contact** - Security-related issues

### Current System Status
- ✅ **Core server** with persistent IDs and stable operation
- ✅ **Interactive client** with full menu system
- ✅ **Standalone client** for cross-network testing
- ✅ **The Archiver** with secure data persistence
- ✅ **Real-time news feeds** and cargo tracking
- ✅ **Stealth mode** and payload obfuscation
- ✅ **Production deployment** ready

### Quick Commands Reference
```bash
# Start server
python3 bridges.py

# Run client
python3 client.py

# Deploy standalone client
python3 deploy_standalone_client.py

# Test system
python3 test_bridges.py

# Find server IP
ifconfig | grep "inet " | grep -v 127.0.0.1
```

---

**Bridges** - Building secure bridges between organizations, one encrypted cargo at a time. 🌉

*System fully operational and ready for deployment.*
