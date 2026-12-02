import os
from django.db import models
from django.utils import timezone


class WhatsAppAccountConfig(models.Model):
    name = models.CharField("Nombre de la cuenta", max_length=120, default="Cuenta Principal")
    waba_id = models.CharField("WABA ID", max_length=64, unique=True)
    phone_number_id = models.CharField("Phone Number ID", max_length=64)
    app_id = models.CharField("Meta App ID", max_length=64)
    
    # Puedes guardar referencia o usar env var WHATSAPP_SYSTEM_TOKEN
    access_token = models.TextField(
        "System User Access Token",
        blank=True,
        help_text="Si se deja vacío, se leerá de os.environ['WHATSAPP_SYSTEM_TOKEN']"
    )

    # Datos sincronizados desde Graph API
    display_phone_number = models.CharField("Número conectado", max_length=32, blank=True)
    verified_name = models.CharField("Nombre verificado", max_length=120, blank=True)
    phone_status = models.CharField("Estado del número", max_length=32, default="UNKNOWN")
    quality_rating = models.CharField("Calidad", max_length=32, default="UNKNOWN")
    webhook_subscribed = models.BooleanField("Webhook suscrito", default=False)
    last_synced_at = models.DateTimeField("Última sincronización", null=True, blank=True)

    class Meta:
        verbose_name = "Configuración WhatsApp Business"
        verbose_name_plural = "Configuraciones WhatsApp Business"

    def __str__(self):
        return f"{self.verified_name or self.name} ({self.display_phone_number or self.waba_id})"

    def get_token(self) -> str:
        return self.access_token.strip() or os.getenv("WHATSAPP_SYSTEM_TOKEN", "")


class WhatsAppMessageTemplate(models.Model):
    account = models.ForeignKey(
        WhatsAppAccountConfig,
        on_delete=models.CASCADE,
        related_name="templates"
    )
    template_id = models.CharField("Template ID", max_length=64, unique=True)
    name = models.CharField("Nombre de plantilla", max_length=128)
    category = models.CharField("Categoría", max_length=64)
    language = models.CharField("Idioma", max_length=16)
    status = models.CharField("Estado", max_length=32)  # APPROVED, PENDING, REJECTED
    body_preview = models.TextField("Cuerpo del mensaje", blank=True)
    assigned_event = models.CharField(
        "Evento operativo asignado",
        max_length=100,
        blank=True,
        help_text="Ej: Confirmación de cita / Notificación operativa"
    )
    updated_at = models.DateTimeField("Actualizado", auto_now=True)

    class Meta:
        verbose_name = "Plantilla de WhatsApp"
        verbose_name_plural = "Plantillas de WhatsApp"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} [{self.status}]"