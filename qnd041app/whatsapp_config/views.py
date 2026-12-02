from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404, redirect, render
from .models import WhatsAppAccountConfig
from .tasks import sync_whatsapp_assets, subscribe_whatsapp_webhook


@staff_member_required
def whatsapp_assets_dashboard(request):
    config = WhatsAppAccountConfig.objects.first()

    if request.method == "POST" and config:
        action = request.POST.get("action")
        try:
            if action == "sync":
                res = sync_whatsapp_assets(config.id)
                messages.success(
                    request,
                    f"Activos sincronizados con Meta Graph API: {res['templates_synced']} plantillas actualizadas."
                )
            elif action == "webhook":
                subscribe_whatsapp_webhook(config.id)
                messages.success(request, "Suscripción de Webhook verificada correctamente con Meta.")
        except Exception as exc:
            messages.error(request, f"Error de comunicación con Graph API: {exc}")
        return redirect("whatsapp_config:whatsapp_assets_dashboard")

    templates = config.templates.all() if config else []
    return render(
        request,
        "whatsapp_config/assets_dashboard.html",
        {"config": config, "templates": templates},
    )