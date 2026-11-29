# AGENTS.md

Backend Django + DRF, monolito modular. **Estado real:** `usuarios` ya tiene modelo propio basado en correo, registro, perfil básico, roles acumulables y servicios; `autenticacion` emite y valida JWT propios con access/refresh y revocación persistida del refresh. Las apps `menu`, `pedido` e `impresora` siguen como esqueleto. No hay frontend en este repo. No asumas que lo documentado ya existe.

## Punto de retorno (retomar en otro dispositivo)

- Fase actual: **validación local de autenticación inicial**. Configurar secretos y duraciones JWT, aplicar migraciones y comprobar registro/login/refresh/logout. Después, definir e implementar inicio de sesión con Google; recuperación de contraseña y preferencias también siguen pendientes.
- Pasos para retomar: activar `.venv`, generar `DJANGO_SECRET_KEY` con `python -c "import secrets; print(secrets.token_urlsafe(50))"`, definir ambos TTL en segundos, ejecutar `python manage.py migrate`, `python manage.py check` y `python manage.py test`; luego probar las cuatro rutas descritas en `docs/api.md`.
- Antes del OAuth de Google, acordar flujo frontend/backend, URI de retorno y credenciales por entorno, aceptación de correo verificado, vinculación con cuentas existentes y cómo completar teléfono/dirección faltantes. No hay frontend en este repositorio.
- Orden de implementación acordado: `menu` → `pedido` → `impresora`. `pedido` debe consumir solo servicios de `menu`, no sus modelos.
- El registro público crea solo clientes. El rol `administrador` se asigna por operador con `python manage.py asignar_administrador correo@ejemplo.com`; no hay endpoint público para elevar roles.
- La autenticación usa `DJANGO_SECRET_KEY`, `JWT_ACCESS_TTL_SECONDS` y `JWT_REFRESH_TTL_SECONDS` del entorno. El refresh debe durar más que el access. `.env` no se carga automáticamente.
- Leer en este orden: `docs/reglas-negocio.md` (reglas confirmadas por el usuario; mandan sobre los otros documentos), `docs/contexto_del_proyecto_jc_casas_restaurante.md`, `docs/arquitectura_y_diagrama_de_componentes.md`, `docs/jc_casas_bd.sql` (borrador MySQL, solo referencia) y `docs/api.md` (contrato a reconciliar).
- Los diagramas binarios antiguos (`docs/diagramas/*.png`/`.pdf`) fueron sustituidos en el working tree por los `.md`/`.sql` anteriores.
- Conflictos vigentes: el documento de contexto dice horario `7:00–16:30`, envío `1.500` y comanda automática; las reglas confirmadas dicen `12:00–17:00`, envío `2.500` y comanda manual. Preferir `docs/reglas-negocio.md` hasta nuevo aviso.
- La arquitectura propuesta separa `Comanda` e `Impresion`, pero en código solo existe la app `impresora`. No asumas que `comanda` está implementada.
- `docs/jc_casas_bd.sql` es MySQL Workbench (`borrador_bd`), no una migración Django ni compatible directamente con el SQLite actual.

## Setup y verificación (PowerShell/Windows)

- `.venv` y `db.sqlite3` son locales y no se versionan: `python -m venv .venv`; `.\.venv\Scripts\Activate.ps1`; `pip install -r requirements.txt`.
- En PowerShell, define `DJANGO_SECRET_KEY` (genera una clave aleatoria), y establece `JWT_ACCESS_TTL_SECONDS` y `JWT_REFRESH_TTL_SECONDS` con enteros positivos; refresh debe ser mayor. Después ejecuta `python manage.py migrate`.
- Chequeo: `python manage.py check`; tests: `python manage.py test`; test puntual: `python manage.py test app.tests.Clase.metodo`.
- `requirements.txt` fija Django 5.2.19; sin venv, el `python` global de esta máquina tiene otra versión (6.1). Usa el venv.

## Trampas del estado actual

- `config/settings.py` usa SQLite (`db.sqlite3`) aunque `psycopg` esté en requirements; `SECRET_KEY` se requiere desde el entorno y `DEBUG=True`.
- `.env` está en `.gitignore`, pero no hay loader de `.env`: las variables no se cargan solas.
- JWT se implementa en `autenticacion` con PyJWT; `djangorestframework_simplejwt` y `drf-spectacular` están instalados pero no se usan. `config/urls.py` expone admin y rutas `/api/v1/usuarios/` y `/api/v1/autenticacion/`. Las contraseñas usan el hasher PBKDF2 de Django.

## Convenciones del proyecto

- Lógica de negocio en `services.py` de cada app, nunca en vistas; no importes modelos de otra app directamente: usa sus servicios/API.
- Auth: `autenticacion` emite/valida tokens y `usuarios` gestiona cuenta/perfil; las vistas delegan la lógica a `services.py`.
- Contrato de API en `docs/api.md` (`/api/v1`, Bearer JWT, errores `{error:{code,message,details}}`); reglas vigentes en `docs/reglas-negocio.md` (leer antes de tocar `pedido`). Ese contrato aún no está reconciliado con las reglas nuevas: historial oculto al cliente y nombre/teléfono del pedido tomados del perfil. Total calculado en servidor; `entregado` no se cancela.
- Seguridad: sin secretos en código, toda ruta que modifica datos exige autenticación, valida entradas y nunca devuelvas contraseñas/hashes.
- Commits Conventional en español (`feat:`, `chore:`, `fix:`, `docs:`). Responde en español; comentarios y commits en español; identificadores en inglés o español sin tildes.
