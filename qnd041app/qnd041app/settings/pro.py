from .base_prod import *
import os
from .cdn.conf import * #noqa
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # Ajusta según la profundidad de tu carpeta settings
STATIC_ROOT = os.environ.get("STATIC_ROOT", str(BASE_DIR / "staticfiles"))


# Obtener las variables de entorno desde Kubernetes
IP = os.environ.get("IP")
DOMAIN = os.environ.get("DOMAIN")
HOST = os.environ.get("HOST")

ALLOWED_HOSTS='127.0.0.1',"localhost","https://ec.smartquail.io", "ec.smartquail.io","64.23.178.103"

#import wagtail_ai

#WAGTAIL_AI_PROMPTS = wagtail_ai.DEFAULT_PROMPTS + [
#    {
#        "label": "Simplify",
#        "description": "Rewrite your text in a simpler form",
#        "prompt": "Rewrite the following text to make it simper and more succinct",
#        "method": "replace",
#    }
#]


#CSRF_COOKIE_DOMAIN="http://qnd03101.smartquail.io"
#CSRF_COOKIE_SECURE = True
#CSRF_TRUSTED_ORIGINS = ['https://qnd03101.smartquail.io','https://meddes.smartquail.io/','https://146.190.164.22']
CORS_ALLOWED_ORIGINS = [
    'https://ec.smartquail.io',
]




# settings.py

# ==========================================
# CONFIGURACIÓN DE BASE DE DATOS (POSTGRESQL)
# ==========================================
DB_USERNAME = os.environ.get("POSTGRES_USER", "postgres")
DB_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "")
DB_DATABASE = os.environ.get("POSTGRES_DB", "smartquail_db")
DB_HOST = os.environ.get("POSTGRES_HOST", "localhost")
DB_PORT = os.environ.get("POSTGRES_PORT", "5432")
DB_ENGINE = os.environ.get("POSTGRES_ENGINE", "django.db.backends.postgresql")

# Forzar siempre PostgreSQL en producción si las credenciales base existen
DATABASES = {
    'default': {
        'ENGINE': DB_ENGINE,
        'NAME': DB_DATABASE,
        'USER': DB_USERNAME,
        'PASSWORD': DB_PASSWORD,
        'HOST': DB_HOST,
        'PORT': DB_PORT,
    }
}

#Static files DevMod










DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# celery setup

#GOOGLE ANALYCTCS

GA4_MEASUREMENT_ID = os.environ.get('GA4_MEASUREMENT_ID')
GA4_API_SECRET = os.environ.get('GA4_API_SECRET')

REDIS_HOST=os.environ.get('REDIS_HOST')
REDIS_PORT=os.environ.get('REDIS_PORT')
REDIS_DB =os.environ.get('REDIS_DB')

import os

CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL')
CELERY_ACCEPT_CONTENT = ['application/json']
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_BACKEND = 'django-db'
CELERY_TASK_TRACK_STARTED = True

# Límites de tiempo (Ajustados correctamente)
CELERY_TASK_TIME_LIMIT = 60      # Forzar cierre a los 60 segundos si la tarea se cuelga
CELERY_TASK_SOFT_TIME_LIMIT = 50 # Soft limit para manejar excepciones limpiamente antes

# --- IMPORTANTE PARA CONTROLAR LA MEMORIA ---
# Reinicia el proceso worker tras procesar 100 tareas (libera la RAM acumulada)
CELERY_WORKER_MAX_TASKS_PER_CHILD = 100

from datetime import timedelta  # ✅ Correcto

CELERY_BEAT_SCHEDULE = {
    'deactivate_old_orders': {
        'task': 'saas_orders.tasks.deactivate_old_orders',
        'schedule': 86400.0,  # se ejecuta cada 24 horas
    },
    'publish-instagram-posts-every-minute': {
        'task': 'social_media_A.tasks.publish_scheduled_instagram_posts',
        'schedule': timedelta(minutes=1),  # Se ejecuta cada 1 minuto
    },
}


