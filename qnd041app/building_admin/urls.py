from django.urls import path
from . import views
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin

app_name = 'building_admin'

urlpatterns = [
    path("proyectos/", views.proyectos, name="proyectos"),
    path("dashboard/", views.building_admin_dashboard, name="building_admin_dashboard"),
    path("analiticas/", views.dashboard_edificios_view, name="dashboard_edificios"),
    path(
        "edificios/<int:pk>/reporte-mensual/<str:periodo>/pdf/",
        views.pdf_reporte_mensual_edificio,
        name="pdf_reporte_mensual_edificio",
    ),
    path(
    "reporte-mensual/seleccionar/",
    views.seleccionar_reporte_mensual,
    name="seleccionar_reporte_mensual",
    ),
    path(
        "comunicados/<int:pk>/pdf/",
        views.pdf_comunicado,
        name="building_admin_comunicado_pdf",
    ),

    path(
    "documentos-normativos/<int:pk>/pdf/",
    views.pdf_documento_normativo,
    name="documento_normativo_pdf",
    ),

    path("api/agent/whatsapp/", views.webhook_agente_whatsapp, name="webhook_agente_whatsapp"),

]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    









