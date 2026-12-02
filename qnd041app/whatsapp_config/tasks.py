import requests
from celery import shared_task
from django.utils import timezone
from .models import WhatsAppAccountConfig, WhatsAppMessageTemplate

GRAPH_BASE_URL = "https://graph.facebook.com/v21.0"


@shared_task(bind=True, max_retries=2)
def sync_whatsapp_assets(self, config_id: int) -> dict:
    config = WhatsAppAccountConfig.objects.get(pk=config_id)
    token = config.get_token()
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Consultar estado del número conectado
    phone_resp = requests.get(
        f"{GRAPH_BASE_URL}/{config.phone_number_id}",
        params={"fields": "display_phone_number,verified_name,quality_rating,status"},
        headers=headers,
        timeout=15,
    )
    phone_resp.raise_for_status()
    phone_data = phone_resp.json()

    config.display_phone_number = phone_data.get("display_phone_number", "")
    config.verified_name = phone_data.get("verified_name", "")
    config.phone_status = phone_data.get("status", "UNKNOWN")
    config.quality_rating = phone_data.get("quality_rating", "UNKNOWN")

    # 2. Verificar suscripción del Webhook en el WABA
    sub_resp = requests.get(
        f"{GRAPH_BASE_URL}/{config.waba_id}/subscribed_apps",
        headers=headers,
        timeout=15,
    )
    sub_resp.raise_for_status()
    subscribed_apps = sub_resp.json().get("data", [])
    config.webhook_subscribed = any(
        app.get("whatsapp_business_api_data", {}).get("id") == config.app_id
        for app in subscribed_apps
    )

    # 3. Sincronizar plantillas aprobadas y sus metadatos
    tpl_resp = requests.get(
        f"{GRAPH_BASE_URL}/{config.waba_id}/message_templates",
        params={"fields": "id,name,status,language,category,components", "limit": 50},
        headers=headers,
        timeout=15,
    )
    tpl_resp.raise_for_status()
    templates_data = tpl_resp.json().get("data", [])

    synced_ids = []
    for tpl in templates_data:
        body_text = ""
        for comp in tpl.get("components", []):
            if comp.get("type") == "BODY":
                body_text = comp.get("text", "")
                break

        obj, _ = WhatsAppMessageTemplate.objects.update_or_create(
            template_id=tpl["id"],
            defaults={
                "account": config,
                "name": tpl["name"],
                "category": tpl.get("category", ""),
                "language": tpl.get("language", ""),
                "status": tpl.get("status", "UNKNOWN"),
                "body_preview": body_text,
            },
        )
        synced_ids.append(obj.template_id)

    config.last_synced_at = timezone.now()
    config.save()

    return {
        "phone_status": config.phone_status,
        "webhook_subscribed": config.webhook_subscribed,
        "templates_synced": len(synced_ids),
    }


@shared_task
def subscribe_whatsapp_webhook(config_id: int) -> bool:
    """Fuerza suscripción POST del WABA al webhook de la app y actualiza estado."""
    config = WhatsAppAccountConfig.objects.get(pk=config_id)
    headers = {"Authorization": f"Bearer {config.get_token()}"}

    resp = requests.post(
        f"{GRAPH_BASE_URL}/{config.waba_id}/subscribed_apps",
        headers=headers,
        timeout=15,
    )
    resp.raise_for_status()
    success = resp.json().get("success", False)

    config.webhook_subscribed = bool(success)
    config.last_synced_at = timezone.now()
    config.save(update_fields=["webhook_subscribed", "last_synced_at"])
    return bool(success)