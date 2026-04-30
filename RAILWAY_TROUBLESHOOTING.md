# Deploy en Railway: Solución de problemas

## ❌ Error: Image too large / Publishing failed

**Problema:** La imagen Docker es demasiado grande (~8-10 GB) porque ultralytics incluye PyTorch completo + dependencias pesadas.

**Solución:** Actualicé el `Dockerfile` con multi-stage build que reduce a ~1-2 GB.

### Pasos para redeploy:

#### 1️⃣ Actualiza el Dockerfile
```bash
cd back-end

# Ya está actualizado. Si no:
# git pull origin main
```

#### 2️⃣ Push a GitHub
```powershell
git add Dockerfile
git commit -m "Optimize Dockerfile: multi-stage build, reduce size to 1-2GB"
git push origin main
```

#### 3️⃣ Redeploy en Railway

**Opción A: Automático (recomendado)**
- Ve a railway.app → tu proyecto → servicio backend
- Pestaña **"Deployments"**
- Click en el punto de los 3 puntos (⋯) en el último deployment
- **"Retry Deployment"** o **"Redeploy"**

**Opción B: Forzar rebuild desde GitHub**
- En Railway: **"Deployment"** → **"Redeploy"**
- Va a hacer git pull y rebuild automáticamente

#### 4️⃣ Monitorea los logs
```bash
# En Railway, abre la pestaña "Logs" del servicio
# Deberías ver:
# - "Building Docker image"
# - Despues: "Pushing to registry"
# - Si todo OK: "Deployment succeeded" (verde)
```

### ⏱️ Tiempo esperado
- Build: ~3-5 min (primer build)
- Push a registry: ~1-2 min (imagen más pequeña ahora)
- **Total: ~5-8 min**

---

## ✅ Verificar que funciona después del redeploy

Una vez que Railway muestre "SUCCESS":

```powershell
# Obtén la URL de Railway
$RAILWAY_URL = "https://sentry-backend-xxx.up.railway.app"

# Test health
Invoke-WebRequest -Uri "$RAILWAY_URL/health"

# Espera a que devuelva:
# {"status":"ok","app":"sentry-backend","env":"production"}
```

---

## 📋 Cambios en el Dockerfile optimizado

| Antes | Después | Reducción |
|-------|---------|-----------|
| ~8-10 GB | ~1-2 GB | 80-90% |
| Build: `pip install` en runtime | Build: wheels en builder stage | Más rápido |
| Incluye build tools | Solo runtime deps | Más limpio |
| Sin Gunicorn | Con Gunicorn (4 workers) | Mejor rendimiento |

---

## Si sigue fallando:

1. **Verifica PostgreSQL está corriendo en Railway**
   - En Railway, deberías ver 2 servicios: backend + postgres
   - Ambos deben estar en verde (running)

2. **Revisa DATABASE_URL**
   - Railway → servicio backend → "Variables"
   - Verifica que `DATABASE_URL` esté presente y bien formada

3. **Aumenta timeout**
   - Primera vez puede tardar por inicializar BD
   - En app.yaml: `timeout: 3600` (ya está en el código)

4. **Revisa logs de errores**
   - Railway → "Logs" → busca "error" o "exception"
   - Copia cualquier error aquí para debuggear

---

**Próximo paso:** Una vez que el health check devuelve OK, actualiza Flutter y prueba 🚀
