# Sentry - Weapon Detection Backend (FastAPI)

This repository contains a starter backend for Sentry, a weapon-detection system. It uses FastAPI, SQLAlchemy and Pydantic v2 with a Domain/Infrastructure structure.

## Quick start

#### First to authorize scripts on terminal run: 
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

1. Create a virtual environment and activate it (Windows PowerShell):

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Run the app with uvicorn:

```powershell
uvicorn app.main:app --reload
```

The app will create a local SQLite DB file named `sentry.db` in the root of the project.

API endpoints (examples):
- GET /health
- Users: /users/
- Reports: /reports/

Firebase / Notifications
- To enable server push notifications via Firebase Cloud Messaging (FCM):
	1. Download a Firebase service account JSON from the Firebase Console (Project Settings  Service accounts).
	2. Place the JSON file somewhere secure on the backend host (example: `./secrets/firebase-sa.json`).
	3. Set the environment variable in `.env` or your process: `FIREBASE_SERVICE_ACCOUNT=./secrets/firebase-sa.json`.
	4. Install dependencies and restart the app. The backend will use the Firebase Admin SDK to verify ID tokens and to send notifications.

Endpoints added for Notifications and real-time alerts:
- Notifications: `/notifications/` (CRUD)
- Pushes are sent to the FCM topic `alerts` when a report with a detected weapon is created. Clients should subscribe to the `alerts` topic to receive push messages.

Flutter (client) - subscribe to topic `alerts` example

If your Flutter app uses `firebase_messaging`, subscribe to the topic so devices receive notifications:

```dart
import 'package:firebase_messaging/firebase_messaging.dart';

final FirebaseMessaging messaging = FirebaseMessaging.instance;

// Request permissions on iOS
await messaging.requestPermission();

// Subscribe to topic
await messaging.subscribeToTopic('alerts');

// Handle foreground messages
FirebaseMessaging.onMessage.listen((RemoteMessage message) {
	print('Received foreground message: ${message.notification?.title}');
});
```

Notes
- This scaffold provides fully working CRUD for Users and Reports implemented with SQLAlchemy models and FastAPI routers.
- Other modules (cameras, maps, analytics) are placeholders to be implemented following the same pattern.


## Error handling while Installing dependencies

1. Delete corrupt .venv

```powershell
Remove-Item -Recurse -Force .venv
```

2. Create a new virtual environment
```powershell
python -m venv .venv
```

3. Activate virtual environment [3]
```powershell
.\.venv\Scripts\Activate.ps1
```

4. Finally install dependencies [2]
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Authors:
- **Julio Elsner DLTU** y **Sandro FourFive(45) Alarcón Rondón**
- **Elio Navarrete**
- Organization: **Universidad Peruana de Ciencias Aplicadas (UPC)**
