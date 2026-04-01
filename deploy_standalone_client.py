#!/usr/bin/env python3
"""
Standalone Bridges Client Deployment Script
This script helps set up the standalone client on different computers.

Usage:
    python3 deploy_standalone_client.py [target_directory]
    
Example:
    python3 deploy_standalone_client.py ~/bridges_client
    python3 deploy_standalone_client.py /tmp/bridges_test
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path

def create_deployment_package(target_dir):
    """Create a deployment package for the standalone client"""
    
    # Create target directory
    target_path = Path(target_dir)
    target_path.mkdir(parents=True, exist_ok=True)
    
    print(f"📦 Creating deployment package in: {target_path}")
    
    # Copy standalone client files
    files_to_copy = [
        'standalone_client.py',
        'standalone_requirements.txt',
        'README.md'
    ]
    
    for file_name in files_to_copy:
        if os.path.exists(file_name):
            shutil.copy2(file_name, target_path)
            print(f"✅ Copied: {file_name}")
        else:
            print(f"⚠️  Warning: {file_name} not found")
    
    # Create a simple startup script
    startup_script = target_path / "start_client.sh"
    with open(startup_script, 'w') as f:
        f.write("""#!/bin/bash
# Bridges Standalone Client Startup Script

echo "🌉 Bridges Standalone Client"
echo "================================"

# Check if Python 3 is available
if command -v python3 &> /dev/null; then
    echo "✅ Python 3 found"
else
    echo "❌ Python 3 not found. Please install Python 3.8+"
    exit 1
fi

# Install requirements if needed
if [ ! -d "venv" ]; then
    echo "🔧 Setting up virtual environment..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -r standalone_requirements.txt
    echo "✅ Virtual environment ready"
else
    echo "✅ Virtual environment already exists"
fi

# Start the client
echo "🚀 Starting Bridges Client..."
echo ""
echo "Usage examples:"
echo "  Connect to local server:  python3 standalone_client.py"
echo "  Connect to remote server: python3 standalone_client.py 192.168.1.100:8080"
echo ""

source venv/bin/activate
python3 standalone_client.py "$@"
""")
    
    # Make startup script executable
    os.chmod(startup_script, 0o755)
    print(f"✅ Created startup script: {startup_script}")
    
    # Create Windows batch file
    batch_file = target_path / "start_client.bat"
    with open(batch_file, 'w') as f:
        f.write("""@echo off
REM Bridges Standalone Client Startup Script (Windows)

echo 🌉 Bridges Standalone Client
echo ================================

REM Check if Python 3 is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found. Please install Python 3.8+
    pause
    exit /b 1
)

REM Install requirements if needed
if not exist "venv" (
    echo 🔧 Setting up virtual environment...
    python -m venv venv
    call venv\\Scripts\\activate.bat
    pip install -r standalone_requirements.txt
    echo ✅ Virtual environment ready
) else (
    echo ✅ Virtual environment already exists
)

REM Start the client
echo 🚀 Starting Bridges Client...
echo.
echo Usage examples:
echo   Connect to local server:  python standalone_client.py
echo   Connect to remote server: python standalone_client.py 192.168.1.100:8080
echo.

call venv\\Scripts\\activate.bat
python standalone_client.py %*
pause
""")
    
    print(f"✅ Created Windows batch file: {batch_file}")
    
    # Create a simple test script
    test_script = target_path / "test_connection.py"
    with open(test_script, 'w') as f:
        f.write("""#!/usr/bin/env python3
# Simple connection test for the standalone client
import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from standalone_client import StandaloneBridgesClient
    
    # Test with default server
    client = StandaloneBridgesClient()
    if client.test_connection():
        print("Connection test successful!")
        print("   The standalone client is ready to use.")
    else:
        print("Connection test failed!")
        print("   Please check your server configuration.")
        
except ImportError as e:
    print(f"Import error: {e}")
    print("   Please run the setup script first.")
except Exception as e:
    print(f"Error: {e}")
""")
    
    print(f"✅ Created test script: {test_script}")
    
    # Create deployment instructions
    instructions = target_path / "DEPLOYMENT_INSTRUCTIONS.txt"
    with open(instructions, 'w') as f:
        f.write("""BRIDGES STANDALONE CLIENT - DEPLOYMENT INSTRUCTIONS
================================================================

This package contains everything needed to run the Bridges standalone client
on a different computer to test cargo distribution over the network.

FILES INCLUDED:
- standalone_client.py      - Main client application
- standalone_requirements.txt - Minimal Python dependencies
- start_client.sh          - Linux/Mac startup script
- start_client.bat         - Windows startup script
- test_connection.py       - Connection test script

QUICK START:

1. INSTALL PYTHON:
   - Ensure Python 3.8+ is installed on the target computer
   - Download from: https://www.python.org/downloads/

2. SETUP (Choose your platform):

   LINUX/MAC:
   ```bash
   chmod +x start_client.sh
   ./start_client.sh
   ```

   WINDOWS:
   ```cmd
   start_client.bat
   ```

   MANUAL:
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # Linux/Mac
   # OR
   venv\\Scripts\\activate.bat  # Windows
   
   pip install -r standalone_requirements.txt
   python3 standalone_client.py
   ```

3. CONNECT TO SERVER:
   
   Local server (same computer):
   ```bash
   python3 standalone_client.py
   ```
   
   Remote server (different computer):
   ```bash
   python3 standalone_client.py 192.168.1.100:8080
   python3 standalone_client.py 10.0.0.50:8080
   python3 standalone_client.py server.company.com:8080
   ```

NETWORK CONFIGURATION:

1. SERVER SIDE:
   - Ensure the Bridges server is running
   - Check the server is listening on 0.0.0.0:8080 (not just localhost)
   - Verify firewall allows incoming connections on port 8080

2. CLIENT SIDE:
   - Ensure network connectivity to the server
   - Check firewall allows outbound connections
   - Verify the server IP and port are correct

TESTING CARGO DISTRIBUTION:

1. Start the standalone client on Computer A
2. Start the standalone client on Computer B
3. Register different users on each client
4. Send cargo from Computer A to Computer B
5. Receive cargo on Computer B
6. Track cargo status and view history

TROUBLESHOOTING:

- Connection refused: Check server is running and accessible
- Timeout errors: Check network connectivity and firewall
- Import errors: Ensure virtual environment is activated
- Port errors: Verify correct port number and server configuration

SUPPORT:
- Check the main README.md for detailed system information
- Verify server logs for any error messages
- Test network connectivity with ping/telnet

Happy testing! The Bridges system is designed to work seamlessly
   across different computers and networks.
""")
    
    print(f"✅ Created deployment instructions: {instructions}")
    
    print(f"\n🎉 Deployment package created successfully!")
    print(f"📁 Location: {target_path}")
    print(f"📋 Next steps:")
    print(f"   1. Copy the entire folder to the target computer")
    print(f"   2. Run the appropriate startup script")
    print(f"   3. Test the connection to your Bridges server")
    
    return target_path

def main():
    """Main function"""
    if len(sys.argv) > 1:
        target_dir = sys.argv[1]
    else:
        target_dir = "./bridges_standalone_client"
    
    try:
        create_deployment_package(target_dir)
    except Exception as e:
        print(f"❌ Deployment failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
