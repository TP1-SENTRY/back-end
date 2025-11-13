# 🚀 Complete Setup Guide - Backend + Flutter in Android Studio

## Summary of Integration

✅ **Backend (FastAPI)** - Running on `http://127.0.0.1:8000`
- User authentication via Firebase
- User synchronization (auto-create/login)
- Role selection (Admin/Security)
- Reports CRUD
- Notifications
- All CORS enabled for Flutter

✅ **Flutter (Android Studio)** - Communicates dynamically with backend
- Google Sign-In with Firebase
- Auto user sync on login
- Role selection screen
- Dynamic data from backend
- Reports creation
- All data stored in SQLite backend

---

## 📋 Prerequisites

### Backend
- ✅ Python 3.12 installed
- ✅ Virtual environment (.venv) created
- ✅ Requirements installed (`pip install -r requirements.txt`)
- ✅ Firebase service account JSON (if using notifications)

### Flutter (Android Studio)
- ✅ Android Studio installed
- ✅ Flutter SDK installed (`flutter --version` should show version)
- ✅ Android emulator or physical device connected
- ✅ Project cloned from `https://github.com/TP1-SENTRY/Sentry_mobile.git` (develop branch)

---

## 🔧 Step-by-Step Setup

### Part 1: Backend Setup

#### 1.1 Navigate to backend folder
```powershell
cd "C:\Users\beren\OneDrive\Documentos\2025\Sentry_Back"
```

#### 1.2 Activate virtual environment
```powershell
.\.venv\Scripts\Activate.ps1
```

#### 1.3 Reset database (fresh schema)
```powershell
python reset_db.py
```

Expected output:
```
Resetting database...
Dropped all existing tables.
Database schema recreated successfully.
Ready! Start the server: .venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

#### 1.4 Start backend server
```powershell
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Expected output:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
```

**Keep this terminal open!** The backend must be running while testing Flutter.

---

### Part 2: Flutter Setup in Android Studio

#### 2.1 Open Flutter project in Android Studio
- File → Open
- Navigate to: `C:\Users\beren\OneDrive\Documentos\2025\Sentry_mobile`
- Click Open

#### 2.2 Get Flutter dependencies
Open terminal in Android Studio (View → Terminal) and run:
```bash
flutter pub get
```

#### 2.3 Configure API base URL

**For Android Emulator** (default):
- File: `lib/services/api_service.dart`
- Line: `static const String baseUrl = 'http://127.0.0.1:8000';`
- Change to: `static const String baseUrl = 'http://10.0.2.2:8000';`

> ⚠️ Android emulator uses `10.0.2.2` to access host machine's localhost

**For Physical Device**:
- Find your PC's local IP: Open PowerShell and run:
  ```powershell
  ipconfig | findstr "IPv4"
  ```
- Example output: `IPv4 Address. . . . . . . . . . . : 192.168.1.100`
- Update API URL: `static const String baseUrl = 'http://192.168.1.100:8000';`

#### 2.4 Start Android Emulator (if not using physical device)
- In Android Studio: Tools → Device Manager
- Click Play button on an emulator (e.g., Pixel 4)
- Wait for it to boot (~30 seconds)

#### 2.5 Run Flutter app
In Android Studio terminal:
```bash
flutter run
```

Or click the green Play button (Run → Run 'main.dart')

Expected output:
```
Running Gradle build...
✓ Built build/app/outputs/flutter-app-release.apk
Installing and launching...
I/Choreographer( 2487): Skipped 30 frames!  The application may be doing too much work on its main thread.
[...app launches on emulator/device...]
```

---

## 🔄 Complete Data Flow

### Scenario: New User Login + Create Report

```
1️⃣ User opens app on Android emulator/device
   └─ See Login screen with "Sign in with Google"

2️⃣ User taps "Sign in with Google"
   └─ Firebase opens Google account selector

3️⃣ User selects Google account (e.g., julielsner@gmail.com)
   ├─ Firebase generates ID token
   ├─ Firebase authenticates user ✅
   └─ Flutter receives User object with email, name, etc.

4️⃣ Backend: syncFirebaseUser() called automatically
   ├─ Sends: Authorization: Bearer <id_token>
   ├─ Sends: { full_name, email }
   ├─ Backend verifies token with Firebase
   ├─ Backend searches user by email
   │  ├─ ✅ New user: creates entry in DB (role = SECURITY)
   │  └─ 👤 Existing user: returns entry (no changes)
   └─ Backend returns user data

5️⃣ Flutter receives user data
   └─ Displays Role Selection screen
      - Shows: name, email
      - Buttons: "Administrator" | "Security Agent"

6️⃣ User selects role (e.g., "Administrator")
   ├─ Flutter calls: updateUserRole("ADMIN")
   ├─ Sends: Authorization: Bearer <id_token>
   ├─ Sends: { role: "ADMIN" }
   ├─ Backend updates user.role = "ADMIN" in DB
   └─ Backend returns updated user data

7️⃣ Flutter receives updated user data
   ├─ Navigates to /adminDashboard (if ADMIN)
   └─ OR navigates to /securityDashboard (if SECURITY)

