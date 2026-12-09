# Integracion del frontend con usuarios

## Configuracion local

- Copiar `.env.example` a `.env` en backend y frontend, y reemplazar los valores de ejemplo localmente.
- El backend carga `CORS_ALLOWED_ORIGINS` como una lista separada por comas. En desarrollo permite los dos origenes habituales de Vite.
- Vite reenvia `/api` a `VITE_BACKEND_URL` (por defecto `http://127.0.0.1:8000`). `VITE_API_URL` queda vacia en desarrollo para usar ese proxy; en otro entorno puede ser el origen base de la API, sin `/api/v1`.
- Configurar el mismo OAuth Client ID en `GOOGLE_CLIENT_ID` y `VITE_GOOGLE_CLIENT_ID`, y autorizar el origen web en Google.

## Rutas de usuario implementadas

Todas las rutas protegidas requieren `Authorization: Bearer <access>`. Los errores siguen el formato `{ "error": { "code", "message", "details" } }`.

| Metodo | Ruta | Contrato |
|---|---|---|
| POST | `/api/v1/usuarios/registro` | `nombre`, `email`, `password`, `telefono?`; crea un cliente y devuelve perfil sin tokens. |
| GET | `/api/v1/usuarios/me` | Devuelve `id`, `nombre`, `email`, `telefono`, `roles`, `activo`, `tiene_contrasena`. |
| PATCH | `/api/v1/usuarios/me` | Actualiza `nombre?` y `telefono?`. |
| PATCH | `/api/v1/usuarios/me/email` | Requiere `email` y `password_actual`; devuelve el perfil actualizado. |
| POST | `/api/v1/usuarios/me/password` | Requiere `password_actual` y `password_nueva`; responde `204`. |
| GET/PATCH | `/api/v1/usuarios/me/preferencias` | Persiste preferencias del usuario; PATCH acepta campos parciales. |

Las preferencias son `idioma` (`es`, `en`), `moneda` (`COP`, `USD`), `formato_hora` (`12`, `24`), `pantalla_inicio` (`dashboard`, `pedidos`, `cocina`), `alertas_pedidos`, `sonido_pedidos`, `avisos_cancelacion`, `avisos_reservas`, `avisos_inventario_bajo` y `reporte_semanal`.

## Sesion y funciones pendientes

El frontend conserva access y refresh en `sessionStorage`. Al recargar rota el refresh y obtiene el perfil actual. Logout revoca el refresh en backend y limpia la sesion local.

Google Identity Services entrega un ID token que se envia como `credential` a `/api/v1/autenticacion/google`; el backend emite sus propios JWT. Las cuentas Google sin contrasena local no pueden cambiar correo ni cambiar contrasena con las rutas actuales.

Foto/banner, recuperacion de contrasena, 2FA, administracion de sesiones y eliminacion de cuenta no estan implementados en backend; la interfaz informa que no estan disponibles. Los endpoints de administracion de usuarios que aparecen en `docs/api.md` siguen siendo contratos pendientes.
