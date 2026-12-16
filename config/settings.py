import os
from pathlib import Path
from urllib.parse import urlparse

import dj_database_url
from dotenv import load_dotenv


def _env_bool(value, default=False):
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


# =====================================================
# RUTAS DEL PROYECTO
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent

# Carga .env sin sobrescribir variables del sistema.
load_dotenv(BASE_DIR / ".env")


# =====================================================
# CONFIGURACIÓN DE SEGURIDAD
# =====================================================

_debug_raw = os.environ.get("DEBUG")
if _debug_raw is None:
    _debug_raw = os.environ.get("DJANGO_DEBUG")
DEBUG = _env_bool(_debug_raw, default=False)

# La clave secreta debe venir del entorno.
# Nunca utilizar una clave fija en el repositorio.
SECRET_KEY = (
    os.environ.get("SECRET_KEY")
    or os.environ.get("DJANGO_SECRET_KEY")
)

if not SECRET_KEY:
    raise RuntimeError(
        "Falta la variable de entorno SECRET_KEY (o DJANGO_SECRET_KEY)."
    )

_hosts_raw = (
    os.environ.get("ALLOWED_HOSTS")
    or os.environ.get("DJANGO_ALLOWED_HOSTS")
    or "localhost,127.0.0.1"
)
ALLOWED_HOSTS = [
    host.strip()
    for host in _hosts_raw.split(",")
    if host.strip()
]

RENDER_EXTERNAL_HOSTNAME = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
if RENDER_EXTERNAL_HOSTNAME and RENDER_EXTERNAL_HOSTNAME not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]
if RENDER_EXTERNAL_HOSTNAME:
    render_origin = f"https://{RENDER_EXTERNAL_HOSTNAME}"
    if render_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(render_origin)


# =====================================================
# APLICACIONES INSTALADAS
# =====================================================

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # API REST y CORS
    "corsheaders",
    "rest_framework",
    "rest_framework.authtoken",

    # Aplicación del CRUD
    "libros",
]


# =====================================================
# MIDDLEWARE
# =====================================================

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "config.security_middleware.ContentSecurityPolicyMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


# =====================================================
# URLS Y PLANTILLAS
# =====================================================

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# =====================================================
# BASE DE DATOS (PostgreSQL vía DATABASE_URL o SQLite local)
# =====================================================

DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()

if DATABASE_URL:
    _parsed_db = urlparse(DATABASE_URL)
    _is_postgres = _parsed_db.scheme in {"postgres", "postgresql"}
    _is_local_host = (_parsed_db.hostname or "") in {"localhost", "127.0.0.1", "postgres"}
    _has_sslmode = "sslmode=" in (_parsed_db.query or "")
    _ssl_require = _is_postgres and not _is_local_host and not _has_sslmode

    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=600,
            conn_health_checks=True,
            ssl_require=_ssl_require,
        )
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": os.environ.get(
                "DJANGO_DB_PATH",
                str(BASE_DIR / "db.sqlite3"),
            ),
        }
    }


# =====================================================
# API REST Y POLÍTICA CORS
# =====================================================

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
}

CORS_ALLOW_ALL_ORIGINS = False

_cors_env = os.environ.get("CORS_ALLOWED_ORIGINS")
if _cors_env is not None:
    CORS_ALLOWED_ORIGINS = [
        origin.strip()
        for origin in _cors_env.split(",")
        if origin.strip()
    ]
elif DEBUG:
    CORS_ALLOWED_ORIGINS = ["http://localhost:5500"]
else:
    CORS_ALLOWED_ORIGINS = []

CORS_ALLOW_METHODS = [
    "GET",
    "POST",
    "PUT",
    "PATCH",
    "DELETE",
    "OPTIONS",
]

CORS_ALLOW_HEADERS = [
    "authorization",
    "content-type",
]


# =====================================================
# VALIDACIÓN DE CONTRASEÑAS
# =====================================================

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator"
        ),
        "OPTIONS": {
            "min_length": 10,
        },
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        ),
    },
]


# =====================================================
# INTERNACIONALIZACIÓN
# =====================================================

LANGUAGE_CODE = "es-cl"

TIME_ZONE = "America/Santiago"

USE_I18N = True

USE_TZ = True


# =====================================================
# ARCHIVOS ESTÁTICOS
# =====================================================

STATIC_URL = "static/"

STATIC_ROOT = BASE_DIR / "staticfiles"

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}


# =====================================================
# CLAVE PRIMARIA POR DEFECTO
# =====================================================

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# =====================================================
# AUTENTICACIÓN Y REDIRECCIONES
# =====================================================

LOGIN_URL = "login"

LOGIN_REDIRECT_URL = "libro_list"

LOGOUT_REDIRECT_URL = "login"


# =====================================================
# SEGURIDAD DE COOKIES, SESIONES Y PROXY HTTPS
# =====================================================

# Impide que JavaScript acceda a las cookies.
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True

# Mitiga ciertos ataques CSRF entre sitios.
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

# Duración de sesión: 30 minutos.
SESSION_COOKIE_AGE = 1800

# La sesión expira al cerrar el navegador.
SESSION_EXPIRE_AT_BROWSER_CLOSE = True

# Cookies Secure cuando la aplicación utiliza HTTPS.
# En desarrollo HTTP local permanecen desactivadas.
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG

# Render termina TLS en su proxy y reenvía X-Forwarded-Proto.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Impide que la aplicación sea embebida en iframes.
X_FRAME_OPTIONS = "DENY"

# Evita que el navegador interprete incorrectamente
# tipos MIME declarados por el servidor.
SECURE_CONTENT_TYPE_NOSNIFF = True

# HTTPS debe activarse solamente cuando el entorno
# esté correctamente configurado para utilizar TLS.
SECURE_SSL_REDIRECT = _env_bool(
    os.environ.get("DJANGO_SECURE_SSL_REDIRECT"),
    default=False,
)
SECURE_REDIRECT_EXEMPT = [r"^healthz/$"]

# HSTS se configura cuando exista HTTPS real.
SECURE_HSTS_SECONDS = 0

WHITENOISE_ALLOW_ALL_ORIGINS = False
