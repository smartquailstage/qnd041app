from django.contrib import admin, messages
from unfold.admin import ModelAdmin,TabularInline
from django.utils.html import format_html
from .models import WhatsAppAccountConfig, WhatsAppMessageTemplate
from .tasks import sync_whatsapp_assets, subscribe_whatsapp_webhook


class WhatsAppMessageTemplateInline(TabularInline):
    model = WhatsAppMessageTemplate
    extra = 0
    readonly_fields = ("template_id", "name", "category", "language", "status_badge", "updated_at")
    fields = ("name", "category", "language", "status_badge", "assigned_event", "updated_at")
    can_delete = False

    def status_badge(self, obj):
        color = "#16a34a" if obj.status == "APPROVED" else "#d97706"
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 8px;border-radius:4px;font-weight:600;">{}</span>',
            color,
            obj.status,
        )
    status_badge.short_description = "Estado"


@admin.register(WhatsAppAccountConfig)
class WhatsAppAccountConfigAdmin(ModelAdmin):
    list_display = (
        "verified_name",
        "waba_id",
        "display_phone_number",
        "phone_status_badge",
        "webhook_badge",
        "last_synced_at",
    )
    readonly_fields = (
        "display_phone_number",
        "verified_name",
        "phone_status",
        "quality_rating",
        "webhook_subscribed",
        "last_synced_at",
    )
    inlines = [WhatsAppMessageTemplateInline]
    actions = ["action_sync_assets", "action_verify_webhook"]

    def phone_status_badge(self, obj):
        color = "#16a34a" if obj.phone_status == "CONNECTED" else "#dc2626"
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 8px;border-radius:4px;font-weight:600;">{}</span>',
            color,
            obj.phone_status,
        )
    phone_status_badge.short_description = "Estado Número"

    def webhook_badge(self, obj):
        if obj.webhook_subscribed:
            return format_html('<span style="color:#16a34a;font-weight:700;">● SUSCRITO</span>')
        return format_html('<span style="color:#dc2626;font-weight:700;">● INACTIVO</span>')
    webhook_badge.short_description = "Webhook"

    @admin.action(description="Sincronizar activos desde Meta Graph API")
    def action_sync_assets(self, request, queryset):
        for config in queryset:
            try:
                res = sync_whatsapp_assets(config.id)
                self.message_user(
                    request,
                    f"Sincronizado ({config.waba_id}): {res['templates_synced']} plantillas, estado {res['phone_status']}.",
                    level=messages.SUCCESS,
                )
            except Exception as exc:
                self.message_user(request, f"Error sincronizando {config.waba_id}: {exc}", level=messages.ERROR)

    @admin.action(description="Activar / Verificar suscripción de Webhook")
    def action_verify_webhook(self, request, queryset):
        for config in queryset:
            try:
                ok = subscribe_whatsapp_webhook(config.id)
                if ok:
                    self.message_user(request, f"Webhook verificado y activo para WABA {config.waba_id}.", level=messages.SUCCESS)
            except Exception as exc:
                self.message_user(request, f"Error verificando webhook: {exc}", level=messages.ERROR)