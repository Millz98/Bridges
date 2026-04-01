#!/usr/bin/env python3
"""
Bridges Startup Script
Launches all components of the Bridges secure communication platform
"""

import os
import sys
import time
import subprocess
import threading
import signal
import requests
from datetime import datetime

class BridgesLauncher:
    def __init__(self):
        self.processes = {}
        self.is_running = True
        
        # Signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        print(f"\n🛑 Received signal {signum}, shutting down...")
        self.is_running = False
        self.shutdown_all()
        sys.exit(0)
    
    def check_python_version(self):
        """Check if Python version is compatible"""
        if sys.version_info < (3, 8):
            print("❌ Python 3.8+ is required")
            return False
        print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
        return True
    
    def check_dependencies(self):
        """Check if required packages are installed"""
        print("🔍 Checking dependencies...")
        
        required_packages = ['flask', 'cryptography', 'requests']
        missing_packages = []
        
        for package in required_packages:
            try:
                __import__(package)
                print(f"✅ {package}")
            except ImportError:
                missing_packages.append(package)
                print(f"❌ {package}")
        
        if missing_packages:
            print(f"\n❌ Missing packages: {', '.join(missing_packages)}")
            print("Install them with: pip install -r requirements.txt")
            return False
        
        print("✅ All required packages are installed")
        return True
    
    def start_bridges_server(self):
        """Start the main Bridges server"""
        print("🚀 Starting Bridges Server...")
        
        try:
            process = subprocess.Popen(
                [sys.executable, 'bridges.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            self.processes['bridges_server'] = process
            print(f"✅ Bridges Server started (PID: {process.pid})")
            
            # Wait a moment for server to start
            time.sleep(3)
            
            # Check if server is responding
            if self.wait_for_server("http://127.0.0.1:8080", "Bridges Server"):
                print("✅ Bridges Server is responding")
                return True
            else:
                print("❌ Bridges Server failed to start properly")
                return False
                
        except Exception as e:
            print(f"❌ Failed to start Bridges Server: {e}")
            return False
    
    def start_update_server(self):
        """Start the Bridges HQ update server"""
        print("🚀 Starting Bridges HQ Update Server...")
        
        try:
            process = subprocess.Popen(
                [sys.executable, 'update_server.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            self.processes['update_server'] = process
            print(f"✅ Update Server started (PID: {process.pid})")
            
            # Wait a moment for server to start
            time.sleep(3)
            
            # Check if server is responding
            if self.wait_for_server("http://127.0.0.1:8080", "Update Server"):
                print("✅ Update Server is responding")
                return True
            else:
                print("❌ Update Server failed to start properly")
                return False
                
        except Exception as e:
            print(f"❌ Failed to start Update Server: {e}")
            return False
    
    def wait_for_server(self, url, server_name, timeout=30):
        """Wait for a server to become responsive"""
        print(f"⏳ Waiting for {server_name} to become responsive...")
        
        start_time = time.time()
        while time.time() - start_time < timeout:
            try:
                response = requests.get(url, timeout=5)
                if response.status_code == 200:
                    return True
            except:
                pass
            
            time.sleep(1)
        
        return False
    
    def run_client(self):
        """Run the Bridges client in a separate thread"""
        print("🚀 Starting Bridges Client...")
        
        def run_client_thread():
            try:
                subprocess.run([sys.executable, 'client.py'], check=True)
            except subprocess.CalledProcessError as e:
                print(f"❌ Client exited with error: {e}")
            except KeyboardInterrupt:
                print("✅ Client stopped by user")
        
        client_thread = threading.Thread(target=run_client_thread, daemon=True)
        client_thread.start()
        
        print("✅ Bridges Client started in background")
        return client_thread
    
    def run_viewer(self):
        """Run the Bridges cargo viewer in a separate thread"""
        print("🚀 Starting Bridges Cargo Viewer...")
        
        def run_viewer_thread():
            try:
                subprocess.run([sys.executable, 'viewer.py'], check=True)
            except subprocess.CalledProcessError as e:
                print(f"❌ Viewer exited with error: {e}")
            except KeyboardInterrupt:
                print("✅ Viewer stopped by user")
        
        viewer_thread = threading.Thread(target=run_viewer_thread, daemon=True)
        viewer_thread.start()
        
        print("✅ Bridges Cargo Viewer started in background")
        return viewer_thread
    
    def run_tests(self):
        """Run the system tests"""
        print("🧪 Running system tests...")
        
        try:
            result = subprocess.run([sys.executable, 'test_bridges.py'], 
                                  capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                print("✅ All tests passed!")
                print(result.stdout)
            else:
                print("❌ Some tests failed!")
                print(result.stdout)
                print(result.stderr)
                
        except subprocess.TimeoutExpired:
            print("❌ Tests timed out")
        except Exception as e:
            print(f"❌ Failed to run tests: {e}")
    
    def monitor_processes(self):
        """Monitor running processes"""
        print("\n📊 Process Monitor Started")
        print("Press Ctrl+C to stop all services")
        
        while self.is_running:
            try:
                # Check process status
                for name, process in self.processes.items():
                    if process.poll() is not None:
                        print(f"⚠️  {name} has stopped (exit code: {process.returncode})")
                        del self.processes[name]
                
                # Show status
                if self.processes:
                    status = " | ".join([f"{name}: Running" for name in self.processes.keys()])
                    print(f"\r🔄 {status}", end="", flush=True)
                
                time.sleep(5)
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"\n❌ Monitor error: {e}")
                break
    
    def shutdown_all(self):
        """Shutdown all running processes"""
        print("\n🛑 Shutting down all services...")
        
        for name, process in self.processes.items():
            try:
                print(f"🛑 Stopping {name}...")
                process.terminate()
                
                # Wait for graceful shutdown
                try:
                    process.wait(timeout=10)
                    print(f"✅ {name} stopped gracefully")
                except subprocess.TimeoutExpired:
                    print(f"⚠️  {name} didn't stop gracefully, forcing...")
                    process.kill()
                    process.wait()
                    print(f"✅ {name} stopped forcefully")
                    
            except Exception as e:
                print(f"❌ Error stopping {name}: {e}")
        
        self.processes.clear()
        print("✅ All services stopped")
    
    def launch(self):
        """Launch the complete Bridges system"""
        print("🌉 Bridges Secure Communication Platform")
        print("=" * 50)
        
        # Check prerequisites
        if not self.check_python_version():
            return False
        
        if not self.check_dependencies():
            return False
        
        print("\n🚀 Launching Bridges System...")
        
        # Start servers
        if not self.start_bridges_server():
            print("❌ Failed to start Bridges Server")
            return False
        
        # Start update server (optional)
        try:
            self.start_update_server()
        except Exception as e:
            print(f"⚠️  Update Server failed to start: {e}")
            print("   Continuing without update server...")
        
        # Start client applications
        client_thread = self.run_client()
        viewer_thread = self.run_viewer()
        
        # Run tests
        time.sleep(5)  # Wait for servers to fully start
        self.run_tests()
        
        # Start monitoring
        self.monitor_processes()
        
        return True

def main():
    """Main function"""
    launcher = BridgesLauncher()
    
    try:
        success = launcher.launch()
        if success:
            print("\n🎉 Bridges system launched successfully!")
        else:
            print("\n💥 Failed to launch Bridges system")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n\n⏹️  Launch interrupted by user")
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
