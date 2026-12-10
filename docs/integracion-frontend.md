# Integración del frontend con usuarios

## Configuración local

- En el backend, copiar `.env.example` a `.env` y configurar las variables locales. No versionar ni compartir `.env`.
- `CORS_ALLOWED_ORIGINS` acepta orígenes separados por comas; en desarrollo están permitidos `http://localhost:5173` y `http://127.0.0.1:5173`.
- Vite reenvía `/api` a `VITE_BACKEND_URL` (por defecto `http://127.0.0.1:8000`). Dejar `VITE_API_URL` vacío en desarrollo. En otros entornos, definirlo como el origen base del backend, sin `/api/v1`.
- No se requiere configurar credenciales OAuth ni cuentas de Google para usuarios.

## Rutas implementadas

Todas las rutas protegidas requieren `Authorization: Bearer <access>`. Los errores siguen `{ "error": { "code", "message", "details" } }`.

| Método | Ruta | Contrato |
|---|---|---|
| POST | `/api/v1/usuarios/registro` | `nombres`, `apellidos`, `email`, `password`, `telefono`; crea un cliente y devuelve el perfil sin tokens. |
| POST | `/api/v1/autenticacion/login` | `email`, `password`; devuelve perfil y JWT access/refresh. |
| POST | `/api/v1/autenticacion/refresh` | `refresh`; rota el refresh y devuelve un nuevo par de JWT. |
| POST | `/api/v1/autenticacion/logout` | `refresh`; revoca la sesión y responde `204`. |
| GET | `/api/v1/usuarios/me` | Devuelve `id`, `nombres`, `apellidos`, `nombre` (completo), `email`, `telefono`, `roles`, `activo`, `tiene_contrasena`. |
| PATCH | `/api/v1/usuarios/me` | Actualiza `nombres?`, `apellidos?` y `telefono?`. |
| PATCH | `/api/v1/usuarios/me/email` | Requiere `email` y `password_actual`; devuelve el perfil actualizado. |
| POST | `/api/v1/usuarios/me/password` | Requiere `password_actual` y `password_nueva`; responde `204`. |
| GET/PATCH | `/api/v1/usuarios/me/preferencias` | Lee o persiste preferencias parciales del usuario. |

El teléfono es obligatorio en el registro. El frontend lo presenta en tres grupos visuales de `3 / 3 / 4` dígitos y envía los 10 dígitos concatenados; el backend elimina separadores y rechaza otros tamaños. En la base de datos se guarda como un solo valor de 10 dígitos, sin prefijo de país.

Los nombres y apellidos se guardan en columnas separadas; el campo de respuesta `nombre` conserva el nombre completo para clientes que aún lo usen. Las contraseñas nuevas requieren 15 caracteres como mínimo, se comprueban contra las reglas de Django y se guardan como hash. Registro limita a 5 intentos por hora e inicio de sesión a 8 por minuto por IP; el entorno de producción debe usar un caché compartido para mantener los límites entre procesos.

Las preferencias son `idioma` (`es`, `en`), `moneda` (`COP`, `USD`), `formato_hora` (`12`, `24`), `pantalla_inicio` (`dashboard`, `pedidos`, `cocina`), `alertas_pedidos`, `sonido_pedidos`, `avisos_cancelacion`, `avisos_reservas`, `avisos_inventario_bajo` y `reporte_semanal`.

## Sesión y funciones pendientes

El frontend guarda access y refresh únicamente en `sessionStorage`. Al cargar de nuevo, rota el refresh y consulta el perfil actual; si una ruta protegida responde `401`, intenta renovar el access una vez y repite la solicitud. Logout revoca el refresh en el backend y limpia la sesión del navegador. Las contraseñas solo se envían durante registro/login y se guardan como hash en el backend; nunca se persisten en el frontend.

El inicio de sesión y el registro con Google no forman parte del alcance actual. No hay endpoints, campos ni variables OAuth configurables.

Foto/banner, recuperación de contraseña, 2FA, administración de sesiones y eliminación de cuenta siguen pendientes en backend. Los endpoints de administración de usuarios que aparecen en `docs/api.md` también siguen pendientes.
