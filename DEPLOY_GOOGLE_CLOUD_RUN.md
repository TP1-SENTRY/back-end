# Desplegar Backend Sentry en Google Cloud Run (GRATIS)

Google Cloud Run ofrece **2 millones de requests/mes GRATIS** sin tarjeta de crédito requerida (aunque es recomendable registrar una para mayor continuidad).

## 🚀 Flujo rápido (5 minutos)

```bash
# 1. Instala Google Cloud CLI
# https://cloud.google.com/sdk/docs/install

# 2. Login y setup
gcloud auth login
gcloud config set project TU_PROJECT_ID

# 3. Deploy (desde la carpeta back-end)
export PROJECT_ID=tu-proyecto-google-cloud
export DATABASE_URL=postgresql://user:pass@host:5432/db
./deploy_gcp.sh
```

---

## 📋 Paso 1: Crear cuenta Google Cloud (gratis)

1. Ve a **console.cloud.google.com**
2. Regístrate con tu cuenta Google (sin tarjeta al inicio)
3. Crea un nuevo proyecto:
   - Click **"Select a project"** → **"New Project"**
   - Nombre: `sentry-thesis`
   - Click **"Create"**
4. Copia el **Project ID** (lo necesitarás)

---

## 🗄️ Paso 2: Crear base de datos PostgreSQL

Para Cloud Run necesitas una BD persistente. Opciones:

### Opción A: Railway.app (RECOMENDADO - más fácil)

Railway da **PostgreSQL gratis** con $5/mes de crédito:

1. Ve a **railway.app** → Sign up con GitHub
2. Click **"Create"** → **"Database"** → **"PostgreSQL"**
3. Click en el servicio PostgreSQL
4. Pestaña **"Connect"** → copia el **Database URL** (es tu `DATABASE_URL`)

### Opción B: Google Cloud SQL (alternativa)

1. En Google Cloud Console → **Cloud SQL**
2. **"Create Instance"** → PostgreSQL
3. Nombre: `sentry-db`
4. Machine type: **db-f1-micro** (gratis en Free Tier)
5. Root password: genera una segura
6. **Create**
7. Obtén el **Connection name** y crea el user/password
8. Construye el `DATABASE_URL`: `postgresql://user:pass@CLOUD_SQL_PROXY_IP:5432/db`

---

## 🔧 Paso 3: Instala Google Cloud CLI en Windows

```powershell
# Opción A: Descargar MSI
# https://cloud.google.com/sdk/docs/install-sdk#windows

# Opción B: Si tienes Chocolatey
choco install google-cloud-sdk -y

# Verifica que funciona
gcloud --version
```

Reinicia PowerShell después de instalar.

---

## 🔐 Paso 4: Configura Google Cloud CLI

```bash
# Login
gcloud auth login
# Te abrirá el navegador para autorizar

# Configura el proyecto
gcloud config set project tu-proyecto-id-aqui
# Reemplaza con tu Project ID de Google Cloud

# Habilita Cloud Run API
gcloud services enable run.googleapis.com
```

---

## 📤 Paso 5: Deploy en Cloud Run

Desde la carpeta `back-end/`:

```bash
# Opción A: Usar el script (automático)
export PROJECT_ID=tu-proyecto-id-aqui
export DATABASE_URL=postgresql://user:pass@host:5432/db
./deploy_gcp.sh

# Opción B: Manual (más control)
gcloud run deploy sentry-backend \
  --source . \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars DATABASE_URL=postgresql://user:pass@host:5432/db,ENV=production
```

Si todo va bien, verás:
```
Service [sentry-backend] revision [sentry-backend-00001] deployed successfully.
Service URL: https://sentry-backend-xxxxx.run.app
```

Guarda esa **URL** — es tu backend en la nube 🎉

---

## 🔌 Paso 6: Configurar Flutter para usar el backend

En `Sentry_mobile/lib/config/api_config.dart`:

```dart
static const String prodUrl = 'https://sentry-backend-xxxxx.run.app';
```

Reemplaza `xxxxx` con tu URL de Cloud Run.

---

## ✅ Verificar que funciona

Prueba el health check:

```bash
curl https://sentry-backend-xxxxx.run.app/health
# Debería devolver: {"status":"ok","app":"sentry-backend","env":"production"}
```

---

## 📊 Costos y límites (Free Tier)

| Recurso | Limite Gratis | Después |
|---------|--------------|---------|
| Requests | 2M/mes | $0.40 por 1M |
| vCPU time | 180,000 vCPU-seg/mes | $0.0000247/vCPU-seg |
| Memoria | 360,000 GB-seg/mes | $0.0000050/GB-seg |
| Almacenamiento | Incluido (efímero) | N/A |

Con 2M requests/mes y 512MB de RAM, **nunca pagarás nada para una tesis** 🎉

---

## 🔄 Actualizar el backend (después de cambios)

Cada vez que hagas cambios en el código:

```bash
# Desde la carpeta back-end/
git add .
git commit -m "Update backend"
git push origin main

# Cloud Run se redespliega automáticamente si lo configuraste con GitHub
# O manualmente:
./deploy_gcp.sh
```

---

## 🗑️ Eliminar servicio (si no lo quieres más)

```bash
gcloud run services delete sentry-backend --region us-central1
```

---

## 🐛 Solución de problemas

### "Error: Cloud Run API is not enabled"
```bash
gcloud services enable run.googleapis.com
```

### "Error: No project ID set"
```bash
gcloud config set project tu-proyecto-id-aqui
```

### "Timeout en requests"
- Aumenta el timeout en `app.yaml`: `timeout: 3600`
- Redeploy: `./deploy_gcp.sh`

### "Database connection refused"
- Verifica que la BD esté corriendo (Railway/Cloud SQL)
- Verifica que `DATABASE_URL` sea correcto
- Redeploy con la URL correcta

---

## 📚 Referencias

- Google Cloud Run docs: https://cloud.google.com/run/docs
- Railway.app docs: https://docs.railway.app/
- FastAPI + Cloud Run: https://cloud.google.com/run/docs/quickstarts/build-and-deploy/python
