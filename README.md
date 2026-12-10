# **Backend del proyecto formativo**

_Este respositorio albergara el backend del proyecto, se trabajara una arquitectura monolitico modular con el framework Django + DRF (Django REST Framework) más la autenticación JWT (JSON web token)_

## Configuración local

En PowerShell, activa el entorno virtual, copia `.env.example` a `.env`, ajusta las variables locales y luego migra la base de datos. `config/settings.py` carga `.env` automáticamente:

```powershell
python manage.py migrate
python manage.py runserver
```

Configura `CORS_ALLOWED_ORIGINS` para los orígenes web permitidos. El frontend usa `VITE_BACKEND_URL` para el proxy de desarrollo y `VITE_API_URL` para apuntar a un origen de API distinto en otros entornos. El acceso de usuarios es local por correo y contraseña; no requiere OAuth. No guardes secretos reales en el repositorio.
