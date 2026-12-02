from django.contrib import admin, messages
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from unfold.admin import ModelAdmin as UnfoldModelAdmin, TabularInline as UnfoldTabularInline
from unfold.decorators import action

from .models import WhatsAppAccountConfig, WhatsAppMessageTemplate
from .tasks import subscribe_whatsapp_webhook, sync_whatsapp_assets


class WhatsAppMessageTemplateInline(UnfoldTabularInline):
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
class WhatsAppAccountConfigAdmin(UnfoldModelAdmin):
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
    actions_detail = ["detail_sync_assets", "detail_verify_webhook"]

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
            return mark_safe('<span style="color:#16a34a;font-weight:700;">● SUSCRITO</span>')
        return mark_safe('<span style="color:#dc2626;font-weight:700;">● INACTIVO</span>')

    webhook_badge.short_description = "Webhook"

    def _run_sync(self, request, config):
        try:
            res = sync_whatsapp_assets(config.id)
            self.message_user(
                request,
                f"Sincronizado ({config.waba_id}): {res['templates_synced']} plantillas, estado {res['phone_status']}.",
                level=messages.SUCCESS,
            )
        except Exception as exc:
            self.message_user(
                request,
                f"Error sincronizando {config.waba_id}: {exc}",
                level=messages.ERROR,
            )

    def _run_webhook(self, request, config):
        try:
            ok = subscribe_whatsapp_webhook(config.id)
            if ok:
                self.message_user(
                    request,
                    f"Webhook verificado y activo para WABA {config.waba_id}.",
                    level=messages.SUCCESS,
                )
        except Exception as exc:
            self.message_user(
                request,
                f"Error verificando webhook: {exc}",
                level=messages.ERROR,
            )

    @admin.action(description="Sincronizar activos desde Meta Graph API")
    def action_sync_assets(self, request, queryset):
        for config in queryset:
            self._run_sync(request, config)

    @admin.action(description="Activar / Verificar suscripción de Webhook")
    def action_verify_webhook(self, request, queryset):
        for config in queryset:
            self._run_webhook(request, config)

    @action(description="Sincronizar activos", permissions=["change"])
    def detail_sync_assets(self, request, object_id):
        config = self.get_object(request, object_id)
        if config:
            self._run_sync(request, config)

    @action(description="Verificar Webhook", permissions=["change"])
    def detail_verify_webhook(self, request, object_id):
        config = self.get_object(request, object_id)
        if config:
            self._run_webhook(request, config)