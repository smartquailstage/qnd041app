import weasyprint
from django.contrib import admin, messages
from django.db.models import Count, Q
from django.http import HttpResponse
from django.template.loader import render_to_string
import base64

from django.contrib.staticfiles import finders

from .models import RegistroLimpieza
# Importa también _logo_data_uri desde donde la definiste

def _logo_data_uri(archivo="css/img/homedetail.png"):
    """Devuelve el logo en base64 para incrustarlo en los PDF."""
    ruta = finders.find(archivo)
    if not ruta:
        return ""
    with open(ruta, "rb") as f:
        return f"data:image/png;base64,{base64.b64encode(f.read()).decode()}"

@admin.action(description="Descargar PDF del mes completo")
def pdf_limpiezas_mes(modeladmin, request, queryset):
    # Basta marcar un registro: define el edificio y el mes
    meses = {
        (r.area_comun.edificio, r.fecha_ejecucion.year, r.fecha_ejecucion.month)
        for r in queryset.select_related("area_comun__edificio")
    }
    if len(meses) != 1:
        modeladmin.message_user(
            request,
            "Selecciona registros de un solo edificio y un solo mes.",
            messages.WARNING,
        )
        return None
    edificio, anio, mes = meses.pop()

    # Trae todos los del mes, no solo los marcados
    registros = (
        RegistroLimpieza.objects.select_related("area_comun")
        .filter(
            area_comun__edificio=edificio,
            fecha_ejecucion__year=anio,
            fecha_ejecucion__month=mes,
        )
        .order_by("fecha_ejecucion", "area_comun__nombre", "id")
    )
    resumen = registros.aggregate(
        total=Count("id"),
        completadas=Count("id", filter=Q(estado=RegistroLimpieza.Estado.COMPLETADA)),
        observadas=Count("id", filter=Q(estado=RegistroLimpieza.Estado.OBSERVADA)),
        programadas=Count("id", filter=Q(estado=RegistroLimpieza.Estado.PROGRAMADA)),
    )
    periodo = f"{anio}-{mes:02d}"

    html = render_to_string(
        "reportes/limpieza_mensual.html",
        {
            "edificio": edificio,
            "periodo": periodo,
            "registros": registros,
            "resumen": resumen,
            "logo_url": _logo_data_uri(),
        },
        request=request,
    )
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = (
        f'attachment; filename="Limpiezas_{edificio.codigo}_{periodo}.pdf"'
    )
    weasyprint.HTML(
        string=html, base_url=request.build_absolute_uri("/")
    ).write_pdf(response)
    return response