# social auth settings
SOCIAL_AUTH_FACEBOOK_KEY = os.environ.get('SOCIAL_AUTH_FACEBOOK_KEY')
SOCIAL_AUTH_FACEBOOK_SECRET = os.environ.get('SOCIAL_AUTH_FACEBOOK_SECRET')
SOCIAL_AUTH_FACEBOOK_SCOPE = ['email']

SOCIAL_AUTH_TWITTER_KEY = os.environ.get('SOCIAL_AUTH_TWITTER_KEY')
SOCIAL_AUTH_TWITTER_SECRET =  os.environ.get('SOCIAL_AUTH_TWITTER_SECRET')

SOCIAL_AUTH_GOOGLE_OAUTH2_KEY = os.environ.get('SOCIAL_AUTH_GOOGLE_OAUTH2_KEY ')
SOCIAL_AUTH_GOOGLE_OAUTH2_SECRET = os.environ.get('SOCIAL_AUTH_GOOGLE_OAUTH2_SECRET ')

import os
def env(key, default=None):
    return os.getenv(key, default)



N8N_WEBHOOKS_A = {
    "instagram_post": env("N8N_A_INSTAGRAM_POST"),
    "instagram_carousel": env("N8N_A_INSTAGRAM_CAROUSEL"),
    "instagram_reel": env("N8N_A_INSTAGRAM_REEL"),

    "facebook_image": env("N8N_A_FACEBOOK_IMAGE"),
    "facebook_video": env("N8N_A_FACEBOOK_VIDEO"),
    "facebook_carousel": env("N8N_A_FACEBOOK_CAROUSEL"),

    "twitter_post": env("N8N_A_TWITTER_POST"),
    "linkedin_post": env("N8N_A_LINKEDIN_POST"),
}


N8N_WEBHOOKS_AI = {
    "instagram_post": env("N8N_AI_INSTAGRAM_POST"),
    "instagram_carousel": env("N8N_AI_INSTAGRAM_CAROUSEL"),
    "instagram_reel": env("N8N_VIDEO_WEBHOOK_URL"),

    "facebook_image": env("N8N_AI_FACEBOOK_IMAGE"),
    "facebook_video": env("N8N_AI_FACEBOOK_VIDEO"),
    "facebook_carousel": env("N8N_AI_FACEBOOK_CAROUSEL"),

    "twitter_post": env("N8N_AI_TWITTER_POST"),
    "linkedin_post": env("N8N_AI_LINKEDIN_POST"),
}

OPENCLAW_WEBHOOKS = {
    "secret_token_": config("OPENCLAW_WEBHOOK_SECRET", default="tu-token-super-secreto"),
    # O si tienes una URL base de OpenClaw, puedes añadirla aquí también:
    # "base_url": env("OPENCLAW_BASE_URL", default=""),
}



N8N_WEBHOOK_URL = os.environ.get("N8N_WEBHOOK_URL")         # Para enviar desde Django a n8n
N8N_SECRET = os.environ.get("N8N_SECRET")                   # Para validar callbacks iniciales
N8N_GEMINI_CALLBACK_SECRET = os.environ.get("N8N_GEMINI_SECRET")  # Para el callback de Gemini
N8N_META_WEBHOOK_URL = os.environ.get("N8N_META_WEBHOOK_URL")
N8N_PUBLISH_WEBHOOK_URL = os.environ.get("N8N_PUBLISH_WEBHOOK_URL")

N8N_INSTAGRAM_CAROUSELL_WEBHOOK_URL = os.environ.get("N8N_INSTAGRAM_CAROUSELL_WEBHOOK_URL")

N8N_POST_INSTAGRAM_WEBHOOK_URL = os.environ.get("N8N_POST_INSTAGRAM_WEBHOOK_URL")
N8N_INSTAGRAM_CAROUSELL_WEBHOOK_URL = os.environ.get("N8N_INSTAGRAM_CAROUSELL_WEBHOOK_URL")
N8N_VIDEO_WEBHOOK_URL= os.environ.get("N8N_VIDEO_WEBHOOK_URL")
N8N_EDIT_WEBHOOK_URL = os.environ.get("N8N_EDIT_WEBHOOK_URL")

