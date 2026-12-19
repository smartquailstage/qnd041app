import os

# --- Credenciales y Bucket (DigitalOcean Spaces / S3) ---
AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY")
AWS_STORAGE_BUCKET_NAME = os.environ.get("AWS_STORAGE_BUCKET_NAME") or "qnd03101"
AWS_S3_REGION_NAME = os.environ.get("AWS_S3_REGION_NAME") or "sfo3"

_raw_endpoint = os.environ.get("AWS_S3_ENDPOINT_URL") or f"https://{AWS_S3_REGION_NAME}.digitaloceanspaces.com"
AWS_S3_ENDPOINT_URL = _raw_endpoint.rstrip("/")
AWS_S3_SIGNATURE_VERSION = "s3v4"

# Dominio público del Space (CDN o virtual-hosted style)
AWS_S3_CUSTOM_DOMAIN = (
    os.environ.get("AWS_S3_CUSTOM_DOMAIN")
    or f"{AWS_STORAGE_BUCKET_NAME}.{AWS_S3_REGION_NAME}.digitaloceanspaces.com"
)

# Prefijo base opcional (por ejemplo 'qnd041app' o vacío)
_base_prefix = (os.environ.get("AWS_LOCATION") or "").strip("/")
STATIC_PREFIX = f"{_base_prefix}/static" if _base_prefix else "static"
MEDIA_PREFIX = f"{_base_prefix}/media" if _base_prefix else "media"

AWS_DEFAULT_ACL = os.environ.get("AWS_DEFAULT_ACL") or "public-read"
AWS_QUERYSTRING_AUTH = False

AWS_S3_OBJECT_PARAMETERS = {
    "CacheControl": "max-age=86400",
}

# Backends configurables por entorno (con fallback a S3Storage de django-storages)
STATIC_BACKEND = (
    os.environ.get("STATICFILES_STORAGE")
    or "storages.backends.s3.S3Storage"
)
MEDIA_BACKEND = (
    os.environ.get("MEDIA_STORAGE")
    or "storages.backends.s3.S3Storage"
)

_COMMON_S3_OPTIONS = {
    "access_key": AWS_ACCESS_KEY_ID,
    "secret_key": AWS_SECRET_ACCESS_KEY,
    "bucket_name": AWS_STORAGE_BUCKET_NAME,
    "endpoint_url": AWS_S3_ENDPOINT_URL,
    "region_name": AWS_S3_REGION_NAME,
    "signature_version": AWS_S3_SIGNATURE_VERSION,
    "custom_domain": AWS_S3_CUSTOM_DOMAIN,
    "default_acl": AWS_DEFAULT_ACL,
    "querystring_auth": AWS_QUERYSTRING_AUTH,
    "object_parameters": AWS_S3_OBJECT_PARAMETERS,
}

STORAGES = {
    "default": {
        "BACKEND": MEDIA_BACKEND,
        "OPTIONS": {
            **_COMMON_S3_OPTIONS,
            "location": MEDIA_PREFIX,
        },
    },
    "staticfiles": {
        "BACKEND": STATIC_BACKEND,
        "OPTIONS": {
            **_COMMON_S3_OPTIONS,
            "location": STATIC_PREFIX,
        },
    },
}

STATIC_URL = f"https://{AWS_S3_CUSTOM_DOMAIN}/{STATIC_PREFIX}/"
MEDIA_URL = f"https://{AWS_S3_CUSTOM_DOMAIN}/{MEDIA_PREFIX}/"
