@echo off
rem Despliega la aplicacion en Cloudflare con doble clic. Necesita Docker Desktop iniciado y
rem el archivo .env.cloudflare completo. Se puede repetir las veces que haga falta.
cd /d "%~dp0"

if not exist ".env.cloudflare" (
  echo Falta el archivo .env.cloudflare. Copia deploy\cloudflare\.env.cloudflare.example y completalo.
  pause
  exit /b 1
)
for %%V in (CLOUDFLARE_API_TOKEN CLOUDFLARE_ACCOUNT_ID S3_ACCESS_KEY_ID S3_SECRET_ACCESS_KEY) do (
  findstr /R /C:"^%%V=..*" ".env.cloudflare" >nul
  if errorlevel 1 (
    echo Falta completar %%V en .env.cloudflare.
    pause
    exit /b 1
  )
)

echo.
echo == 1/3 Secretos propios
docker compose -f docker-compose.dev.yml -f deploy/cloudflare/compose.yml run --rm --build cf sh deploy/cloudflare/secrets.sh
if errorlevel 1 (
  echo Fallo el paso 1. Revisa que Docker Desktop este iniciado.
  pause
  exit /b 1
)

echo.
echo == 2/3 Esquema de la base de datos
docker compose -f docker-compose.dev.yml run --rm --no-deps -v "%CD%\deploy\cloudflare\out:/out" backend sh -c ". /out/secrets.env && ADMIN_PASSWORD=$ADMIN_PASSWORD python scripts/export_d1_schema.py /out/schema.sql"
if errorlevel 1 (
  echo Fallo el paso 2.
  pause
  exit /b 1
)

echo.
echo == 3/3 Subiendo a Cloudflare (tarda varios minutos)
docker compose -f docker-compose.dev.yml -f deploy/cloudflare/compose.yml run --rm cf sh deploy/cloudflare/deploy.sh
if errorlevel 1 (
  echo Fallo el paso 3. Copia el mensaje de error de arriba y mandamelo; no incluyas tus claves.
  pause
  exit /b 1
)

echo.
echo Listo. Usuario: admin. La contrasena esta en deploy\cloudflare\out\secrets.env (ADMIN_PASSWORD).
pause
