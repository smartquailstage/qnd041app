from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline
from .models import ControlInsumoMensual, Insumo

from .models import (
    AreaComun,
    CargoAlicuota,
    DocumentoNormativo,
    Edificio,
    FragmentoNormativo,
    OrdenMantenimiento,
    RegistroLimpieza,
    Unidad,
)
from django.contrib import admin
from django.utils.html import format_html
from unfold.admin import ModelAdmin

class AreaComunInline(TabularInline):
    model = AreaComun
    extra = 0
    fields = ("nombre", "tipo_area", "frecuencia_limpieza_dias")


class UnidadInline(TabularInline):
    model = Unidad
    extra = 0
    fields = ("codigo", "piso_o_torre", "alicuota_porcentaje")


class FragmentoNormativoInline(TabularInline):
    model = FragmentoNormativo
    extra = 0
    fields = ("referencia", "contenido")



@admin.register(Edificio)
class EdificioAdmin(ModelAdmin):
    list_display = (
        "nombre",
        "codigo",
        "direccion",
        "numero_unidades",
        "valor_total_proyecto_fmt",
        "presupuesto_ordinarias_fmt",
        "presupuesto_extraordinarias_fmt",
        "activo",
    )
    list_filter = ("activo",)
    search_fields = ("nombre", "codigo", "direccion")
    prepopulated_fields = {"codigo": ("nombre",)}
    list_editable = ("activo",)
    inlines = [AreaComunInline, UnidadInline]

    fieldsets = (
        (
            "Identificación del Edificio",
            {
                "fields": ("nombre", "codigo", "direccion", "activo"),
            },
        ),
        (
            "Valoración y Presupuesto Base",
            {
                "fields": (
                    "valor_total_proyecto",
                    "numero_unidades",
                    "presupuesto_expensas_ordinarias",
                    "presupuesto_expensas_extraordinarias",
                ),
            },
        ),
    )

    @admin.display(description="Valor Proyecto", ordering="valor_total_proyecto")
    def valor_total_proyecto_fmt(self, obj):
        return f"${obj.valor_total_proyecto:,.2f}"

    @admin.display(description="Base Ordinaria", ordering="presupuesto_expensas_ordinarias")
    def presupuesto_ordinarias_fmt(self, obj):
        return f"${obj.presupuesto_expensas_ordinarias:,.2f}"

    @admin.display(description="Base Extraordinaria", ordering="presupuesto_expensas_extraordinarias")
    def presupuesto_extraordinarias_fmt(self, obj):
        return f"${obj.presupuesto_expensas_extraordinarias:,.2f}"


@admin.register(AreaComun)
class AreaComunAdmin(ModelAdmin):
    list_display = ("nombre", "edificio", "tipo_area", "frecuencia_limpieza_dias")
    list_filter = ("tipo_area", "edificio")
    search_fields = ("nombre", "edificio__nombre", "edificio__codigo")
    autocomplete_fields = ("edificio",)


@admin.register(RegistroLimpieza)
class RegistroLimpiezaAdmin(ModelAdmin):
    list_display = (
        "id",
        "area_comun",
        "fecha_ejecucion",
        "responsable",
        "estado",
        "observaciones_cortas",
    )
    list_filter = ("estado", "fecha_ejecucion", "area_comun__edificio", "area_comun__tipo_area")
    search_fields = (
        "responsable",
        "observaciones",
        "area_comun__nombre",
        "area_comun__edificio__nombre",
    )
    autocomplete_fields = ("area_comun",)
    date_hierarchy = "fecha_ejecucion"
    list_editable = ("estado",)

    @admin.display(description=_("Observaciones"))
    def observaciones_cortas(self, obj):
        if not obj.observaciones:
            return "-"
        return obj.observaciones if len(obj.observaciones) <= 60 else f"{obj.observaciones[:57]}..."


@admin.register(OrdenMantenimiento)
class OrdenMantenimientoAdmin(ModelAdmin):
    list_display = (
        "titulo",
        "edificio",
        "area_comun",
        "tipo",
        "estado",
        "fecha_programada",
        "fecha_cierre",
        "costo_estimado",
        "costo_real",
    )
    list_filter = ("tipo", "estado", "fecha_programada", "edificio")
    search_fields = ("titulo", "descripcion", "edificio__nombre", "area_comun__nombre")
    autocomplete_fields = ("edificio", "area_comun")
    date_hierarchy = "fecha_programada"
    list_editable = ("estado", "costo_real")
    fieldsets = (
        (
            _("Ubicación y clasificación"),
            {"fields": ("edificio", "area_comun", "tipo", "estado")},
        ),
        (
            _("Detalle de la orden"),
            {"fields": ("titulo", "descripcion")},
        ),
        (
            _("Programación y costos"),
            {
                "fields": (
                    "fecha_programada",
                    "fecha_cierre",
                    "costo_estimado",
                    "costo_real",
                )
            },
        ),
    )







