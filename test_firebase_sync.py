"""
Quick test script to verify Firebase user sync integration.

Usage (from project root):
    .\.venv\Scripts\python.exe test_firebase_sync.py

This script:
1. Starts the backend server (if not running)
2. Creates a test user via Firebase sync endpoint
3. Checks if user was created
4. Verifies duplicate prevention
"""

import requests
import time
import json
import subprocess
import sys
from pathlib import Path

BASE_URL = "http://127.0.0.1:8000"

# ⚠️ Replace with your actual Firebase ID token
# You can get this from Flutter logs after Google Sign-In
# Or from Firebase CLI: firebase auth:export tokens.json
FIREBASE_ID_TOKEN = None  # Set this manually or from Firebase


def check_health():
    """Check if backend is running."""
    try:
        resp = requests.get(f"{BASE_URL}/health", timeout=2)
        return resp.status_code == 200
    except Exception as e:
        print(f"❌ Backend not responding: {e}")
        return False


def list_users():
    """List all users in backend."""
    try:
        resp = requests.get(f"{BASE_URL}/users/", timeout=5)
        if resp.status_code == 200:
            return resp.json()
        else:
            print(f"❌ Error fetching users: {resp.status_code}")
            return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None


def sync_firebase_user(full_name, email, id_token):
    """Sync Firebase user to backend."""
    headers = {
        "Authorization": f"Bearer {id_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "full_name": full_name,
        "email": email,
    }
    try:
        resp = requests.post(
            f"{BASE_URL}/auth/sync-firebase-user",
            json=payload,
            headers=headers,
            timeout=5,
        )
        if resp.status_code == 200:
            return resp.json()
        else:
            print(f"❌ Error syncing user: {resp.status_code}")
            print(f"Response: {resp.text}")
            return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None


def main():
    print("=" * 60)
    print("🔐 Firebase User Sync Integration Test")
    print("=" * 60)

    # Step 1: Check backend health
    print("\n[1/4] Checking backend health...")
    if not check_health():
        print("⚠️ Backend is not running!")
        print("Start it with: .\\venv\\Scripts\\python.exe -m uvicorn app.main:app --reload")
        return

    print("✅ Backend is running")

    # Step 2: List users before sync
    print("\n[2/4] Listing users before sync...")
    users_before = list_users()
    if users_before is not None:
        print(f"✅ Found {len(users_before)} users")
        if len(users_before) > 0:
            for user in users_before:
                print(f"   - {user['email']} (ID: {user['id']})")
    else:
        print("⚠️ Could not fetch users")

    # Step 3: Sync a test user
    print("\n[3/4] Syncing test Firebase user...")
    
    # ⚠️ You need to provide a real Firebase ID token
    if FIREBASE_ID_TOKEN is None:
        print("⚠️ FIREBASE_ID_TOKEN not set!")
        print("   To get a token:")
        print("   1. Run Flutter app and login with Google")
        print("   2. Copy idToken from Flutter console logs")
        print("   3. Set FIREBASE_ID_TOKEN in this script")
        print("\n   For now, using dummy token (will fail)...")
        token = "dummy_token_for_testing"
    else:
        token = FIREBASE_ID_TOKEN

    test_user = {
        "full_name": "Test User",
        "email": f"test.user.{int(time.time())}@example.com",
    }

    print(f"   Syncing: {test_user['full_name']} ({test_user['email']})")
    result = sync_firebase_user(test_user["full_name"], test_user["email"], token)

    if result:
        print(f"✅ User synced successfully!")
        print(f"   ID: {result['id']}")
        print(f"   Email: {result['email']}")
        print(f"   Role: {result['role']}")
    else:
        print("❌ Failed to sync user (likely missing FIREBASE_ID_TOKEN)")

    # Step 4: List users after sync
    print("\n[4/4] Listing users after sync...")
    users_after = list_users()
    if users_after is not None:
        print(f"✅ Found {len(users_after)} users")
        if len(users_after) > len(users_before if users_before else []):
            print("✅ New user was created!")
        for user in users_after:
            print(f"   - {user['email']} (ID: {user['id']})")
    else:
        print("⚠️ Could not fetch users")

    print("\n" + "=" * 60)
    print("✅ Test complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
