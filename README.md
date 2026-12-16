# Biblioteca ASCII — CRUD Seguro, API REST y CI/CD

Aplicación web y API REST de gestión de libros desarrollada con **Python y Django**, correspondiente a la **Evaluación Nº 4 de Desarrollo Seguro**.

El backend Django está desplegado en **Render** conectado a **PostgreSQL en Neon**, cuenta con pruebas automatizadas en **PostgreSQL aislado** mediante **GitHub Actions (CI)** y despliegue continuo verificado con `/healthz/` **(CD)**.

## URL Pública del Backend
- Producción (Render HTTPS): https://crudbasico-c2uy.onrender.com
- Comprobación de salud y revisión publicada: https://crudbasico-c2uy.onrender.com/healthz/

## Endpoints de la API REST
Autenticación mediante **Token** (`Authorization: Token <clave>`). Cada registro `Libro` pertenece a un `propietario`; el acceso a registros ajenos por ID se rechaza con `403 Forbidden`.

| Endpoint | Método | Descripción |
|---|---|---|
| `/api/auth/token/` | `POST` | Entrega token de acceso con credenciales válidas (`401` si son inválidas). |
| `/api/auth/logout/` | `POST` | Revoca el token del usuario autenticado. |
| `/api/libros/` | `GET` | Lista solo los libros privados del usuario autenticado (`401` si es anónimo). |
| `/api/libros/` | `POST` | Crea un libro validando reglas en servidor (`400` si es inválido, `403` sin permiso). |
| `/api/libros/<id>/` | `GET` / `PUT` / `PATCH` / `DELETE` | Consulta, modifica o elimina un libro verificando permiso y propietario (`403` ante ID ajeno). |
| `/healthz/` | `GET` | Valida conectividad con la base de datos (`SELECT 1`) y retorna el SHA publicado (`RENDER_GIT_COMMIT`). |

## Laboratorio local (Cliente + API en orígenes distintos)
1. Instalar dependencias y migrar:
   ```bash
   pip install -r requirements.txt
   python manage.py migrate
   ```
2. Crear usuarios normales ficticios de prueba (sin superusuario):
   ```bash
   python manage.py crear_usuarios_demo
   ```
3. Levantar backend y cliente en orígenes distintos:
   ```bash
   # Terminal 1 (API y backend web)
   python manage.py runserver 8000

   # Terminal 2 (Cliente web local autorizado por CORS)
   cd cliente_local && python3 -m http.server 5500
   ```
   Para comprobar rechazo CORS en navegador, levantar `cliente_local/` en otro puerto no autorizado (por ejemplo, `5501`).

## Despliegue en Render + PostgreSQL en Neon
- **Build Command:**
  ```bash
  pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate --noinput && python manage.py bootstrap_admin
  ```
- **Start Command:**
  ```bash
  gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2
  ```
- **Variables de entorno en Render:** `DEBUG=False`, `SECRET_KEY`, `DATABASE_URL` (PostgreSQL en Neon con SSL). Las variables temporales `BOOTSTRAP_ADMIN_*` se eliminan tras confirmar el alta inicial.
- **Auto-Deploy:** desactivado en Render; las publicaciones se disparan únicamente mediante el workflow `.github/workflows/cd.yml` usando el secret `RENDER_DEPLOY_HOOK` y la variable `APP_URL`.

## Pruebas automatizadas y CI/CD
- **CI (`.github/workflows/ci.yml`):** se ejecuta en `pull_request` y `push` hacia `main` utilizando un contenedor efímero **PostgreSQL 16** (aislado de Neon). Instala dependencias, verifica configuración/migraciones, ejecuta `collectstatic` y corre las **30 pruebas automatizadas**.
- **CD (`.github/workflows/cd.yml`):** se ejecuta únicamente tras un CI exitoso sobre `push` en `main`, invoca el `RENDER_DEPLOY_HOOK` y verifica en `/healthz/` que la base de datos esté operativa y que `revision` coincida con el SHA aprobado.
