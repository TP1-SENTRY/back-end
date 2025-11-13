# 🔐 Firebase User Sync Integration

## How It Works

1. **User logs in with Google** (Flutter app)
   - Firebase generates ID token automatically
   
2. **Backend verifies ID token**
   - Dependency `get_current_user_from_firebase` validates the token
   
3. **Backend syncs user data**
   - Endpoint `POST /auth/sync-firebase-user` receives: `full_name`, `email`
   - Checks if user exists by `email`
   - If **new**: creates user record (default role: SECURITY)
   - If **exists**: returns existing user (no modification)
   
4. **Flutter receives user data**
   - `api_service.syncFirebaseUser()` called automatically after Google Sign-In
   - Stores user info in Firebase (if needed) or local state

---

## Endpoints

### POST /auth/sync-firebase-user
**Sync Firebase user to backend (auto-create if not exists)**

**Headers:**
```
Authorization: Bearer <firebase_id_token>
Content-Type: application/json
```

**Body:**
```json
{
  "full_name": "Julio Elsner",
  "email": "julielsner@gmail.com"
}
```

**Response (200 Created):**
```json
{
  "id": 1,
  "email": "julielsner@gmail.com",
  "full_name": "Julio Elsner",
  "role": "SECURITY",
  "created_at": "2025-11-13T16:00:00"
}
```

**Notes:**
- If user already exists with that email: returns existing user unchanged
- User ID auto-increments starting from 1
- Default role is `SECURITY` (can be changed later via admin)
- Password field is empty (uses Firebase authentication only)

---

### GET /auth/current-user
**Get current user data from backend**

**Headers:**
```
Authorization: Bearer <firebase_id_token>
Content-Type: application/json
```

**Response (200 OK):**
```json
{
  "id": 1,
  "email": "julielsner@gmail.com",
  "full_name": "Julio Elsner",
  "role": "SECURITY",
  "created_at": "2025-11-13T16:00:00"
}
```

**Error (404 Not Found):**
```json
{
  "detail": "User not found. Please sync first."
}
```

---

## Flutter Implementation

### In `auth_service.dart`:
After successful Google Sign-In, the app automatically calls:

```dart
final syncResult = await _apiService.syncFirebaseUser(
  fullName: firebaseUser.displayName ?? 'Unknown',
  email: firebaseUser.email ?? '',
);
```

This ensures:
- ✅ New users are created in backend
- ✅ Existing users can log in again
- ✅ User info is always synchronized

---

## Testing Flow

### 1. Backend Check
Verify backend is running:
```bash
curl http://127.0.0.1:8000/health
# Should return: {"status": "ok"}
```

### 2. List Users Before Login
```bash
curl http://127.0.0.1:8000/users/
# Should return: [] (empty)
```

### 3. Login with Flutter
- Open app
- Tap "Sign in with Google"
- Select account (e.g., julielsner@gmail.com)

### 4. Check Backend Users After Login
```bash
curl http://127.0.0.1:8000/users/
# Should now return:
# [
#   {
#     "id": 1,
#     "email": "julielsner@gmail.com",
#     "full_name": "Julio Elsner",
#     "role": "SECURITY",
#     ...
#   }
# ]
```

### 5. Login Again (Same Account)
- Sign out from app
- Sign in with same Google account
- ✅ Should use existing user (id: 1) — not create duplicate

### 6. Get Current User
```bash
# Need Firebase ID token first (from Flutter logs or Firebase CLI)
curl -H "Authorization: Bearer <id_token>" \
  http://127.0.0.1:8000/auth/current-user
# Returns user data
```

---

## Troubleshooting

### Issue: "Email mismatch with Firebase token"
- **Cause**: Email in request doesn't match Firebase token
- **Solution**: Ensure `syncFirebaseUser()` uses correct email from Firebase user

### Issue: "No email in Firebase token"
- **Cause**: Firebase user not properly authenticated
- **Solution**: Re-login with Google

### Issue: "Could not verify Firebase token"
- **Cause**: `FIREBASE_SERVICE_ACCOUNT` not set or invalid
- **Solution**: 
  1. Download Firebase service account JSON
  2. Place in `./secrets/firebase-sa.json`
  3. Set `.env`: `FIREBASE_SERVICE_ACCOUNT=./secrets/firebase-sa.json`
  4. Restart backend

### Issue: CORS error in Flutter
- **Cause**: Backend doesn't allow Flutter origin
- **Solution**: Backend already has `allow_origins=["*"]` — should work

---

## Database Schema

Users table after first login:
```sql
CREATE TABLE users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  email VARCHAR NOT NULL UNIQUE,
  full_name VARCHAR NOT NULL,
  role VARCHAR DEFAULT 'SECURITY',
  phone_number VARCHAR,
  location VARCHAR,
  notifications_enabled BOOLEAN DEFAULT True,
  profile_image_url VARCHAR,
  created_at DATETIME,
  updated_at DATETIME
);
```

---

## Summary

✅ **One-click Google login**
✅ **Auto user creation in backend**
✅ **Duplicate prevention** (by email)
✅ **Firebase token verification**
✅ **No password needed** (uses Firebase)

Next: Create reports with authenticated user!
