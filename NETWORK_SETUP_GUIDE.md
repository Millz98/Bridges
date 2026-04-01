# 🌉 Bridges Network Setup Guide

## 🔧 Setting Up Network Access for Bridges Server

This guide will help you configure your Bridges server to accept connections from other computers on your network, enabling you to test cargo distribution between different machines.

## 📋 Prerequisites

- ✅ Bridges server running on your main computer
- ✅ Python 3.8+ installed on target computers
- ✅ Network connectivity between computers
- ✅ Firewall access (if applicable)

## 🌐 Step 1: Find Your Server's IP Address

### On macOS/Linux:
```bash
# Find your local IP address
ifconfig | grep "inet " | grep -v 127.0.0.1
# OR
ip addr show | grep "inet " | grep -v 127.0.0.1
```

### On Windows:
```cmd
ipconfig | findstr "IPv4"
```

**Look for an IP address like:**
- `192.168.1.100` (home networks)
- `10.0.0.50` (business networks)
- `172.20.1.104` (some corporate networks)

## 🔒 Step 2: Configure Server for Network Access

Your Bridges server is already configured to listen on all network interfaces (`0.0.0.0:8080`), which means it should accept connections from other computers.

**Current server configuration:**
```python
app.run(debug=True, host='0.0.0.0', port=8080)
```

## 🚪 Step 3: Configure Firewall (if needed)

### macOS:
1. Go to **System Preferences** → **Security & Privacy** → **Firewall**
2. Click **Firewall Options...**
3. Click **+** and add Python or your terminal application
4. Ensure **Allow incoming connections** is enabled

### Windows:
1. Open **Windows Defender Firewall**
2. Click **Allow an app or feature through Windows Defender Firewall**
3. Find Python in the list or click **Allow another app**
4. Ensure both **Private** and **Public** are checked

### Linux:
```bash
# Allow port 8080 through UFW (Ubuntu)
sudo ufw allow 8080

# Allow port 8080 through iptables
sudo iptables -A INPUT -p tcp --dport 8080 -j ACCEPT
```

## 📱 Step 4: Deploy Standalone Client to Other Computers

### Option 1: Use the Deployment Package
```bash
# On your main computer, create the package
python3 deploy_standalone_client.py

# Copy the entire 'bridges_standalone_client' folder to target computers
# You can use USB drive, network share, or cloud storage
```

### Option 2: Manual Setup on Target Computer
```bash
# 1. Install Python 3.8+
# 2. Create a new directory
mkdir bridges_client
cd bridges_client

# 3. Copy these files from your main computer:
# - standalone_client.py
# - standalone_requirements.txt

# 4. Install dependencies
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# OR
venv\\Scripts\\activate.bat  # Windows

pip install -r standalone_requirements.txt
```

## 🚀 Step 5: Test Network Connectivity

### From Target Computer:
```bash
# Test basic connectivity
ping [YOUR_SERVER_IP]

# Test port connectivity (if telnet is available)
telnet [YOUR_SERVER_IP] 8080

# Test with standalone client
python3 standalone_client.py [YOUR_SERVER_IP]:8080
```

### Example:
```bash
# If your server IP is 192.168.1.100
python3 standalone_client.py 192.168.1.100:8080

# If your server IP is 10.0.0.50
python3 standalone_client.py 10.0.0.50:8080
```

## 🔍 Step 6: Troubleshooting Network Issues

### Common Issues and Solutions:

#### 1. Connection Refused
**Problem:** `Connection refused` error
**Solution:** 
- Check if server is running
- Verify server is listening on `0.0.0.0:8080` (not just localhost)
- Check firewall settings

#### 2. Connection Timeout
**Problem:** Connection hangs or times out
**Solution:**
- Check network connectivity between computers
- Verify firewall allows outbound connections from client
- Check if antivirus software is blocking connections

#### 3. Port Already in Use
**Problem:** `Address already in use` error
**Solution:**
- Check what's using port 8080: `lsof -i :8080`
- Kill conflicting processes or change server port
- Update all client configurations with new port

#### 4. Can't Find Server
**Problem:** Client can't resolve server IP
**Solution:**
- Verify server IP address is correct
- Check if computers are on same network
- Try using server's hostname instead of IP

## 📊 Step 7: Test Cargo Distribution

### Test Scenario:
1. **Computer A (Server):** Run Bridges server
2. **Computer B (Client 1):** Run standalone client, register user "Alice"
3. **Computer C (Client 2):** Run standalone client, register user "Bob"
4. **Send Cargo:** Alice sends cargo to Bob
5. **Receive Cargo:** Bob receives and decrypts cargo
6. **Track Cargo:** Monitor cargo status across the network

### Example Commands:
```bash
# On Computer B (Alice)
python3 standalone_client.py 192.168.1.100:8080
# Register as "Alice", send cargo to "Bob"

# On Computer C (Bob)
python3 standalone_client.py 192.168.1.100:8080
# Register as "Bob", receive cargo from "Alice"
```

## 🔐 Security Considerations

### Network Security:
- **Firewall:** Only allow necessary ports (8080)
- **Network Isolation:** Consider using VPN for sensitive data
- **Access Control:** Server currently allows any IP to connect
- **Encryption:** All cargo is encrypted end-to-end

### Production Deployment:
- Use HTTPS (SSL/TLS) for production
- Implement IP whitelisting
- Add authentication layers
- Use reverse proxy (nginx, Apache)
- Monitor network access logs

## 📱 Advanced Network Configurations

### Multiple Network Interfaces:
If your server has multiple network interfaces, you can bind to specific ones:
```python
# Bind to specific interface
app.run(debug=True, host='192.168.1.100', port=8080)

# Or bind to multiple interfaces
app.run(debug=True, host='0.0.0.0', port=8080)
```

### Reverse Proxy Setup:
```nginx
# nginx configuration example
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## 🎯 Quick Test Checklist

- [ ] Server running on `0.0.0.0:8080`
- [ ] Firewall allows port 8080
- [ ] Server IP address identified
- [ ] Standalone client deployed to target computer
- [ ] Network connectivity verified
- [ ] Client can connect to server
- [ ] User registration works
- [ ] Cargo sending/receiving works
- [ ] Cargo tracking works

## 🆘 Getting Help

### Debug Information:
```bash
# Server logs
python3 bridges.py

# Client connection test
python3 test_connection.py

# Network diagnostics
ping [SERVER_IP]
telnet [SERVER_IP] 8080
```

### Common Commands:
```bash
# Check server status
curl http://[SERVER_IP]:8080/

# Check what's using port 8080
lsof -i :8080

# Test server from different computer
curl http://[SERVER_IP]:8080/
```

## 🌉 Success!

Once you've completed these steps, you'll have a fully functional Bridges system running across multiple computers, enabling you to test real-world cargo distribution scenarios in a secure, encrypted environment.

**Happy testing!** 🚀
