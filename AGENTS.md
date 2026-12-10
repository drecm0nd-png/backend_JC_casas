# AGENTS.md

Backend Django + DRF en un monolito modular. Usuarios, autenticación JWT, menú y pedidos tienen modelos y servicios. La integración física de `impresora` sigue pendiente. No hay frontend en este repositorio; no asumas que lo documentado ya existe.

## Punto de retorno

- Las migraciones 0008 y 0009 retiran `google_sub`, normalizan el teléfono a 10 dígitos y separan `nombre` en `nombres`/`apellidos`. El estado de la base local puede haber cambiado: comprobar `python manage.py showmigrations usuarios` antes de migrar; nunca borrar ni regenerar migraciones aplicadas.
- `config/settings.py` carga `.env` desde la raíz del repo con `python-dotenv`. Si falla la conexión, confirma que `PGHOST` sea solo el host (por ejemplo `127.0.0.1`) y que los comentarios del `.env` estén separados de los valores.
- Próximo paso: aplicar `python manage.py migrate` después de revisar los errores de prevalidación de la migración 0008. Si reporta IDs, corregir esos registros antes de volver a migrar. Luego probar registro/login local desde el frontend.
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
- La autenticación es local por correo y contraseña. El frontend guarda únicamente los JWT en `sessionStorage`; nunca guardar contraseñas en almacenamiento del navegador. No hay rutas de inicio/vinculación Google ni campo `google_sub`.
- La tabla de usuarios divide el nombre en `nombres` y `apellidos`; las respuestas de API también exponen `nombre` como nombre completo por compatibilidad. Las cuentas previas se migran separando el primer término y conservando el resto como apellidos.
- El registro requiere nombres, apellidos, correo, contraseña y teléfono. El teléfono se recibe como 10 dígitos nacionales; puede venir con separadores visuales, pero se persiste en una única columna numérica textual.
- Contraseñas nuevas: mínimo 15 caracteres y lista de contraseñas comunes/similitud con atributos. No imponer reglas de composición arbitrarias. Registro y login usan throttling DRF por IP.
- El teléfono del perfil es opcional; si se informa debe normalizarse a exactamente 10 dígitos colombianos. Aceptar separadores y el prefijo +57, persistir solo los 10 dígitos nacionales. La dirección pertenece al pedido, no al perfil de usuario.
- El backend implementa consulta/edición de perfil, cambio de correo/contraseña y preferencias del usuario en `/api/v1/usuarios/me*`. Siguen pendientes recuperación, perfil multimedia, 2FA, administración de sesiones/cuentas y administración de usuarios por API. `docs/api.md` puede contener contratos pendientes; comprobar código antes de afirmar que una ruta existe.

## Convención para vistas DRF

- Usar `APIView` para operaciones puntuales y flujos de negocio explícitos: registro, login, refresh, logout y acciones como confirmar/cancelar.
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


## Usuarios y autenticación: continuidad 2026-12

- Estado integrado y checklist de trabajo próximo: `docs/estado-usuarios-autenticacion.md`.
- El frontend hermano es `../frontend_JC_casas`. El contrato de integración vigente está en `docs/integracion-frontend.md`; `docs/api.md` es referencia para las rutas.
- La cuenta se crea con nombres, apellidos, correo, contraseña y teléfono requerido. El teléfono nacional se normaliza y persiste como 10 dígitos en una columna. Registro solo crea rol `cliente`; nunca aceptar roles elevados desde el cliente.
- El registro no autentica al usuario. Tras `POST /usuarios/registro`, el frontend dirige a `/login`; el usuario debe validar sus credenciales mediante login. Login devuelve access/refresh JWT. El navegador conserva ambos en `sessionStorage`, no la contraseña.
- La tabla separa `nombres`/`apellidos`; serializers exponen también `nombre` completo. `/usuarios/me` devuelve identidad y teléfono. El frontend carga esos campos al iniciar/restaurar sesión y los muestra en el desplegable y el apartado de perfil.
- Antes de continuar, comprobar el estado real de las migraciones con `python manage.py showmigrations usuarios`; aplicar las pendientes y no presumir si 0008/0009 ya están aplicadas.
- Lo que falta cerrar para el módulo: (1) pruebas integradas registro → login obligatorio, credenciales erróneas, throttling y recuperación de sesión; (2) confirmar rotación/revocación de refresh y expiración de access; (3) verificar que edición de nombre/apellidos/teléfono use `PATCH /usuarios/me` y persista en DB; (4) verificar cambio de correo con contraseña actual y cambio de contraseña, incluyendo manejo de tokens/sesión después del cambio; (5) conectar preferencias a `/usuarios/me/preferencias`; (6) implementar recuperación de contraseña con entrega segura de enlace/código y endpoints; (7) conectar logout real desde todas las UI; (8) definir si se necesitan foto/banner, 2FA, administración de sesiones y eliminación de cuenta, que hoy no tienen integración completa.
- No guardar contraseñas en texto plano ni documentar valores de `.env`, claves o tokens.
- Google Sign-In/Sign-Up se retiró por decisión del usuario. No agregar endpoints, dependencias, campos o secretos de OAuth hasta solicitud explícita.