N8N_CHATBOT_WEBHOOK_WHATSAPP = os.environ.get("N8N_CHATBOT_WEBHOOK_WHATSAPP")
WHATSAPP_BUSINESS_API = os.environ.get("WHATSAPP_BUSINESS_API")
# settings.py

DEFAULT_FILE_STORAGE = 'django.core.files.storage.FileSystemStorage'


DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# celery setup

# celery setup

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")



CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": "redis://redis:6379/0",
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        }
    }
}





# Configuración de serialización actualizada (según las advertencias)
accept_content = ['json']  # Esto reemplaza 'CELERY_ACCEPT_CONTENT'
task_serializer = 'json'   # Esto reemplaza 'CELERY_TASK_SERIALIZER'
result_serializer = 'json'  # Esto reemplaza 'CELERY_RESULT_SERIALIZER'

# Si deseas mantener el comportamiento de reconexión automática en el inicio del broker, usa:
#broker_connection_retry_on_startup = True


OLLAMA_HOST=os.getenv("OLLAMA_HOST")
OLLAMA_MODEL=os.getenv("OLLAMA_MODEL")


TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM")


# Variables de entorno para autenticación social
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
GOOGLE_SECRET_KEY = os.getenv("GOOGLE_SECRET_KEY")

FACEBOOK_CLIENT_ID = os.getenv("FACEBOOK_CLIENT_ID")
FACEBOOK_SECRET_KEY = os.getenv("FACEBOOK_SECRET_KEY")

GITHUB_CLIENT_ID = os.getenv("GITHUB_CLIENT_ID")
GITHUB_SECRET_KEY = os.getenv("GITHUB_SECRET_KEY")





# Configuración de los Proveedores Sociales usando Variables de Entorno

# Configuración de los Proveedores Sociales usando Variables de Entorno
SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'APP': {
            'client_id': os.getenv('GOOGLE_CLIENT_ID', ''),
            'secret': os.getenv('GOOGLE_SECRET_KEY', ''),
            'key': ''
        },
        'SCOPE': ['profile', 'email'],
    },
    'facebook': {
        'APP': {
            'client_id': os.getenv('FACEBOOK_CLIENT_ID', ''),
            'secret': os.getenv('FACEBOOK_SECRET_KEY', ''),
            'key': ''
        },
        'METHOD': 'oauth2',
        'SCOPE': ['email', 'public_profile'],
        'EXCHANGE_TOKEN': True,
        'VERIFIED_EMAIL': True,
        'VERSION': 'v18.0',
    },
    'github': {
        'APP': {
            'client_id': os.getenv('GITHUB_CLIENT_ID', ''),
            'secret': os.getenv('GITHUB_SECRET_KEY', ''),
            'key': ''
        },
        'SCOPE': ['user', 'user:email'],
    }
}



from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent.parent
STATIC_ROOT = os.environ.get("STATIC_ROOT", str(BASE_DIR / "staticfiles"))

AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY")
AWS_STORAGE_BUCKET_NAME = os.environ.get("AWS_STORAGE_BUCKET_NAME")
AWS_S3_REGION_NAME = os.environ.get("AWS_S3_REGION_NAME", "sfo3")
AWS_STORAGE_BUCKET_NAME = os.environ.get("AWS_STORAGE_BUCKET_NAME", "qnd03101")
AWS_S3_ENDPOINT_URL = f"https://{AWS_S3_REGION_NAME}.digitaloceanspaces.com"
AWS_S3_SIGNATURE_VERSION = "s3v4"
AWS_S3_OBJECT_PARAMETERS = {
    "CacheControl": "max-age=86400",
}

STATIC_URL = f"https://{AWS_STORAGE_BUCKET_NAME}.{AWS_S3_REGION_NAME}.digitaloceanspaces.com/qnd041app/static/"
MEDIA_URL = f"https://{AWS_STORAGE_BUCKET_NAME}.{AWS_S3_REGION_NAME}.digitaloceanspaces.com/qnd041app/media/"

STORAGES = {
    "default": {
        "BACKEND": "qnd041app.settings.cdn.backends.MediaRootS3BotoStorage",
    },
    "staticfiles": {
        "BACKEND": "qnd041app.settings.cdn.backends.StaticRootS3BotoStorage",
    },
}
