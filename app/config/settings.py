import os
import socket

from datetime import timedelta

from django.utils.csp import CSP
from pathlib import Path
from .azure_settings import Azure


azure = Azure()


# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")

ENVIRONMENT = os.getenv("ENVIRONMENT")
DEBUG = ENVIRONMENT == "local"

# Settings to improve security
is_secure_environment = not DEBUG

# NOTE: this is commented out because currently the internal health check is done over HTTP
# SECURE_SSL_REDIRECT = is_secure_environment
SESSION_COOKIE_SECURE = is_secure_environment
CSRF_COOKIE_SECURE = is_secure_environment
SECURE_HSTS_SECONDS = 60
SECURE_HSTS_INCLUDE_SUBDOMAINS = is_secure_environment
SECURE_HSTS_PRELOAD = is_secure_environment
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True

ALLOWED_HOSTS = ["*"]  # TODO limit allowed hostnames

CORS_ORIGIN_WHITELIST = os.environ.get("CORS_ORIGIN_WHITELIST", "").split(",")
CORS_ORIGIN_ALLOW_ALL = False

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"


# Application definition
INSTALLED_APPS = [
    "mozilla_django_oidc",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",
    "corsheaders",
    # Third party apps
    "rest_framework",
    "rest_framework.authtoken",
    "drf_spectacular",
    "drf_spectacular_sidecar",  # required for Django collectstatic discovery
    "django_extensions",
    "django_filters",
    "django_celery_beat",
    "django_celery_results",
    # "privates",
    "axes",
    # Health checks. (Expand when more services become available)
    "health_check",
    # "health_check.db",
    # "health_check.contrib.migrations",
    # "health_check.contrib.celery_ping",
    # Apps
    "apps.adres",
    "apps.project",
    "apps.workflow",
]

MIDDLEWARE = (
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "utils.middleware.ApiNoStoreMiddleware",
    "django_permissions_policy.PermissionsPolicyMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "mozilla_django_oidc.middleware.SessionRefresh",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
)

STATICFILES_FINDERS = (
    "django.contrib.staticfiles.finders.FileSystemFinder",
    "django.contrib.staticfiles.finders.AppDirectoriesFinder",
)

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

REST_FRAMEWORK = {
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.LimitOffsetPagination",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "PAGE_SIZE": 500,
    "DATETIME_FORMAT": "%Y-%m-%dT%H:%M:%S%z",
    "DEFAULT_RENDERER_CLASSES": (
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ),
    # "DEFAULT_PERMISSION_CLASSES": ("apps.users.permissions.IsInAuthorizedRealm",),
    "DEFAULT_AUTHENTICATION_CLASSES": (
        # "apps.users.auth.AuthenticationClass", #TODO register user class
        "rest_framework.authentication.TokenAuthentication",
    ),
    "EXCEPTION_HANDLER": "utils.exceptions.custom_exception_handler",
}

SPECTACULAR_SETTINGS = {
    "SCHEMA_PATH_PREFIX": "/api/v[0-9]/",
    "TITLE": "Gevelsanering Backend Gateway API",
    "VERSION": "v1",
    "SWAGGER_UI_DIST": "SIDECAR",  # shorthand to use the sidecar instead
    "SWAGGER_UI_FAVICON_HREF": "SIDECAR",
    "REDOC_DIST": "SIDECAR",
}


# Database
# https://docs.djangoproject.com/en/6.0/ref/settings/#databases

DATABASE_HOST = os.getenv("DATABASE_HOST", "database")
DATABASE_NAME = os.getenv("DATABASE_NAME", "dev")
DATABASE_USER = os.getenv("DATABASE_USER", "dev")
DATABASE_PASSWORD = os.getenv("DATABASE_PASSWORD", "dev")
DATABASE_PORT = os.getenv("DATABASE_PORT", "5432")
DATABASE_OPTIONS = {"sslmode": "allow", "connect_timeout": 5}

if "azure.com" in DATABASE_HOST:
    DATABASE_PASSWORD = azure.auth.db_password
    DATABASE_OPTIONS["sslmode"] = "require"

DATABASES = {
    "default": {
        "ENGINE": "django.contrib.gis.db.backends.postgis",
        "NAME": DATABASE_NAME,
        "USER": DATABASE_USER,
        "PASSWORD": DATABASE_PASSWORD,
        "HOST": DATABASE_HOST,
        "CONN_MAX_AGE": 60 * 5,
        "PORT": DATABASE_PORT,
        "OPTIONS": DATABASE_OPTIONS,
    },
}


## Authentication
"""
TODO: Only a few of these settings are actually used for our current flow,
but the mozilla_django_oidc OIDCAuthenticationBackend required these to be set.
Since we are already subclassing from OIDCAuthenticationBackend, we can overwrite the requirements and cleanup these settings.

The following fields are used:
OIDC_USERNAME_ALGO
OIDC_RP_SIGN_ALGO
OIDC_USE_NONCE
OIDC_AUTHORIZED_GROUPS
OIDC_OP_USER_ENDPOINT
"""
OIDC_RP_CLIENT_SECRET = os.environ.get("OIDC_RP_CLIENT_SECRET", None)
OIDC_USE_NONCE = False

# OIDC defaults
tenant_id = "72fca1b1-2c2e-4376-a445-294d80196804"
entra_base_url = f"https://login.microsoftonline.com/{tenant_id}/oauth2"