@admin.register(Unidad)
class UnidadAdmin(ModelAdmin):
    list_display = (
        "codigo",
        "edificio",
        "piso_o_torre",
        "alicuota_porcentaje",
        "valor_asignado_fmt",
        "expensa_ordinaria_fmt",
        "expensa_extraordinaria_fmt",
    )
    list_filter = ("edificio", "piso_o_torre")
    search_fields = ("codigo", "piso_o_torre", "edificio__nombre", "edificio__codigo")
    autocomplete_fields = ("edificio",)
    readonly_fields = (
        "valor_asignado_fmt",
        "expensa_ordinaria_fmt",
        "expensa_extraordinaria_fmt",
    )

    fieldsets = (
        (
            "Unidad y Alícuota",
            {
                "fields": ("edificio", "codigo", "piso_o_torre", "alicuota_porcentaje"),
            },
        ),
        (
            "Cálculo de Expensas y Participación",
            {
                "fields": (
                    "valor_asignado_fmt",
                    "expensa_ordinaria_fmt",
                    "expensa_extraordinaria_fmt",
                ),
            },
        ),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("edificio")

    @admin.display(description="Valor Asignado")
    def valor_asignado_fmt(self, obj):
        monto = f"${obj.valor_asignado_proyecto:,.2f}"
        return format_html("<strong>{}</strong>", monto)

    @admin.display(description="Expensa Ordinaria")
    def expensa_ordinaria_fmt(self, obj):
        return f"${obj.expensa_ordinaria:,.2f}"

    @admin.display(description="Expensa Extraordinaria")
    def expensa_extraordinaria_fmt(self, obj):
        return f"${obj.expensa_extraordinaria:,.2f}"




from decimal import Decimal
from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin




@admin.register(CargoAlicuota)
class CargoAlicuotaAdmin(ModelAdmin):
    list_display = (
        "unidad",
        "periodo",
        "monto_alicuota",
        "monto_expensas_extra",
        "saldo_pendiente_anterior",
        "meses_morosidad",
        "monto_pagado",
        "saldo_pendiente_fmt",
        "estado_al_dia_badge",
        "porcentaje_faltante_fmt",
        "estado",
        "fecha_vencimiento",
    )
    list_filter = (
        "estado",
        "periodo",
        "meses_morosidad",
        "fecha_vencimiento",
        "unidad__edificio",
    )
    search_fields = ("periodo", "unidad__codigo", "unidad__edificio__nombre")
    autocomplete_fields = ("unidad",)
    date_hierarchy = "fecha_vencimiento"
    list_editable = (
        "estado",
        "saldo_pendiente_anterior",
        "meses_morosidad",
        "monto_pagado",
    )
    readonly_fields = (
        "monto_periodo_fmt",
        "monto_total_fmt",
        "saldo_pendiente_periodo_fmt",
        "saldo_pendiente_fmt",
        "estado_al_dia_badge",
        "porcentaje_pagado_fmt",
        "porcentaje_faltante_fmt",
    )

    fieldsets = (
        (
            "Cargo y Período",
            {
                "fields": ("unidad", "periodo", "fecha_vencimiento", "estado"),
            },
        ),
        (
            "Montos, Cartera Anterior y Pagos",
            {
                "fields": (
                    "monto_alicuota",
                    "monto_expensas_extra",
                    "saldo_pendiente_anterior",
                    "meses_morosidad",
                    "monto_pagado",
                ),
            },
        ),
        (
            "Totales Consolidados y Morosidad",
            {
                "fields": (
                    "monto_periodo_fmt",
                    "monto_total_fmt",
                    "saldo_pendiente_periodo_fmt",
                    "saldo_pendiente_fmt",
                    "estado_al_dia_badge",
                    "porcentaje_pagado_fmt",
                    "porcentaje_faltante_fmt",
                ),
            },
        ),
    )

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("unidad", "unidad__edificio")
        )

    @admin.display(description=_("Total período"))
    def monto_periodo_fmt(self, obj):
        return f"${obj.monto_periodo:,.2f}"

    @admin.display(description=_("Total exigible"))
    def monto_total_fmt(self, obj):
        return f"${obj.monto_total:,.2f}"

    @admin.display(description=_("Saldo período"))
    def saldo_pendiente_periodo_fmt(self, obj):
        return f"${obj.saldo_pendiente_periodo:,.2f}"

    @admin.display(description=_("Saldo pendiente"))
    def saldo_pendiente_fmt(self, obj):
        saldo = obj.saldo_pendiente
        if saldo > Decimal("0.00"):
            return format_html("<strong>{}</strong>", f"${saldo:,.2f}")
        return f"${saldo:,.2f}"

    @admin.display(description=_("Estado al día"))
    def estado_al_dia_badge(self, obj):
        if obj.tiene_vencidos:
            label = (
                _("Tiene vencidos ({} m)").format(obj.meses_morosidad)
                if (obj.meses_morosidad or 0) > 0
                else _("Tiene vencidos")
            )
            return format_html(
                '<span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-300">{}</span>',
                label,
            )
        if obj.esta_pagado_completo:
            return format_html(
                '<span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300">{}</span>',
                _("Al día (100%)"),
            )
        return format_html(
            '<span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300">{}</span>',
            _("Al día"),
        )

    @admin.display(description=_("Pagado %"))
    def porcentaje_pagado_fmt(self, obj):
        return f"{obj.porcentaje_pagado:.1f}%"

    @admin.display(description=_("Faltante %"))
    def porcentaje_faltante_fmt(self, obj):
        faltante = obj.porcentaje_faltante
        if faltante > Decimal("0.0"):
            return format_html("<strong>{}</strong>", f"{faltante:.1f}%")
        return "0.0%"




