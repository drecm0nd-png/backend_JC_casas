# **Backend del proyecto formativo**

_Este respositorio albergara el backend del proyecto, se trabajara una arquitectura monolitico modular con el framework Django + DRF (Django REST Framework) más la autenticación JWT (JSON web token)_

## Configuración local

En PowerShell, activa el entorno virtual, define los secretos/configuración requeridos y luego migra la base de datos:

```powershell
$env:DJANGO_SECRET_KEY = python -c "import secrets; print(secrets.token_urlsafe(50))"
$env:JWT_ACCESS_TTL_SECONDS = Read-Host "Duración access en segundos"
$env:JWT_REFRESH_TTL_SECONDS = Read-Host "Duración refresh en segundos (mayor que access)"
python manage.py migrate
python manage.py runserver
```

El proyecto no carga `.env` automáticamente. Configura estas variables en el entorno de ejecución; no guardes secretos en el repositorio. Antes de desplegar, define los TTL según la política de sesión del entorno.