OIDC_RP_CLIENT_ID = os.environ.get("OIDC_RP_CLIENT_ID", "TODO")
OIDC_OP_AUTHORIZATION_ENDPOINT = os.getenv("OIDC_OP_AUTHORIZATION_ENDPOINT", f"{entra_base_url}/oauth2/v2.0/authorize")
OIDC_OP_TOKEN_ENDPOINT = os.getenv("OIDC_OP_TOKEN_ENDPOINT", f"{entra_base_url}/oauth2/v2.0/token")
OIDC_OP_USER_ENDPOINT = os.getenv("OIDC_OP_USER_ENDPOINT", "https://graph.microsoft.com/oidc/userinfo")
OIDC_OP_JWKS_ENDPOINT = os.getenv("OIDC_OP_JWKS_ENDPOINT", f"{entra_base_url}/discovery/v2.0/keys")
OIDC_RP_SIGN_ALGO = "RS256"
OIDC_OP_ISSUER = os.getenv("OIDC_OP_ISSUER", f"https://sts.windows.net/{tenant_id}/")

OIDC_TRUSTED_AUDIENCES = f"api://{OIDC_RP_CLIENT_ID}"
OIDC_USE_PKCE = True
OIDC_RP_SCOPES = f"openid email api://{OIDC_RP_CLIENT_ID}/user_impersonation"

LOGIN_URL = "/oidc/authenticate/"

LOCAL_DEVELOPMENT_AUTHENTICATION = os.getenv("LOCAL_DEVELOPMENT_AUTHENTICATION", False) == "True"
if LOCAL_DEVELOPMENT_AUTHENTICATION:
    OIDC_AUTHENTICATION_CALLBACK_URL = "oidc-authenticate"

# AUTH_USER_MODEL = "users.User" # TODO register USER model when added

AUTHENTICATION_BACKENDS = (
    "axes.backends.AxesBackend",
    "django.contrib.auth.backends.ModelBackend",
    # "apps.users.auth.AuthenticationBackend",
)

AXES_RESET_ON_SUCCESS = True
AXES_ENABLED = os.getenv("AXES_ENABLED", "True") == "True"

# Simple JWT is used for local development authentication only.
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(hours=120),
    # We don't refresh tokens yet, so we set refresh lifetime to zero
    "REFRESH_TOKEN_LIFETIME": timedelta(seconds=0),
}


# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/
LANGUAGE_CODE = "nl"
TIME_ZONE = "Europe/Amsterdam"
USE_I18N = True
USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.2/howto/static-files/
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / ".." / "static"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / ".." / "media"

# Make sure that the folder is inside of the .gitignore file
PRIVATE_MEDIA_ROOT = BASE_DIR / "private_media"

# Uploads
DATA_UPLOAD_MAX_MEMORY_SIZE = 5242880
DATA_UPLOAD_MAX_NUMBER_FIELDS = 6000

SESSION_COOKIE_AGE = int(os.getenv("SESSION_COOKIE_AGE", "300"))
SESSION_SAVE_EVERY_REQUEST = True

# Default primary key field type
# https://docs.djangoproject.com/en/5.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# Caches
def get_redis_url():
    REDIS_HOST = os.getenv("REDIS_HOST")
    REDIS_PORT = os.getenv("REDIS_PORT")
    REDIS_PASSWORD = os.getenv("REDIS_PASSWORD")
    REDIS_PREFIX = "rediss" if is_secure_environment else "redis"
    return f"{REDIS_PREFIX}://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}"


CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": get_redis_url(),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "SOCKET_CONNECT_TIMEOUT": 5,
            "SOCKET_TIMEOUT": 5,
        },
    }
}


# Celery
CELERY_TASK_TRACK_STARTED = True
CELERY_BROKER_URL = get_redis_url()
BROKER_URL = CELERY_BROKER_URL
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
BROKER_CONNECTION_MAX_RETRIES = None
BROKER_CONNECTION_TIMEOUT = 120
CELERY_RESULT_BACKEND = "django-db"
CELERY_TASK_TIME_LIMIT = 30 * 60

CELERY_BROKER_TRANSPORT_OPTIONS = {
    "socket_keepalive": True,
    "socket_keepalive_options": {
        socket.TCP_KEEPIDLE: 60,
        socket.TCP_KEEPCNT: 5,
        socket.TCP_KEEPINTVL: 10,
    },
}


# Settings for Content-Security-Policy header
CONTENT_SECURITY_POLICY = {
    "DIRECTIVES": {
        "default-src":      [CSP.NONE],
        "base-uri":         [CSP.NONE],
        "connect-src":      [CSP.SELF],
        "font-src":         [CSP.SELF],
        "form-action":      [CSP.SELF],
        "frame-src":        [CSP.NONE],
        "frame-ancestors":  [CSP.NONE],
        "img-src":          [CSP.SELF],
        "script-src":       [CSP.SELF],
        "style-src":        [CSP.SELF],
    }
}


# Workflow / BPMN
BPMN_ROOT = BASE_DIR / "apps" / "workflow" / "bpmn_files"


# BAG Atlas
BAG_API_PDOK_BASE_URL = os.getenv(
    "BAG_API_PDOK_BASE_URL", "https://api.pdok.nl/bzk/locatieserver/search/v3_1/"
)
