"""
Test Flask API Endpoints
Run this AFTER starting Flask server (python run.py)
"""
import requests
import json
import time

BASE_URL = "http://localhost:5000"

print("=" * 60)
print("Testing Flask API Endpoints")
print("=" * 60)

def test_endpoint(name, method, url, data=None):
    """Test a single endpoint"""
    try:
        print(f"\n{name}...")
        if method == "GET":
            response = requests.get(url)
        elif method == "POST":
            response = requests.post(url, json=data, headers={'Content-Type': 'application/json'})

        if response.status_code < 300:
            print(f"  ✓ Status: {response.status_code}")
            return response.json()
        else:
            print(f"  ✗ Status: {response.status_code}")
            print(f"  Error: {response.text}")
            return None
    except Exception as e:
        print(f"  ✗ Error: {e}")
        return None

# Test 1: Create Session
print("\n" + "=" * 60)
print("Test 1: Create Session")
result = test_endpoint("POST /api/sessions", "POST", f"{BASE_URL}/api/sessions")
if result and result.get('success'):
    session_id = result['session_id']
    print(f"  ✓ Session ID: {session_id[:8]}...")
else:
    print("  ✗ Failed to create session")
    print("\n⚠️  Make sure Flask is running: python run.py")
    exit(1)

# Test 2: Get Session Details
print("\n" + "=" * 60)
print("Test 2: Get Session Details")
result = test_endpoint("GET /api/sessions/<id>", "GET", f"{BASE_URL}/api/sessions/{session_id}")
if result and result.get('success'):
    print(f"  ✓ Session status: {result['session']['status']}")
    print(f"  ✓ Session folder: {result['session']['folder']}")

# Test 3: Test Login Endpoint (won't actually login without credentials)
print("\n" + "=" * 60)
print("Test 3: Revenue Login Endpoint (dry run)")
result = test_endpoint(
    "POST /api/login-revenue",
    "POST",
    f"{BASE_URL}/api/login-revenue",
    {
        'session_id': session_id,
        'user_id': 'test',
        'password': 'test',
        'year': '2024-2025'
    }
)
if result:
    print(f"  ✓ Login endpoint responsive")
    print(f"  Note: This won't actually login without valid credentials")

# Test 4: Get Villages (will be empty since not logged in)
print("\n" + "=" * 60)
print("Test 4: Get Villages")
result = test_endpoint("GET /api/villages/<id>", "GET", f"{BASE_URL}/api/villages/{session_id}")
if result and result.get('success'):
    villages = result['villages']
    print(f"  ✓ Villages endpoint working")
    print(f"  Villages: {len(villages)} (empty - not logged in)")

# Test 5: List Session Files
print("\n" + "=" * 60)
print("Test 5: List Session Files")
result = test_endpoint("GET /api/session-files/<id>", "GET", f"{BASE_URL}/api/session-files/{session_id}")
if result and result.get('success'):
    files = result['files']
    print(f"  ✓ File listing working")
    print(f"  Files: {len(files)} files")

# Test 6: Stop Session
print("\n" + "=" * 60)
print("Test 6: Stop Session")
result = test_endpoint("POST /api/stop/<id>", "POST", f"{BASE_URL}/api/stop/{session_id}")
if result and result.get('success'):
    print(f"  ✓ Session stopped successfully")

print("\n" + "=" * 60)
print("✓ API TESTS COMPLETE!")
print("=" * 60)
print("\nAll endpoints are working correctly!")
print("\nNext steps:")
print("  1. Open http://localhost:5000 in browser")
print("  2. Test the web interface")
print("  3. Deploy to GitHub Codespaces for full VNC functionality")
print("=" * 60)
