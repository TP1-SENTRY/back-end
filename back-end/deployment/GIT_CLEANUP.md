GIT Cleanup y reducción de peso para deploy en Railway

Objetivo: eliminar archivos grandes del repo (weights, datasets, virtualenv, uploads) para que el push sea ligero y el build en Railway no envíe contexto enorme.

1) Añadimos .gitignore y .dockerignore (ya están en el repo). Confirma que incluyen:
   - virtualenv: .venv, venv, env
   - weights, models, runs, checkpoints
   - datasets, data, raw_data
   - uploads/

2) Quitar archivos grandes del índice (sin borrar localmente)

PowerShell (ejecutar desde `back-end/`):

```powershell
# Ver archivos actuales pesados (opcional)
git rev-list --objects --all | \
  ForEach-Object { git cat-file -s $_.Split(' ')[0]; $_ } | \
  Sort-Object -Descending | Select-Object -First 20

# Quitar carpetas grandes del index (no las borra del disco)
git rm -r --cached uploads || echo "uploads not in index"
git rm -r --cached weights || echo "weights not in index"
git rm -r --cached models || echo "models not in index"
git rm -r --cached .venv || echo ".venv not in index"

# Añadir .gitignore/.dockerignore
git add .gitignore .dockerignore

# Commit y push (normal)
git commit -m "Remove large artifacts from index, add .gitignore and .dockerignore"
git push origin main
```

3) Si los archivos grandes ya están en el historial (p. ej. commits previos), hay que limpiar el historial. Opciones:

Opción A — BFG Repo-Cleaner (fácil, requiere Java):

```powershell
# Instala BFG (descarga jar desde https://rtyley.github.io/bfg-repo-cleaner/)
# Ejemplo: eliminar todos los archivos *.pt y la carpeta weights
java -jar bfg.jar --delete-files "*.pt" --delete-folders weights

# Luego:
git reflog expire --expire=now --all
git gc --prune=now --aggressive
# Forzar push (¡esto reescribe historial! todos los colaboradores deben clonar de nuevo)
git push --force
```

Opción B — git filter-repo (recomendado si disponible):

```powershell
# Instalar git-filter-repo (no viene por defecto en Windows)
# https://github.com/newren/git-filter-repo

# Ejemplo: eliminar carpeta weights
git filter-repo --path weights --invert-paths

# Luego forzar push
git push --force
```

Advertencia: reescribir historial obliga a todos los colaboradores a clonar de nuevo (o coordinar reset), y no se debe usar en repos públicos con muchos colaboradores sin plan.

4) Comprobar tamaño del repo

```powershell
git count-objects -vH
```

5) Opcional: usar Git LFS para archivos grandes que quieras versionar

```powershell
# Instalar git-lfs
git lfs install
# Track archivos
git lfs track "*.pt"
# Añadir .gitattributes al commit
git add .gitattributes
```

Pero para este proyecto recomiendo NO versionar pesos en Git; mejor almacenarlos en S3/Cloud storage o descargar en runtime.

6) Importante para Railway

- Railway construye la imagen usando el contexto del repo. Si .dockerignore excluye pesos/caches, el contexto será más pequeño.
- Asegúrate de que `COPY . /app` en Dockerfile no incluya carpetas grandes gracias a `.dockerignore`.

7) Después de limpiar y push:

- Ve a Railway y redeploy. El build será mucho más rápido y el push a registry no fallará por tamaño de contexto.

Si quieres, yo puedo:
- Generar los comandos exactos para los paths que quieres eliminar.  
- Ejecutar (guiarte) paso a paso mientras los ejecutas en tu máquina.

¿Quieres que prepare y ejecute los comandos para quitar `weights/` y `uploads/` del índice y hacer commit/push?