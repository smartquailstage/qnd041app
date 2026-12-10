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

]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    