8️⃣ User navigates to "Create Report"
   ├─ Taps "New Report" button
   └─ Goes to CreateReportScreen

9️⃣ User fills form + takes photo + gets GPS location
   ├─ Title: "Weapon detected near entrance"
   ├─ Description: "Person with rifle by door"
   ├─ Weapon type: "AK-47"
   ├─ Latitude: -12.0464
   ├─ Longitude: -77.0428
   └─ Photo: captured.jpg

🔟 User taps "Submit Report"
   ├─ Flutter calls: createReport(...)
   ├─ Sends: Authorization: Bearer <id_token>
   ├─ Sends: { title, body, weapon_type, latitude, longitude, ... }
   ├─ Backend creates Report in DB with status = "PENDING"
   ├─ Backend creates Notification (weapon_type, location, etc.)
   ├─ Backend sends FCM message to topic "alerts" (if configured)
   └─ Backend returns: { id: "uuid", status: "PENDING", ... }

1️⃣1️⃣ Flutter receives report data
   ├─ Shows success snackbar
   ├─ Clears form
   └─ Navigates back to Reports list

1️⃣2️⃣ Reports list refreshes dynamically
   └─ Shows new report at top: "Weapon detected near entrance • AK-47"

✅ Complete flow with **real data from backend**!
```

---

## 📊 Verify Everything Works

### Test 1: Check Backend Health
```bash
curl http://127.0.0.1:8000/health
```

Expected response:
```json
{"status": "ok", "app": "sentry-backend", "env": "development"}
```

### Test 2: Check Users Table (should be empty initially)
```bash
curl http://127.0.0.1:8000/users/
```

Expected response:
```json
[]
```

### Test 3: After login in Flutter, check Users again
```bash
curl http://127.0.0.1:8000/users/
```

Expected response:
```json
[
  {
    "id": 1,
    "email": "julielsner@gmail.com",
    "full_name": "Julio Elsner",
    "role": "SECURITY"  // or "ADMIN" depending on selection
  }
]
```

### Test 4: After creating report, check Reports
```bash
curl http://127.0.0.1:8000/reports/
```

Expected response:
```json
[
  {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "title": "Weapon detected near entrance",
    "weapon_type": "AK-47",
    "latitude": -12.0464,
    "longitude": -77.0428,
    "status": "PENDING"
  }
]
```

---

## 🐛 Troubleshooting

### Issue: "Connection refused" in Flutter
**Cause**: Backend not running or wrong IP
**Solution**:
1. Verify backend is running: `curl http://127.0.0.1:8000/health`
2. For Android emulator: use `10.0.2.2:8000` (not 127.0.0.1)
3. For physical device: use your PC's local IP (e.g., 192.168.1.100)

### Issue: "Invalid Firebase token"
**Cause**: Firebase not configured or token expired
**Solution**:
1. Verify `firebase_options.dart` is correct
2. Re-login with Google
3. Check `.env` has `FIREBASE_SERVICE_ACCOUNT` path set

### Issue: "CORS error" in Flutter console
**Cause**: Backend CORS not allowing Flutter origin
**Solution**: 
- Backend already has `allow_origins=["*"]`
- Try clearing Flutter cache: `flutter clean && flutter pub get`

### Issue: Android emulator can't reach backend
**Cause**: Using 127.0.0.1 instead of 10.0.2.2
**Solution**: Update `api_service.dart` to use `10.0.2.2:8000`

---

## 📱 App Features Working

✅ **Authentication**
- Google Sign-In
- Firebase ID token verification
- User creation in backend

✅ **User Management**
- Auto-sync on login
- Role selection (Admin/Security)
- Role update in backend

✅ **Reports**
- Create reports with location + photo
- List reports from backend
- Real-time sync

✅ **Notifications**
- Auto-create on weapon detection
- Topic subscription (FCM)
- Mark as read

✅ **Dashboard**
- Different UI for Admin vs Security
- Dynamic user data from backend
- Real-time updates

---

## 🎯 Next Steps (Optional)

1. **Enable Firebase Notifications**:
   - Place Firebase service account JSON in `./secrets/firebase-sa.json`
   - Set `.env`: `FIREBASE_SERVICE_ACCOUNT=./secrets/firebase-sa.json`
   - Restart backend

2. **Test Device Token Registration**:
   - Implement `POST /devices/` endpoint
   - Register FCM token on app startup
   - Send targeted notifications

3. **Upload Photos to Firebase Storage**:
   - Instead of sending base64, upload to Storage
   - Store URL in reports table

4. **Admin Dashboard Features**:
   - User management UI
   - Analytics views
   - Report filtering

---

## ✨ Summary

You now have:
- ✅ FastAPI backend with user/report/notification management
- ✅ Flutter app with Google Sign-In and role selection
- ✅ Real-time data sync between frontend and backend
- ✅ Complete CRUD operations
- ✅ Firebase authentication
- ✅ SQLite persistent storage

**Everything is dynamically synced!** 🚀

When you run the app in Android Studio:
- Data appears **live** from backend
- Reports created in app → stored in DB → appear in list
- User info from Firebase → synced to backend → displayed in app
- Role selection → saved in DB → determines dashboard shown

¡Listo para producción! 🎉
