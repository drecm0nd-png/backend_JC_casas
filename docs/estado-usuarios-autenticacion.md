# Estado del módulo de usuarios y autenticación

Actualizado: 2026-12-09. Documento de continuidad junto con `AGENTS.md` y `integracion-frontend.md`.

## Implementado

- Cuentas locales por correo y contraseña. Google OAuth queda fuera del alcance por decisión del usuario.
- Registro público crea cuentas con rol `cliente` y requiere nombres, apellidos, correo, contraseña y teléfono.
- Nombres y apellidos se almacenan por separado; las respuestas incluyen `nombre` completo. El teléfono se almacena en una columna de 10 dígitos nacionales.
- Login, access/refresh JWT, refresh rotativo, revocación de refresh en logout, consulta de usuario actual, edición de perfil, cambio de correo/contraseña y preferencias tienen implementación backend. Consultar las rutas actuales en `integracion-frontend.md` y `api.md` antes de modificarlas.
- Hay restricciones para contraseñas nuevas, errores genéricos de credenciales y throttling para registro/login.
- Registro no inicia sesión: el frontend crea la cuenta y redirige a login para validar las credenciales.

## Estado integrado en frontend

- `AuthProvider` mantiene los JWT en `sessionStorage`, restaura la sesión y consulta `/usuarios/me`.
- Login y registro usan el backend. El formulario de registro separa nombres/apellidos y muestra el teléfono como tres grupos `3 / 3 / 4`, enviando los 10 dígitos concatenados.
- El desplegable del perfil solo ofrece `Ver perfil`, muestra nombre y correo de la cuenta autenticada y navega a `/perfil`.
- La vista `/perfil` muestra nombre, correo, teléfono y rol del usuario autenticado.
- El cierre de sesión del encabezado usa el backend; el cierre de sesión del modal dentro del perfil todavía no llama al logout real.

## Trabajo pendiente

1. Confirmar el estado de esquema de la base local: `python manage.py showmigrations usuarios`; aplicar solo las migraciones pendientes con `python manage.py migrate`.
2. Conectar el formulario de edición del perfil a `PATCH /usuarios/me` y refrescar el usuario en el contexto tras guardar. Actualmente la edición puede quedar solo en estado/localStorage.
3. Conectar el cambio de correo a `PATCH /usuarios/me/email`, incluyendo contraseña actual, correo duplicado y errores de validación.
4. Conectar el cambio de contraseña a `POST /usuarios/me/password` y definir qué ocurre con las sesiones/tokens vigentes tras el cambio.
5. Persistir preferencias mediante `GET/PATCH /usuarios/me/preferencias` en vez de solo localStorage.
6. Hacer que el modal de cierre de sesión del perfil invoque `logout()` del contexto.
7. Implementar recuperación de contraseña de extremo a extremo: solicitud, token de un solo uso, expiración, entrega por correo, límites y cambio seguro de clave. Aún no existe en backend ni frontend.
8. Comprobar con la base y el frontend: registro, obligación de iniciar sesión después del registro, login correcto/incorrecto, throttling, restauración/rotación de refresh, logout/revocación, consulta/edición de perfil y permisos de rol.
9. Definir si foto/banner, 2FA, administración de sesiones, eliminación de cuenta y administración de usuarios son alcance futuro. No ofrecerlos como acciones persistidas mientras sigan simulados o sin endpoint.

## Restricciones de producto y seguridad

- Nunca aceptar `roles` del registro público ni permitir que un cliente se eleve a administrador.
- No guardar contraseñas en el navegador ni registrar tokens/secretos. Mantener credenciales en `.env` local.
- No reintroducir Google OAuth, botones, variables, campos o credenciales sin solicitud explícita del usuario.
