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

from .limpieza_mensual import pdf_limpiezas_mes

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
    actions = [pdf_limpiezas_mes]

    @admin.display(description=_("Observaciones"))
    def observaciones_cortas(self, obj):
        if not obj.observaciones:
            return "-"
        return obj.observaciones if len(obj.observaciones) <= 60 else f"{obj.observaciones[:57]}..."


from django.contrib import admin
from django.urls import path, reverse
from django.utils.html import format_html, format_html_join
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.decorators import display

from .models import OrdenMantenimiento
from .views import pdf_orden_mantenimiento  # ajusta si la vista está en otro archivo


@admin.register(OrdenMantenimiento)
class OrdenMantenimientoAdmin(ModelAdmin):
    list_display = (
        "titulo",
        "edificio",
        "area_comun",
        "rubro",
        "tipo",
        "estado",
        "proforma_badge",
        "fecha_programada",
        "fecha_cierre",
        "costo_estimado",
        "costo_real",
        "descargar_pdf",
    )
    list_filter = (
        "tipo",
        "estado",
        "rubro",
        "proforma_aprobada",
        "fecha_programada",
        "edificio",
    )
    search_fields = (
        "titulo",
        "descripcion",
        "edificio__nombre",
        "edificio__codigo",
        "area_comun__nombre",
        "proforma_1_proveedor",
        "proforma_2_proveedor",
        "proforma_3_proveedor",
    )
    autocomplete_fields = ("edificio", "area_comun")
    date_hierarchy = "fecha_programada"
    list_editable = ("estado", "costo_real")
    readonly_fields = ("enlaces_proformas",)

    fieldsets = (
        (
            _("Ubicación y clasificación"),
            {"fields": ("edificio", "area_comun", "tipo", "estado", "rubro")},
        ),
        (_("Detalle de la orden"), {"fields": ("titulo", "descripcion")}),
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
        (
            _("Proformas y aprobación"),
            {
                "fields": (
                    ("proforma_1_proveedor", "proforma_1_valor", "proforma_1"),
                    ("proforma_2_proveedor", "proforma_2_valor", "proforma_2"),
                    ("proforma_3_proveedor", "proforma_3_valor", "proforma_3"),
                    "proforma_aprobada",
                    "enlaces_proformas",
                )
            },
        ),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("edificio", "area_comun")

    def get_urls(self):
        propias = [
            path(
                "<int:pk>/pdf/",
                self.admin_site.admin_view(pdf_orden_mantenimiento),
                name="ordenmantenimiento_pdf",
            ),
        ]
        return propias + super().get_urls()

    @display(description=_("Proforma"), label=True)
    def proforma_badge(self, obj):
        if not obj.esta_proforma_aprobada:
            return _("Pendiente")
        return obj.get_proforma_aprobada_display()

    @admin.display(description=_("PDF"))
    def descargar_pdf(self, obj):
        url = reverse(f"{self.admin_site.name}:ordenmantenimiento_pdf", args=[obj.pk])
        return format_html(
            '<a href="{}" class="text-primary-600 font-semibold">{}</a>',
            url,
            _("Descargar"),
        )

    @admin.display(description=_("Archivos cargados"))
    def enlaces_proformas(self, obj):
        if not obj or not obj.pk:
            return _("Guarda la orden primero para ver los archivos.")

        enlaces = []
        for n in (1, 2, 3):
            archivo = getattr(obj, f"proforma_{n}")
            if archivo:
                marca = " (Aprobada)" if obj.proforma_aprobada == f"proforma_{n}" else ""
                enlaces.append((archivo.url, f"Proforma {n}", marca))

        if not enlaces:
            return _("Sin proformas adjuntas.")

        return format_html_join(
            " | ",
            '<a href="{}" target="_blank" rel="noopener" '
            'class="text-primary-600 underline">{}</a>{}',
            enlaces,
        )






@admin.register(Unidad)
class UnidadAdmin(ModelAdmin):
    list_display = (
        "codigo",
        "edificio",
        "piso_o_torre",
        "propietario_nombre",
        "alicuota_porcentaje",
        "complemento_incluido",
        "porcentaje_total_fmt",
        "valor_descuento_fmt",
        "valor_asignado_fmt",
        "expensa_ordinaria_fmt",
        "expensa_extraordinaria_fmt",
    )
    list_filter = ("edificio", "complemento_incluido", "piso_o_torre")
    search_fields = (
        "codigo",
        "piso_o_torre",
        "propietario_nombre",
        "telefono_contacto",
        "edificio__nombre",
        "edificio__codigo",
    )
    autocomplete_fields = ("edificio",)
    readonly_fields = (
        "porcentaje_total_fmt",
        "valor_asignado_bruto_fmt",
        "valor_asignado_fmt",
        "expensa_ordinaria_fmt",
        "expensa_extraordinaria_fmt",
    )

    fieldsets = (
        (
            "Unidad y Propietario",
            {
                "fields": (
                    "edificio",
                    "codigo",
                    "piso_o_torre",
                    ("propietario_nombre", "telefono_contacto"),
                ),
            },
        ),
        (
            "Alícuota, Complementos y Descuento",
            {
                "fields": (
                    ("alicuota_porcentaje", "complemento_incluido"),
                    (
                        "bodega_porcentaje",
                        "estacionamiento_porcentaje",
                        "terraza_porcentaje",
                    ),
                    ("porcentaje_total_fmt", "valor_descuento"),
                ),
            },
        ),
        (
            "Cálculo de Expensas y Participación",
            {
                "fields": (
                    "valor_asignado_bruto_fmt",
                    "valor_asignado_fmt",
                    "expensa_ordinaria_fmt",
                    "expensa_extraordinaria_fmt",
                ),
            },
        ),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("edificio")

    @admin.display(description="% Total")
    def porcentaje_total_fmt(self, obj):
        if not obj or not obj.pk:
            return "—"
        return f"{obj.porcentaje_total:.4f}%"

    @admin.display(description="Descuento")
    def valor_descuento_fmt(self, obj):
        monto = obj.valor_descuento or Decimal("0.00")
        return f"${monto:,.2f}"

    @admin.display(description="Valor Asignado Bruto")
    def valor_asignado_bruto_fmt(self, obj):
        if not obj or not obj.pk:
            return "—"
        return f"${obj.valor_asignado_proyecto_bruto:,.2f}"

    @admin.display(description="Valor Asignado Neto")
    def valor_asignado_fmt(self, obj):
        if not obj or not obj.pk:
            return "—"
        monto = f"${obj.valor_asignado_proyecto:,.2f}"
        return format_html("<strong>{}</strong>", monto)

    @admin.display(description="Expensa Ordinaria")
    def expensa_ordinaria_fmt(self, obj):
        if not obj or not obj.pk:
            return "—"
        return f"${obj.expensa_ordinaria:,.2f}"

    @admin.display(description="Expensa Extraordinaria")
    def expensa_extraordinaria_fmt(self, obj):
        if not obj or not obj.pk:
            return "—"
        return f"${obj.expensa_extraordinaria:,.2f}"





from decimal import Decimal

from django.contrib import admin, messages
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin

from .models import CargoAlicuota  # ajusta la ruta según tu app

CERO = Decimal("0.00")

BADGE = (
    '<span class="inline-flex items-center px-2 py-0.5 rounded text-xs '
    'font-medium {}">{}</span>'
)
ROJO = "bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-300"
VERDE = "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300"
AMBAR = "bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300"
GRIS = "bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-300"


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
        "porcentaje_interes_mora",
        "saldo_pendiente_fmt",
        "interes_mora_fmt",
        "valor_a_pagar_fmt",
        "estado_badge",
        "es_historico",
        "estado_al_dia_badge",
        "porcentaje_faltante_fmt",
        "fecha_vencimiento",
    )
    list_filter = (
        "estado",
        "es_historico",
        "periodo",
        "meses_morosidad",
        "fecha_vencimiento",
        "unidad__edificio",
    )
    search_fields = ("periodo", "unidad__codigo", "unidad__edificio__nombre")
    autocomplete_fields = ("unidad",)
    date_hierarchy = "fecha_vencimiento"
    # "estado" ya no se edita: se calcula solo en CargoAlicuota.save()
    list_editable = (
        "saldo_pendiente_anterior",
        "meses_morosidad",
        "monto_pagado",
        "porcentaje_interes_mora",
    )
    readonly_fields = (
        "monto_periodo_fmt",
        "monto_total_fmt",
        "saldo_pendiente_periodo_fmt",
        "saldo_pendiente_fmt",
        "meses_vencidos_fmt",
        "interes_mora_fmt",
        "valor_a_pagar_fmt",
        "estado_al_dia_badge",
        "porcentaje_pagado_fmt",
        "porcentaje_faltante_fmt",
    )
    actions = ("accion_marcar_vencidos",)

    fieldsets = (
        (
            "Cargo y Período",
            {
                "fields": (
                    "unidad",
                    "periodo",
                    "fecha_vencimiento",
                    "es_historico",
                    "estado",
                ),
                "description": _(
                    "Si dejas la fecha de vencimiento vacía se asigna el día 5 "
                    "del mes del período. El estado se calcula automáticamente, salvo "
                    "en registros históricos, donde se respeta el que ingreses."
                ),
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
            "Interés de Mora",
            {
                "fields": (
                    "porcentaje_interes_mora",
                    "meses_vencidos_fmt",
                    "interes_mora_fmt",
                    "valor_a_pagar_fmt",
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

    def get_readonly_fields(self, request, obj=None):
        base = super().get_readonly_fields(request, obj)
        # Al editar un cargo normal el estado es automático (solo lectura).
        if obj is not None and not obj.es_historico:
            return (*base, "estado")
        return base

    # ---------------------------- acciones ----------------------------
    @admin.action(description=_("Actualizar estados (marcar vencidos)"))
    def accion_marcar_vencidos(self, request, queryset):
        actualizados = 0
        for cargo in queryset.filter(es_historico=False):
            nuevo = cargo.calcular_estado()
            if cargo.estado != nuevo:
                cargo.save(update_fields=["estado"])
                actualizados += 1
        self.message_user(
            request,
            _("Estados actualizados: %(n)s") % {"n": actualizados},
            messages.SUCCESS,
        )

    # --------------------------- columnas -----------------------------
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
        if saldo > CERO:
            return format_html("<strong>{}</strong>", f"${saldo:,.2f}")
        return f"${saldo:,.2f}"

    @admin.display(description=_("Meses vencidos"))
    def meses_vencidos_fmt(self, obj):
        return obj.meses_vencidos_periodo

    @admin.display(description=_("Interés de mora"))
    def interes_mora_fmt(self, obj):
        return f"${obj.valor_interes_mora:,.2f}"

    @admin.display(description=_("Valor a pagar"))
    def valor_a_pagar_fmt(self, obj):
        valor = obj.valor_a_pagar
        if valor > CERO:
            return format_html("<strong>{}</strong>", f"${valor:,.2f}")
        return f"${valor:,.2f}"

    @admin.display(description=_("Estado"), ordering="estado")
    def estado_badge(self, obj):
        clase = {
            obj.EstadoPago.PAGADO: VERDE,
            obj.EstadoPago.VENCIDO: ROJO,
            obj.EstadoPago.PARCIAL: AMBAR,
        }.get(obj.estado, GRIS)
        return format_html(BADGE, clase, obj.get_estado_display())

    @admin.display(description=_("Estado al día"))
    def estado_al_dia_badge(self, obj):
        if obj.tiene_vencidos:
            return format_html(BADGE, ROJO, obj.estado_al_dia_display)
        if obj.esta_pagado_completo:
            return format_html(BADGE, VERDE, _("Al día (100%)"))
        return format_html(BADGE, AMBAR, _("Al día"))

    @admin.display(description=_("Pagado %"))
    def porcentaje_pagado_fmt(self, obj):
        return f"{obj.porcentaje_pagado:.1f}%"

    @admin.display(description=_("Faltante %"))
    def porcentaje_faltante_fmt(self, obj):
        faltante = obj.porcentaje_faltante
        if faltante > Decimal("0.0"):
            return format_html("<strong>{}</strong>", f"{faltante:.1f}%")
        return "0.0%"


from django.contrib import admin
from unfold.admin import ModelAdmin
from unfold.decorators import display

from .models import DocumentoNormativo

from django.contrib import admin
from django.urls import NoReverseMatch, path, reverse
from django.utils.html import format_html
from unfold.admin import ModelAdmin
from unfold.decorators import display

from .models import DocumentoNormativo
from .views import pdf_documento_normativo


@admin.register(DocumentoNormativo)
class DocumentoNormativoAdmin(ModelAdmin):
    list_display = (
        "titulo",
        "tipo_badge",
        "edificio",
        "fecha_acta",
        "vigente",
        "actualizado_en",
        "accion_pdf",
    )
    list_filter = ("tipo_documento", "vigente", "edificio", "fecha_acta")
    search_fields = (
        "titulo",
        "edificio__nombre",
        "edificio__codigo",
        "quorum",
        "orden_del_dia",
        "compromisos",
    )
    autocomplete_fields = ("edificio",)
    readonly_fields = ("actualizado_en", "boton_pdf_form")
    date_hierarchy = "fecha_acta"

    fieldsets = (
        (
            "Información del documento",
            {
                "fields": (
                    "edificio",
                    "tipo_documento",
                    "titulo",
                    "vigente",
                    "boton_pdf_form",
                ),
            },
        ),
        (
            "Datos del acta",
            {
                "classes": ("documento-normativo-fieldset-acta",),
                "fields": (
                    ("fecha_acta", "quorum"),
                    "orden_del_dia",
                    "compromisos",
                ),
            },
        ),
        (
            "Auditoría",
            {
                "classes": ("collapse",),
                "fields": ("actualizado_en",),
            },
        ),
    )

    def get_urls(self):
        custom_urls = [
            path(
                "<int:pk>/pdf/",
                self.admin_site.admin_view(pdf_documento_normativo),
                name="building_admin_documento_normativo_pdf",
            ),
        ]
        return custom_urls + super().get_urls()

    def _pdf_url(self, obj):
        if not obj or not obj.pk:
            return None
        candidatos = [
            f"{self.admin_site.name}:building_admin_documento_normativo_pdf",
            "admin:building_admin_documento_normativo_pdf",
            "building_admin:documento_normativo_pdf",
            "building_admin_documento_normativo_pdf",
        ]
        for nombre in candidatos:
            try:
                return reverse(nombre, args=[obj.pk])
            except NoReverseMatch:
                continue
        return None

    @display(description="Tipo de documento", label=True)
    def tipo_badge(self, obj):
        return obj.get_tipo_documento_display()

    @display(description="PDF")
    def accion_pdf(self, obj):
        url = self._pdf_url(obj)
        if not url:
            return "—"
        return format_html(
            '<a href="{}" target="_blank" rel="noopener" '
            'class="inline-flex items-center gap-1 rounded-md border border-base-300 '
            'bg-base-50 px-2.5 py-1 text-xs font-medium text-primary-600 '
            'hover:bg-primary-50 dark:border-base-700 dark:bg-base-900 dark:text-primary-400">'
            "Descargar PDF</a>",
            url,
        )

    @display(description="Documento PDF")
    def boton_pdf_form(self, obj):
        if not obj or not obj.pk:
            return "Guarda el documento primero para habilitar la descarga del PDF."
        url = self._pdf_url(obj)
        if not url:
            return "Ruta PDF no disponible en este sitio."
        return format_html(
            '<a href="{}" target="_blank" rel="noopener" '
            'class="inline-flex items-center gap-2 rounded-lg bg-primary-600 px-4 py-2 '
            'text-sm font-semibold text-white shadow-sm hover:bg-primary-700">'
            "Descargar PDF</a>",
            url,
        )

    class Media:
        js = ("js/documento_normativo_admin.js",)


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


from decimal import Decimal

from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline

from .models import PresupuestoEdificio, RenglonPresupuestoEdificio


class RenglonPresupuestoEdificioInline(TabularInline):
    model = RenglonPresupuestoEdificio
    extra = 1
    fields = (
        "categoria",
        "rubro_mantenimiento",
        "rubro_servicio_basico",
        "rubro_servicio",
        "rubro_varios",
        "monto_usd",
        "notas",
    )
    ordering = ("categoria", "id")


@admin.register(PresupuestoEdificio)
class PresupuestoEdificioAdmin(ModelAdmin):
    list_display = (
        "edificio",
        "anio",
        "estado",
        "flujo_disponible_fmt",
        "caja_ahorro_fmt",
        "flujo_neto_fmt",
        "total_egresos_fmt",
        "resultado_badge",
        "actualizado_en",
    )
    list_filter = ("estado", "anio", "edificio")
    search_fields = ("edificio__nombre", "edificio__codigo", "anio", "observaciones")
    autocomplete_fields = ("edificio",)
    list_editable = ("estado",)
    inlines = [RenglonPresupuestoEdificioInline]
    readonly_fields = (
        "total_egresos_fmt",
        "caja_ahorro_fmt",
        "flujo_neto_fmt",
        "resultado_badge",
        "total_mantenimientos_fmt",
        "total_servicios_basicos_fmt",
        "total_servicios_fmt",
        "total_varios_fmt",
        "creado_en",
        "actualizado_en",
    )

    fieldsets = (
        (
            "Edificio y Período",
            {
                "fields": ("edificio", "anio", "estado", "observaciones"),
            },
        ),
        (
            "Flujo y Reserva de Ahorro (5%)",
            {
                "fields": (
                    "flujo_disponible_usd",
                    "caja_ahorro_fmt",
                    "flujo_neto_fmt",
                ),
            },
        ),
        (
            "Resumen de Egresos y Balance Anual",
            {
                "fields": (
                    "total_mantenimientos_fmt",
                    "total_servicios_basicos_fmt",
                    "total_servicios_fmt",
                    "total_varios_fmt",
                    "total_egresos_fmt",
                    "resultado_badge",
                ),
            },
        ),
        (
            "Auditoría",
            {
                "fields": ("creado_en", "actualizado_en"),
                "classes": ("collapse",),
            },
        ),
    )

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("edificio")
            .prefetch_related("renglones")
        )

    @admin.display(description=_("Flujo disponible"))
    def flujo_disponible_fmt(self, obj):
        return f"${obj.flujo_disponible_usd:,.2f}"

    @admin.display(description=_("Caja ahorro (5%)"))
    def caja_ahorro_fmt(self, obj):
        return f"${obj.caja_ahorro_usd:,.2f}"

    @admin.display(description=_("Flujo neto operativo"))
    def flujo_neto_fmt(self, obj):
        return f"${obj.flujo_neto_operativo_usd:,.2f}"

    @admin.display(description=_("Total egresos"))
    def total_egresos_fmt(self, obj):
        return format_html("<strong>{}</strong>", f"${obj.total_egresos_usd:,.2f}")

    @admin.display(description=_("Mantenimientos"))
    def total_mantenimientos_fmt(self, obj):
        total = obj.total_por_categoria(RenglonPresupuestoEdificio.Categoria.MANTENIMIENTOS)
        return f"${total:,.2f}"

    @admin.display(description=_("Servicios básicos"))
    def total_servicios_basicos_fmt(self, obj):
        total = obj.total_por_categoria(RenglonPresupuestoEdificio.Categoria.SERVICIOS_BASICOS)
        return f"${total:,.2f}"

    @admin.display(description=_("Servicios"))
    def total_servicios_fmt(self, obj):
        total = obj.total_por_categoria(RenglonPresupuestoEdificio.Categoria.SERVICIOS)
        return f"${total:,.2f}"

    @admin.display(description=_("Varios"))
    def total_varios_fmt(self, obj):
        total = obj.total_por_categoria(RenglonPresupuestoEdificio.Categoria.VARIOS)
        return f"${total:,.2f}"

    @admin.display(description=_("Balance"))
    def resultado_badge(self, obj):
        diff = obj.superavit_o_deficit_usd
        monto = f"${abs(diff):,.2f}"
        if diff > Decimal("0.00"):
            return format_html(
                '<span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300">Superávit {}</span>',
                monto,
            )
        if diff < Decimal("0.00"):
            return format_html(
                '<span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-300">Déficit {}</span>',
                monto,
            )
        return format_html(
            '<span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300">Equilibrio ($0.00)</span>'
        )


@admin.register(RenglonPresupuestoEdificio)
class RenglonPresupuestoEdificioAdmin(ModelAdmin):
    list_display = (
        "presupuesto",
        "categoria",
        "rubro_col",
        "monto_usd_fmt",
        "notas",
    )
    list_filter = ("categoria", "presupuesto__anio", "presupuesto__edificio")
    search_fields = (
        "presupuesto__edificio__nombre",
        "presupuesto__edificio__codigo",
        "notas",
    )
    autocomplete_fields = ("presupuesto",)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            "presupuesto", "presupuesto__edificio"
        )

    @admin.display(description=_("Rubro"))
    def rubro_col(self, obj):
        return obj.rubro_display

    @admin.display(description=_("Monto anual (USD)"))
    def monto_usd_fmt(self, obj):
        return f"${obj.monto_usd:,.2f}"


from django.contrib import admin
from django.urls import NoReverseMatch, path, reverse
from django.utils.html import format_html
from unfold.admin import ModelAdmin
from unfold.decorators import display

from .models import Comunicado
from .views import pdf_comunicado


@admin.register(Comunicado)
class ComunicadoAdmin(ModelAdmin):
    list_display = (
        "id",
        "tipo_badge",
        "edificio",
        "referencia_resumen",
        "fecha_emision",
        "estado_badge",
        "accion_pdf",
    )
    list_filter = ("tipo", "estado", "edificio", "fecha_emision")
    search_fields = (
        "edificio__nombre",
        "edificio__codigo",
        "periodo",
        "unidad__codigo",
        "propietario_nombre",
        "asunto",
    )
    autocomplete_fields = ("edificio", "unidad")
    readonly_fields = (
        "porcentaje_recaudacion",
        "boton_pdf_form",
        "creado_en",
        "actualizado_en",
    )
    date_hierarchy = "fecha_emision"

    fieldsets = (
        (
            "Configuración del comunicado",
            {
                "fields": (
                    "edificio",
                    "tipo",
                    "estado",
                    "fecha_emision",
                    "boton_pdf_form",
                ),
            },
        ),
        (
            "Datos de informe global y morosidad (General)",
            {
                "classes": ("comunicado-fieldset-general",),
                "fields": (
                    "periodo",
                    (
                        "total_facturado_usd",
                        "total_recaudado_usd",
                        "porcentaje_recaudacion",
                    ),
                    (
                        "unidades_morosas_count",
                        "total_morosidad_usd",
                        "meses_morosidad_acumulados",
                    ),
                    "unidades_morosas_detalle",
                ),
            },
        ),
        (
            "Datos del destinatario y mensaje (Particular)",
            {
                "classes": ("comunicado-fieldset-particular",),
                "fields": (
                    ("unidad", "propietario_nombre"),
                    "asunto",
                    "cuerpo",
                ),
            },
        ),
        (
            "Auditoría",
            {
                "classes": ("collapse",),
                "fields": ("creado_en", "actualizado_en"),
            },
        ),
    )

    def get_urls(self):
        custom_urls = [
            path(
                "<int:pk>/pdf/",
                self.admin_site.admin_view(pdf_comunicado),
                name="building_admin_comunicado_pdf",
            ),
        ]
        return custom_urls + super().get_urls()

    def _pdf_url(self, obj):
        if not obj or not obj.pk:
            return None
        candidatos = [
            f"{self.admin_site.name}:building_admin_comunicado_pdf",
            "admin:building_admin_comunicado_pdf",
            "building_admin:comunicado_pdf",
            "building_admin_comunicado_pdf",
        ]
        for nombre in candidatos:
            try:
                return reverse(nombre, args=[obj.pk])
            except NoReverseMatch:
                continue
        return None

    @display(description="Tipo", label=True)
    def tipo_badge(self, obj):
        return obj.get_tipo_display()

    @display(description="Estado", label=True)
    def estado_badge(self, obj):
        return obj.get_estado_display()

    @display(description="Referencia")
    def referencia_resumen(self, obj):
        if obj.tipo == Comunicado.Tipo.PARTICULAR:
            unidad = obj.unidad.codigo if obj.unidad else "Sin unidad"
            return f"{unidad} — {obj.asunto or 'Sin asunto'}"
        return f"Informe {obj.periodo or 's/p'}"

    @display(description="PDF")
    def accion_pdf(self, obj):
        url = self._pdf_url(obj)
        if not url:
            return "—"
        return format_html(
            '<a href="{}" target="_blank" rel="noopener" '
            'class="inline-flex items-center gap-1 rounded-md border border-base-300 '
            'bg-base-50 px-2.5 py-1 text-xs font-medium text-primary-600 '
            'hover:bg-primary-50 dark:border-base-700 dark:bg-base-900 dark:text-primary-400">'
            "Descargar PDF</a>",
            url,
        )

    @display(description="Documento PDF")
    def boton_pdf_form(self, obj):
        if not obj.pk:
            return "Guarda el comunicado primero para habilitar la descarga del PDF."
        url = self._pdf_url(obj)
        if not url:
            return "Ruta PDF no disponible en este sitio."
        return format_html(
            '<a href="{}" target="_blank" rel="noopener" '
            'class="inline-flex items-center gap-2 rounded-lg bg-primary-600 px-4 py-2 '
            'text-sm font-semibold text-white shadow-sm hover:bg-primary-700">'
            "Descargar PDF del comunicado</a>",
            url,
        )

    class Media:
        js = ("js/comunicado_admin.js",)


from decimal import Decimal
from django.contrib import admin, messages
from django.utils import timezone
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.decorators import display

from .models import EgresoEdificio


@admin.register(EgresoEdificio)
class EgresoEdificioAdmin(ModelAdmin):
    list_display = (
        "numero_comprobante",
        "proveedor_nombre",
        "edificio",
        "rubro_badge",
        "categoria",
        "fecha_emision",
        "periodo_fmt",
        "total_comprobante_fmt",
        "retenciones_fmt",
        "valor_neto_fmt",
        "estado_badge",
        "enlace_comprobante",
    )
    list_filter = (
        "estado",
        "categoria",
        "rubro",
        "tipo_comprobante",
        "metodo_pago",
        "periodo_anio",
        "periodo_mes",
        "edificio",
    )
    search_fields = (
        "numero_comprobante",
        "clave_acceso_sri",
        "proveedor_nombre",
        "proveedor_identificacion",
        "concepto",
        "referencia_pago",
        "edificio__nombre",
        "edificio__codigo",
    )
    autocomplete_fields = ("edificio", "orden_mantenimiento", "area_comun")
    date_hierarchy = "fecha_emision"
    readonly_fields = (
        "subtotal_total_fmt",
        "retenciones_fmt",
        "valor_neto_fmt",
        "enlace_comprobante_form",
        "creado_en",
        "actualizado_en",
    )
    actions = ("marcar_como_pagado", "marcar_como_anulado")

    fieldsets = (
        (
            _("Clasificación y ubicación"),
            {
                "fields": (
                    ("edificio", "categoria"),
                    ("rubro", "area_comun"),
                    "orden_mantenimiento",
                )
            },
        ),
        (
            _("Proveedor y comprobante"),
            {
                "fields": (
                    ("proveedor_nombre", "proveedor_identificacion"),
                    ("tipo_comprobante", "numero_comprobante"),
                    "clave_acceso_sri",
                    "concepto",
                    "observaciones",
                )
            },
        ),
        (
            _("Fechas y período contable"),
            {
                "fields": (
                    ("fecha_emision", "fecha_vencimiento", "fecha_pago"),
                    ("periodo_anio", "periodo_mes"),
                )
            },
        ),
        (
            _("Montos, IVA y retenciones"),
            {
                "fields": (
                    ("subtotal_gravado", "subtotal_cero", "iva_monto"),
                    ("retencion_fuente", "retencion_iva"),
                    (
                        "subtotal_total_fmt",
                        "retenciones_fmt",
                        "total_comprobante",
                        "valor_neto_fmt",
                    ),
                )
            },
        ),
        (
            _("Tesorería y soporte"),
            {
                "fields": (
                    ("estado", "metodo_pago", "referencia_pago"),
                    "archivo_comprobante",
                    "enlace_comprobante_form",
                )
            },
        ),
        (
            _("Auditoría"),
            {
                "classes": ("collapse",),
                "fields": ("creado_en", "actualizado_en"),
            },
        ),
    )

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("edificio", "area_comun", "orden_mantenimiento")
        )

    @display(description=_("Rubro"), label=True)
    def rubro_badge(self, obj):
        return obj.get_rubro_display()

    @admin.display(description=_("Período"))
    def periodo_fmt(self, obj):
        if not obj or not obj.periodo_anio or not obj.periodo_mes:
            return "—"
        return f"{obj.periodo_anio}-{obj.periodo_mes:02d}"

    @admin.display(description=_("Subtotal"))
    def subtotal_total_fmt(self, obj):
        if not obj or not obj.pk:
            return "—"
        return f"${obj.subtotal_total:,.2f}"

    @admin.display(description=_("Total Factura"))
    def total_comprobante_fmt(self, obj):
        if not obj or not obj.pk:
            return "—"
        return f"${(obj.total_comprobante or Decimal('0.00')):,.2f}"

    @admin.display(description=_("Retenciones"))
    def retenciones_fmt(self, obj):
        if not obj or not obj.pk:
            return "—"
        return f"${obj.total_retenciones:,.2f}"

    @admin.display(description=_("Neto a Pagar"))
    def valor_neto_fmt(self, obj):
        if not obj or not obj.pk:
            return "—"
        monto = f"${obj.valor_neto_a_pagar:,.2f}"
        return format_html("<strong>{}</strong>", monto)

    @display(description=_("Estado"), label=True)
    def estado_badge(self, obj):
        return obj.get_estado_display()

    @admin.display(description=_("Soporte"))
    def enlace_comprobante(self, obj):
        if not obj.archivo_comprobante:
            return "—"
        return format_html(
            '<a href="{}" target="_blank" rel="noopener" '
            'class="text-primary-600 underline text-xs font-medium">Ver archivo</a>',
            obj.archivo_comprobante.url,
        )

    @admin.display(description=_("Archivo adjunto"))
    def enlace_comprobante_form(self, obj):
        if not obj or not obj.pk:
            return _("Guarda el egreso primero para visualizar el archivo.")
        if not obj.archivo_comprobante:
            return _("Sin archivo adjunto.")
        return format_html(
            '<a href="{}" target="_blank" rel="noopener" '
            'class="inline-flex items-center gap-1 rounded-md border border-base-300 '
            'bg-base-50 px-3 py-1.5 text-xs font-medium text-primary-600 '
            'hover:bg-primary-50 dark:border-base-700 dark:bg-base-900 dark:text-primary-400">'
            "Abrir comprobante</a>",
            obj.archivo_comprobante.url,
        )

    @admin.action(description=_("Marcar egresos seleccionados como pagados"))
    def marcar_como_pagado(self, request, queryset):
        hoy = timezone.localdate()
        actualizados = 0
        for egreso in queryset.exclude(estado=EgresoEdificio.EstadoPago.ANULADO):
            egreso.estado = EgresoEdificio.EstadoPago.PAGADO
            if not egreso.fecha_pago:
                egreso.fecha_pago = hoy
            egreso.save()
            actualizados += 1
        self.message_user(
            request,
            _(f"Se marcaron {actualizados} egreso(s) como pagados."),
            level=messages.SUCCESS,
        )

    @admin.action(description=_("Marcar egresos seleccionados como anulados"))
    def marcar_como_anulado(self, request, queryset):
        actualizados = queryset.update(estado=EgresoEdificio.EstadoPago.ANULADO)
        self.message_user(
            request,
            _(f"Se anularon {actualizados} egreso(s)."),
            level=messages.WARNING,
        )
