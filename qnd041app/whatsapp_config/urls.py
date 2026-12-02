from django.urls import path
from .views import whatsapp_assets_dashboard

app_name='whatsapp_config'

urlpatterns = [
    path("configuracion/whatsapp/", whatsapp_assets_dashboard, name="whatsapp_assets_dashboard"),
]