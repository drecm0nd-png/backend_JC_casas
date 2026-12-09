# AGENTS.md

Backend Django + DRF en un monolito modular. Usuarios, autenticación JWT, menú y pedidos tienen modelos y servicios. La integración física de `impresora` sigue pendiente. No hay frontend en este repositorio; no asumas que lo documentado ya existe.

## Punto de retorno

- La base PostgreSQL ya tiene aplicada la cadena Django, incluidas las restricciones compuestas y `google_sub`. No borres ni regeneres migraciones aplicadas.
- `config/settings.py` carga `.env` desde la raíz del repo con `python-dotenv`. Si falla la conexión, confirma que `PGHOST` sea solo el host (por ejemplo `127.0.0.1`) y que los comentarios del `.env` estén separados de los valores.
- Próximo paso: instalar dependencias con `pip install -r requirements.txt`, definir `GOOGLE_CLIENT_ID` en `.env` y conectar el cliente para enviar el ID token a `POST /api/v1/autenticacion/google`. El cliente web debe obtener el token con un origen autorizado en la configuración de Google.
- Comprobaciones de esquema: `python manage.py check` y `python manage.py makemigrations --check`. Las restricciones compuestas se aplican en PostgreSQL, no en SQLite.
- `.env`, `.venv` y `db.sqlite3` son locales y están ignorados por Git. No mostrar ni versionar secretos.
- PostgreSQL es el motor predeterminado y usa `PGDATABASE`, `PGUSER`, `PGPASSWORD`, `PGHOST` y `PGPORT`. `DJANGO_DB_ENGINE=django.db.backends.sqlite3` permite usar SQLite localmente.

## Modelo físico y migraciones

- Para una base administrada por Django, el esquema físico vigente es el de modelos y migraciones Django; no ejecutar `bd/jc_casas_bd.sql` en esa base. El SQL de `bd/` es referencia del modelo físico y sus reglas, no una migración Django.
- Django usa claves primarias simples en los modelos actuales. Las reglas de referencias compuestas del SQL se conservan con restricciones únicas declaradas en modelos y FK compuestas instaladas por migraciones PostgreSQL. El ORM no modela esas FK compuestas; están documentadas en `menu/models.py`, `pedido/models.py` y sus migraciones. SQLite omite esas restricciones específicas de PostgreSQL.
- No asumir que una regla relacional ya está protegida por la BD si solo se valida desde un servicio; revisar modelos y migraciones.
- Las reglas confirmadas en `docs/reglas-negocio.md` mandan sobre los documentos de contexto y API. `bd/jc_casas_bd.sql` es referencia técnica para el esquema, mientras el esquema activo lo crean las migraciones.

## Estado de usuarios y autenticación

- `usuarios` gestiona cuentas por correo, perfiles básicos y roles acumulables (`cliente`, `administrador`). El registro público crea solo clientes. El rol administrador se asigna con `python manage.py asignar_administrador correo@ejemplo.com`; nunca permitir elevarlo desde registro público.
- `autenticacion` implementa JWT propios con PyJWT: login local, refresh rotativo y logout con revocación persistida. Las duraciones se configuran con `JWT_ACCESS_TTL_SECONDS` y `JWT_REFRESH_TTL_SECONDS`; ambas deben ser positivas y refresh mayor que access.
- Login Google usa ID token enviado por el cliente a `POST /api/v1/autenticacion/google`. El backend valida firma, audiencia `GOOGLE_CLIENT_ID` y correo verificado antes de emitir los JWT propios. `google-auth` está declarado en `requirements.txt` y debe instalarse en el entorno activo.
- Una identidad Google nueva crea un cliente. No vincular automáticamente por coincidencia de correo con una cuenta local: requiere autenticación y `POST /api/v1/autenticacion/google/vincular`. No exponer tokens, contraseñas ni `google_sub` en el perfil público.
- Si Google no aporta teléfono, permitir el acceso con teléfono vacío y completarlo posteriormente. La dirección pertenece al pedido, no al perfil de usuario.
- El backend implementa consulta/edición de perfil, cambio de correo/contraseña y preferencias del usuario en `/api/v1/usuarios/me*`. Siguen pendientes recuperación, perfil multimedia, 2FA, administración de sesiones/cuentas y administración de usuarios por API. `docs/api.md` puede contener contratos pendientes; comprobar código antes de afirmar que una ruta existe.

## Convención para vistas DRF

- Usar `APIView` para operaciones puntuales y flujos de negocio explícitos: registro, login, Google, refresh, logout, vinculación y acciones como confirmar/cancelar.
- Usar `GenericAPIView` con mixins para CRUD convencional de recursos, manteniendo rutas explícitas. Los mixins/vistas delegan la lógica de escritura a `services.py`.
- No usar `@api_view`, `ViewSet`, `ModelViewSet` ni routers en la arquitectura actual. No poner reglas de negocio en vistas ni importar modelos de otra app para ejecutar sus reglas; llamar sus servicios.
- Validar entrada con serializers; mantener errores en el formato común `{error: {code, message, details}}`.

## Reglas de implementación

- Orden acordado: `menu` → `pedido` → `impresora`. `pedido` usa los servicios de `menu` para disponibilidad, configuración y existencias.
- Leer `docs/reglas-negocio.md` antes de cambiar pedidos. El contrato de `docs/api.md` está pendiente de reconciliación con las reglas confirmadas.
- Sin secretos en código. Toda ruta que modifica datos exige autenticación salvo las rutas públicas deliberadas de registro/login; validar permisos y entradas y nunca devolver hashes.
- Dependencias se instalan con `pip install -r requirements.txt`; ese es el único manifiesto válido. No usar `requeriments.txt`.
- Usar Django fijado en `requirements.txt` y el entorno `.venv`; no depender de la versión global de Python.
- Commits Conventional en español (`feat:`, `fix:`, `chore:`, `docs:`). Responder y escribir comentarios en español; identificadores sin tildes.


## Integracion: continuidad 2026-12

- Registro local normal implementado: `POST /api/v1/usuarios/registro` crea usuario y rol cliente, guarda la contrasena como hash y devuelve perfil sin tokens. Tras registrarse, el usuario debe iniciar sesion para recibir JWT.
- Migracion `usuarios.0007_preferencias_usuario` aplicada en la base local, confirmado por el usuario. No regenerar migraciones.
- No guardar contrasenas en texto plano ni documentar valores de `.env` o tokens.
- Pendiente: prueba manual confirmada del registro/login normal y del acceso Google. Google Cloud debe autorizar el origen web exacto; ver `docs/integracion-frontend.md`.