# 📱 Flutter Integration Guide

## Backend API Endpoints for Flutter

### Base URL
```
http://<your-backend-ip>:8000
```

**Important**: Change `127.0.0.1` to your actual backend IP if running on a different machine. For local testing on Android emulator:
```
http://10.0.2.2:8000  # Android emulator special IP for host machine
```

---

## Authentication

### Firebase ID Token
All requests to the backend require a **Firebase ID Token** in the `Authorization` header:

```dart
const headers = {
  'Content-Type': 'application/json',
  'Authorization': 'Bearer <firebase_id_token>',
};
```

The Flutter app uses `FirebaseAuth` to get the ID token automatically.

---

## API Endpoints

### 1. Create Report
**POST** `/reports/`

Request Body:
```json
{
  "title": "Weapon detected near entrance",
  "body": "AK-47 spotted by security camera 3",
  "weapon_type": "AK-47",
  "latitude": -12.0464,
  "longitude": -77.0428,
  "photo_url": null,
  "status": "PENDING"
}
```

Response:
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "Weapon detected near entrance",
  "body": "AK-47 spotted by security camera 3",
  "weapon_type": "AK-47",
  "latitude": -12.0464,
  "longitude": -77.0428,
  "photo_url": null,
  "status": "PENDING",
  "created_at": "2025-11-13T15:54:23.491196"
}
```

---

### 2. Get All Reports
**GET** `/reports/`

Response:
```json
[
  {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "title": "Weapon detected",
    "weapon_type": "AK-47",
    "status": "PENDING",
    "created_at": "2025-11-13T15:54:23.491196"
  }
]
```

---

### 3. Get Single Report
**GET** `/reports/{report_id}`

Response:
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "Weapon detected",
  "body": "Full description",
  "weapon_type": "AK-47",
  "latitude": -12.0464,
  "longitude": -77.0428,
  "status": "PENDING",
  "created_at": "2025-11-13T15:54:23.491196"
}
```

---

### 4. Update Report
**PUT** `/reports/{report_id}`

Request Body:
```json
{
  "title": "Updated title",
  "body": "Updated description",
  "weapon_type": "MP5",
  "latitude": -12.0464,
  "longitude": -77.0428,
  "status": "RESOLVED"
}
```

---

### 5. Delete Report
**DELETE** `/reports/{report_id}`

Response: `204 No Content` or `200 OK`

---

## Push Notifications (FCM)

### Subscribe to Alerts Topic
Add this to your Flutter app when user logs in:

```dart
import 'package:firebase_messaging/firebase_messaging.dart';

void _subscribeToAlerts() {
  FirebaseMessaging.instance.subscribeToTopic('alerts');
  print('✅ Subscribed to alerts topic');
}
```

### Handle Incoming Messages
```dart
void _setupFirebaseMessaging() {
  FirebaseMessaging.onMessage.listen((RemoteMessage message) {
    print('📬 New notification: ${message.notification?.title}');
    print('Body: ${message.notification?.body}');
    
    // Show notification in UI or snackbar
  });
}
```

---

## Flutter Code Examples

### 1. Create a Report
```dart
final apiService = ApiService();

final result = await apiService.createReport(
  title: 'Weapon detected',
  body: 'AK-47 near building entrance',
  weaponType: 'AK-47',
  latitude: -12.0464,
  longitude: -77.0428,
  photoUrl: null,
);

if (result != null) {
  print('✅ Report created: ${result['id']}');
} else {
  print('❌ Failed to create report');
}
```

### 2. Get All Reports
```dart
final reports = await apiService.getReports();

if (reports != null) {
  for (var report in reports) {
    print('Report: ${report['title']} - ${report['weapon_type']}');
  }
} else {
  print('❌ Failed to fetch reports');
}
```

### 3. Update Report Status
```dart
final updated = await apiService.updateReport(
  reportId: 'report-uuid',
  title: 'Weapon detected',
  body: 'Description',
  weaponType: 'AK-47',
  latitude: -12.0464,
  longitude: -77.0428,
  status: 'RESOLVED',
);

if (updated != null) {
  print('✅ Report updated');
}
```

### 4. Handle GPS Permissions (Android & iOS)
Add to `android/app/src/main/AndroidManifest.xml`:
```xml
<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />
<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />
<uses-permission android:name="android.permission.CAMERA" />
```

Add to `ios/Runner/Info.plist`:
```xml
<key>NSLocationWhenInUseUsageDescription</key>
<string>This app needs your location to create accurate weapon detection reports</string>
<key>NSCameraUsageDescription</key>
<string>This app needs camera access to capture evidence photos</string>
```

---

## Troubleshooting

### 1. Connection Refused
- **Check**: Backend is running on port 8000
- **Check**: Firewall isn't blocking port 8000
- **For Android emulator**: Use `10.0.2.2:8000` instead of `127.0.0.1:8000`

### 2. Firebase Token Invalid
- **Check**: User is logged in via Firebase
- **Check**: `.env` file has valid `FIREBASE_SERVICE_ACCOUNT` path
- **Solution**: Re-login to refresh token

### 3. Permissions Denied
- **GPS**: Grant location permission in app settings
- **Camera**: Grant camera permission in app settings

### 4. Notifications Not Arriving
- **Check**: Device is subscribed to `alerts` topic
- **Check**: Firebase Messaging is configured in backend
- **Check**: Backend has valid service account JSON

---

## Next Steps

1. ✅ Update `http://127.0.0.1:8000` to your actual backend URL in `api_service.dart`
2. ✅ Run `flutter pub get` to install dependencies
3. ✅ Configure Firebase for Flutter (already done in `firebase_options.dart`)
4. ✅ Grant camera/location permissions in Android/iOS settings
5. ✅ Test creating a report from Flutter app
6. ✅ Verify report appears in backend database

---

## Backend Status Check

To verify backend is running:
```bash
curl http://<your-backend-ip>:8000/reports/
```

Should return an empty array `[]` if no reports exist yet.
