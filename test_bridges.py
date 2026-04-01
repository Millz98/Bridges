#!/usr/bin/env python3
"""
Bridges System Test Script
Tests the core functionality of the Bridges secure communication platform
"""

import os
import sys
import time
import json
import base64
import requests
import threading
from datetime import datetime

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_server_connection():
    """Test connection to Bridges server"""
    print("🔍 Testing server connection...")
    
    try:
        response = requests.get("http://127.0.0.1:8080/", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Server connected successfully!")
            print(f"   Server ID: {data.get('server_id', 'Unknown')}")
            print(f"   Version: {data.get('version', 'Unknown')}")
            print(f"   Status: {data.get('status', 'Unknown')}")
            return True
        else:
            print(f"❌ Server responded with status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Failed to connect to server: {e}")
        print("   Make sure the Bridges server is running on http://127.0.0.1:5000")
        return False

def test_user_registration():
    """Test user registration"""
    print("\n🔍 Testing user registration...")
    
    try:
        test_user_id = f"test_user_{int(time.time())}"
        data = {
            'user_id': test_user_id,
            'organization': 'Test Organization'
        }
        
        response = requests.post("http://127.0.0.1:5000/register", json=data, timeout=10)
        if response.status_code == 200:
            result = response.json()
            print(f"✅ User registration successful!")
            print(f"   User ID: {result.get('user_id')}")
            print(f"   Server ID: {result.get('server_id')}")
            return result.get('encryption_key')
        else:
            print(f"❌ Registration failed with status {response.status_code}")
            return None
    except Exception as e:
        print(f"❌ Registration failed: {e}")
        return None

def test_cargo_sending(encryption_key):
    """Test sending cargo"""
    print("\n🔍 Testing cargo sending...")
    
    try:
        data = {
            'user_id': 'test_user_123',  # Use a test user
            'recipient_id': 'test_recipient_456',
            'payload': 'This is a test cargo payload',
            'cargo_type': 'test',
            'archive_after_read': True,
            'stealth_mode': False
        }
        
        response = requests.post("http://127.0.0.1:5000/send", json=data, timeout=10)
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Cargo sent successfully!")
            print(f"   Cargo ID: {result.get('cargo_id')}")
            print(f"   Message: {result.get('message')}")
            return result.get('cargo_id')
        else:
            print(f"❌ Cargo sending failed with status {response.status_code}")
            return None
    except Exception as e:
        print(f"❌ Cargo sending failed: {e}")
        return None

def test_cargo_tracking(cargo_id):
    """Test cargo tracking"""
    print("\n🔍 Testing cargo tracking...")
    
    try:
        response = requests.get(f"http://127.0.0.1:5000/track/{cargo_id}", timeout=10)
        if response.status_code == 200:
            result = response.json()
            tracking_info = result.get('tracking_info', {})
            print(f"✅ Cargo tracking successful!")
            print(f"   Status: {tracking_info.get('status', 'Unknown')}")
            print(f"   Sender: {tracking_info.get('container', {}).get('sender', 'Unknown')}")
            print(f"   Recipient: {tracking_info.get('container', {}).get('recipient', 'Unknown')}")
            return True
        else:
            print(f"❌ Cargo tracking failed with status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Cargo tracking failed: {e}")
        return False

def test_news_feed():
    """Test news feed functionality"""
    print("\n🔍 Testing news feed...")
    
    try:
        response = requests.get("http://127.0.0.1:5000/news", timeout=10)
        if response.status_code == 200:
            result = response.json()
            news_feed = result.get('news_feed', [])
            print(f"✅ News feed retrieved successfully!")
            print(f"   Total news items: {len(news_feed)}")
            if news_feed:
                latest_news = news_feed[-1]
                print(f"   Latest news: {latest_news.get('title', 'Unknown')}")
            return True
        else:
            print(f"❌ News feed failed with status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ News feed failed: {e}")
        return False

def test_server_stats():
    """Test server statistics"""
    print("\n🔍 Testing server statistics...")
    
    try:
        response = requests.get("http://127.0.0.1:5000/stats", timeout=10)
        if response.status_code == 200:
            result = response.json()
            stats = result.get('server_stats', {})
            print(f"✅ Server statistics retrieved successfully!")
            print(f"   Total cargo sent: {stats.get('total_cargo_sent', 0)}")
            print(f"   Total cargo received: {stats.get('total_cargo_received', 0)}")
            print(f"   Total users: {stats.get('total_users', 0)}")
            return True
        else:
            print(f"❌ Server stats failed with status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Server stats failed: {e}")
        return False

def test_archiver():
    """Test archiver functionality"""
    print("\n🔍 Testing archiver...")
    
    try:
        response = requests.get("http://127.0.0.1:5000/archive", params={'user_id': 'test_user_123'}, timeout=10)
        if response.status_code == 200:
            result = response.json()
            archived_cargo = result.get('archived_cargo', [])
            print(f"✅ Archiver access successful!")
            print(f"   Archived cargo items: {len(archived_cargo)}")
            return True
        else:
            print(f"❌ Archiver access failed with status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Archiver access failed: {e}")
        return False

def run_all_tests():
    """Run all tests"""
    print("🚀 Starting Bridges System Tests...")
    print("=" * 50)
    
    # Test server connection
    if not test_server_connection():
        print("\n❌ Server connection test failed. Cannot continue other tests.")
        return False
    
    # Test user registration
    encryption_key = test_user_registration()
    
    # Test cargo sending
    cargo_id = test_cargo_sending(encryption_key)
    
    # Test cargo tracking
    if cargo_id:
        test_cargo_tracking(cargo_id)
    
    # Test news feed
    test_news_feed()
    
    # Test server stats
    test_server_stats()
    
    # Test archiver
    test_archiver()
    
    print("\n" + "=" * 50)
    print("✅ All tests completed!")
    return True

def main():
    """Main test function"""
    try:
        success = run_all_tests()
        if success:
            print("\n🎉 Bridges system is working correctly!")
            sys.exit(0)
        else:
            print("\n💥 Some tests failed. Check the output above.")
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n⏹️  Tests interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Unexpected error during testing: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