@admin.register(DocumentoNormativo)
class DocumentoNormativoAdmin(ModelAdmin):
    list_display = ("titulo", "tipo_documento", "edificio", "vigente", "actualizado_en")
    list_filter = ("tipo_documento", "vigente", "edificio")
    search_fields = ("titulo", "edificio__nombre")
    autocomplete_fields = ("edificio",)
    list_editable = ("vigente",)
    inlines = [FragmentoNormativoInline]


@admin.register(FragmentoNormativo)
class FragmentoNormativoAdmin(ModelAdmin):
    list_display = ("referencia", "documento", "extracto_contenido")
    list_filter = ("documento__tipo_documento", "documento__vigente", "documento")
    search_fields = ("referencia", "contenido", "documento__titulo")
    autocomplete_fields = ("documento",)

    @admin.display(description=_("Contenido"))
    def extracto_contenido(self, obj):
        if not obj.contenido:
            return ""
        return obj.contenido if len(obj.contenido) <= 90 else f"{obj.contenido[:87]}..."





@admin.register(Insumo)
class InsumoAdmin(ModelAdmin):
    list_display = (
        "nombre",
        "edificio",
        "area_comun",
        "categoria",
        "unidad_medida",
        "stock_minimo",
        "prorrateable_alicuota",
        "activo",
    )
    list_filter = ("categoria", "prorrateable_alicuota", "activo", "edificio")
    search_fields = ("nombre", "edificio__nombre", "edificio__codigo", "area_comun__nombre")
    autocomplete_fields = ("edificio", "area_comun")
    list_editable = ("stock_minimo", "prorrateable_alicuota", "activo")


@admin.register(ControlInsumoMensual)
class ControlInsumoMensualAdmin(ModelAdmin):
    list_display = (
        "insumo",
        "periodo",
        "stock_inicial",
        "cantidad_comprada",
        "cantidad_consumida",
        "stock_final_calculado",
        "alerta_stock",
        "monto_gasto_variable",
        "comprobante",
    )
    list_filter = (
        "periodo",
        "insumo__categoria",
        "insumo__prorrateable_alicuota",
        "insumo__edificio",
    )
    search_fields = (
        "periodo",
        "comprobante",
        "insumo__nombre",
        "insumo__edificio__nombre",
        "orden_mantenimiento__titulo",
    )
    autocomplete_fields = ("insumo", "orden_mantenimiento")
    list_editable = ("cantidad_comprada", "cantidad_consumida", "monto_gasto_variable")

    @admin.display(description=_("Stock final"))
    def stock_final_calculado(self, obj):
        inicial = obj.stock_inicial or 0
        comprada = obj.cantidad_comprada or 0
        consumida = obj.cantidad_consumida or 0
        return inicial + comprada - consumida

    @admin.display(description=_("Bajo mínimo"), boolean=True)
    def alerta_stock(self, obj):
        stock_actual = (
            (obj.stock_inicial or 0)
            + (obj.cantidad_comprada or 0)
            - (obj.cantidad_consumida or 0)
        )
        return stock_actual < (obj.insumo.stock_minimo or 0)
