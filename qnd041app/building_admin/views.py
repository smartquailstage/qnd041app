from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from django.urls import NoReverseMatch, reverse
import base64
from django.contrib.staticfiles import finders

import base64
from decimal import Decimal
import io

from django.db.models import F, Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
import qrcode
import weasyprint

from .models import (
    CargoAlicuota,
    ControlInsumoMensual,
    Edificio,
    OrdenMantenimiento,
    RegistroLimpieza,
)

import base64
import io
from decimal import Decimal

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import qrcode
import seaborn as sns
import weasyprint
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import F, Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string



# views.py
from django.shortcuts import redirect, render
from django.utils import timezone
from .models import Edificio



@staff_member_required
def seleccionar_reporte_mensual(request):
    context = {
        **admin.site.each_context(request),
        "title": "Administración de Edificios",
        "modulo": "Entornos",
    }

    edificios = Edificio.objects.filter(activo=True).order_by("nombre")
    periodo_defecto = timezone.now().strftime("%Y-%m")

    if request.method == "POST":
        pk = request.POST.get("edificio_id")
        periodo = request.POST.get("periodo") or periodo_defecto
        if pk:
            return redirect(
                "building_admin:pdf_reporte_mensual_edificio",
                pk=pk,
                periodo=periodo,
            )

    context.update(
        {
            "edificios": edificios,
            "periodo_defecto": periodo_defecto,
        }
    )

    return render(
        request,
        "reportes/seleccionar_reporte_mensual.html",
        context,
    )






def _fig_to_base64_uri(fig, dpi=180):
    buf = io.BytesIO()
    fig.savefig(buf, format="PNG", dpi=dpi, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    buf.seek(0)
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def _construir_graficos_y_analitica(
    edificio,
    periodo,
    resumen_cargos,
    resumen_mantenimientos,
    resumen_insumos,
    resumen_limpiezas,
    total_egresos_mes,
    cargos_qs,
    insumos_qs,
):
    sns.set_theme(style="whitegrid", context="notebook")
    palette = sns.color_palette("slate", 4) if "slate" in sns.palettes.SEABORN_PALETTES else ["#1e293b", "#334155", "#0f766e", "#b45309"]

    # Vectores NumPy para analítica estadística
    montos_cargos = np.array(
        [
            float((c.monto_alicuota or Decimal("0")) + (c.monto_expensas_extra or Decimal("0")))
            for c in cargos_qs
        ],
        dtype=np.float64,
    )
    gastos_insumos = np.array(
        [float(i.monto_gasto_variable or Decimal("0")) for i in insumos_qs],
        dtype=np.float64,
    )

    facturado_f = float(resumen_cargos["total_facturado"])
    recaudado_f = float(resumen_cargos["total_pagado"])
    pendiente_f = float(resumen_cargos["saldo_pendiente"])
    egresos_f = float(total_egresos_mes)
    est_mant_f = float(resumen_mantenimientos["costo_estimado"])
    real_mant_f = float(resumen_mantenimientos["costo_real"])
    var_ins_f = float(resumen_insumos["total_gasto_variable"])
    prorr_ins_f = float(resumen_insumos["total_prorrateable"])

    tasa_recaudacion_pct = round((recaudado_f / facturado_f) * 100.0, 1) if facturado_f > 0 else 0.0
    cobertura_egresos_pct = round((recaudado_f / egresos_f) * 100.0, 1) if egresos_f > 0 else 0.0
    desvio_mant_pct = (
        round(((real_mant_f - est_mant_f) / est_mant_f) * 100.0, 1) if est_mant_f > 0 else 0.0
    )
    pct_prorrateable = round((prorr_ins_f / var_ins_f) * 100.0, 1) if var_ins_f > 0 else 0.0

    mediana_cargo = float(np.median(montos_cargos)) if montos_cargos.size > 0 else 0.0
    p90_cargo = float(np.percentile(montos_cargos, 90)) if montos_cargos.size > 0 else 0.0
    promedio_insumo = float(np.mean(gastos_insumos)) if gastos_insumos.size > 0 else 0.0

    analitica = {
        "tasa_recaudacion_pct": tasa_recaudacion_pct,
        "cobertura_egresos_pct": cobertura_egresos_pct,
        "desvio_mant_pct": desvio_mant_pct,
        "pct_prorrateable": pct_prorrateable,
        "mediana_cargo": round(mediana_cargo, 2),
        "p90_cargo": round(p90_cargo, 2),
        "promedio_insumo": round(promedio_insumo, 2),
    }

    # 1. Gráfico financiero: Facturado vs Recaudado vs Pendiente vs Egresos del mes
    fig1, ax1 = plt.subplots(figsize=(7.5, 3.4))
    cats_fin = ["Facturado", "Recaudado", "Pendiente", "Egresos Mes"]
    vals_fin = np.array([facturado_f, recaudado_f, pendiente_f, egresos_f], dtype=np.float64)
    sns.barplot(x=cats_fin, y=vals_fin, ax=ax1, hue=cats_fin, legend=False, palette=palette)
    ax1.set_title(f"Balance Financiero y Egresos — {edificio.codigo} ({periodo})", fontsize=10, fontweight="bold")
    ax1.set_ylabel("Monto ($)", fontsize=8.5)
    ax1.tick_params(axis="both", labelsize=8)
    for bar, val in zip(ax1.patches, vals_fin):
        ax1.text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height(),
            f"${val:,.2f}",
            ha="center",
            va="bottom",
            fontsize=7.5,
        )
    chart_finanzas_uri = _fig_to_base64_uri(fig1)

    # 2. Gráfico operativo: Mantenimientos (Estimado vs Real) y Limpiezas por estado
    fig2, (ax2a, ax2b) = plt.subplots(1, 2, figsize=(7.8, 3.2))

    etiquetas_costos = ["Mant. Estimado", "Mant. Real", "Insumos/Var.", "Prorrateable"]
    valores_costos = np.array([est_mant_f, real_mant_f, var_ins_f, prorr_ins_f], dtype=np.float64)
    sns.barplot(
        x=etiquetas_costos,
        y=valores_costos,
        ax=ax2a,
        hue=etiquetas_costos,
        legend=False,
        palette=palette,
    )
    ax2a.set_title("Costos Operativos ($)", fontsize=9.5, fontweight="bold")
    ax2a.tick_params(axis="x", labelsize=7, rotation=15)
    ax2a.tick_params(axis="y", labelsize=7.5)

    estados_limp = ["Completadas", "Observadas", "Programadas"]
    conteos_limp = np.array(
        [
            resumen_limpiezas["completadas"],
            resumen_limpiezas["observadas"],
            resumen_limpiezas["programadas"],
        ],
        dtype=np.float64,
    )
    sns.barplot(
        x=estados_limp,
        y=conteos_limp,
        ax=ax2b,
        hue=estados_limp,
        legend=False,
        palette=palette[:3],
    )
    ax2b.set_title("Limpiezas Áreas Comunes", fontsize=9.5, fontweight="bold")
    ax2b.set_ylabel("Registros", fontsize=8)
    ax2b.tick_params(axis="both", labelsize=7.5)
    for bar, val in zip(ax2b.patches, conteos_limp):
        ax2b.text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height(),
            f"{int(val)}",
            ha="center",
            va="bottom",
            fontsize=7.5,
        )

    fig2.tight_layout()
    chart_operativo_uri = _fig_to_base64_uri(fig2)

    # 3. Distribución estadística de cargos por unidad (NumPy + Seaborn)
    chart_distribucion_uri = None
    if montos_cargos.size >= 2:
        fig3, ax3 = plt.subplots(figsize=(7.5, 3.0))
        sns.histplot(montos_cargos, bins=min(10, max(3, int(np.sqrt(montos_cargos.size)) + 1)), kde=True, ax=ax3)
        ax3.axvline(mediana_cargo, linestyle="--", linewidth=1.2, label=f"Mediana: ${mediana_cargo:,.2f}")
        ax3.axvline(p90_cargo, linestyle=":", linewidth=1.2, label=f"P90: ${p90_cargo:,.2f}")
        ax3.set_title("Distribución de Cargos Facturados por Unidad", fontsize=9.5, fontweight="bold")
        ax3.set_xlabel("Cargo Total ($)", fontsize=8)
        ax3.set_ylabel("Unidades", fontsize=8)
        ax3.tick_params(axis="both", labelsize=7.5)
        ax3.legend(fontsize=7.5)
        chart_distribucion_uri = _fig_to_base64_uri(fig3)

    graficos = {
        "finanzas": chart_finanzas_uri,
        "operativo": chart_operativo_uri,
        "distribucion_cargos": chart_distribucion_uri,
    }
    return analitica, graficos


import base64
import io
from decimal import Decimal, ROUND_HALF_UP

import qrcode
import weasyprint
from django.apps import apps
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import ObjectDoesNotExist
from django.db.models import (
    Count,
    DecimalField,
    ExpressionWrapper,
    F,
    IntegerField,
    Q,
    Sum,
    Value,
)
from django.db.models.functions import Coalesce, Greatest
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string


from .models import (
    AreaComun,
    CargoAlicuota,
    ControlInsumoMensual,
    Edificio,
    EgresoEdificio,
    OrdenMantenimiento,
    PresupuestoEdificio,
    RegistroLimpieza,
    RenglonPresupuestoEdificio,
    Unidad,
)


from .models import (
    CargoAlicuota,
    ControlInsumoMensual,
    Edificio,
    OrdenMantenimiento,
    PresupuestoEdificio,
    RegistroLimpieza,
    RenglonPresupuestoEdificio,
    Unidad,
)

CERO = Decimal("0.00")
DOS_DECIMALES = Decimal("0.01")


def _redondear_usd(valor: Decimal | None) -> Decimal:
    return (valor or CERO).quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)


def _pct(parte: Decimal, total: Decimal) -> float:
    if total and total > CERO:
        return round(float((parte / total) * Decimal("100")), 1)
    return 0.0


def _parsear_periodo(periodo: str) -> tuple[int, int]:
    partes = periodo.split("-")
    if len(partes) != 2 or not (partes[0].isdigit() and partes[1].isdigit()):
        raise Http404("Formato de período inválido. Use YYYY-MM.")
    anio, mes = int(partes[0]), int(partes[1])
    if not (1 <= mes <= 12):
        raise Http404("Mes fuera de rango en el período.")
    return anio, mes


def _resolver_convenio(unidad: Unidad, cargo: CargoAlicuota | None, convenios_por_unidad: dict[int, str]) -> tuple[bool, str]:
    if unidad.id in convenios_por_unidad:
        detalle = convenios_por_unidad[unidad.id]
        return True, f"Sí ({detalle})" if detalle and detalle != "Vigente" else "Sí"

    for obj in (cargo, unidad):
        if obj is None:
            continue
        for attr in ("tiene_convenio_pago", "convenio_pago_activo", "en_convenio"):
            if hasattr(obj, attr) and bool(getattr(obj, attr)):
                return True, "Sí"
        try:
            if getattr(obj, "convenio_pago", None):
                return True, "Sí"
        except ObjectDoesNotExist:
            pass

    return False, "No"


@staff_member_required
def pdf_reporte_mensual_edificio(request, pk, periodo):
    """
    Genera un reporte PDF con métricas, analítica, gráficos, morosidad,
    ejecución presupuestaria anual, detalle de egresos y hoja de pago de expensas.
    """
    edificio = get_object_or_404(Edificio, pk=pk)
    anio, mes = _parsear_periodo(periodo)

    # 1. Limpiezas del mes
    limpiezas_qs = RegistroLimpieza.objects.filter(
        area_comun__edificio=edificio,
        fecha_ejecucion__year=anio,
        fecha_ejecucion__month=mes,
    )
    agg_limp = limpiezas_qs.aggregate(
        total=Count("id"),
        completadas=Count("id", filter=Q(estado=RegistroLimpieza.Estado.COMPLETADA)),
        observadas=Count("id", filter=Q(estado=RegistroLimpieza.Estado.OBSERVADA)),
        programadas=Count("id", filter=Q(estado=RegistroLimpieza.Estado.PROGRAMADA)),
    )
    resumen_limpiezas = {
        "total": agg_limp["total"] or 0,
        "completadas": agg_limp["completadas"] or 0,
        "observadas": agg_limp["observadas"] or 0,
        "programadas": agg_limp["programadas"] or 0,
    }

    # 2. Mantenimientos del mes (programados o cerrados en el período)
    mantenimientos_qs = OrdenMantenimiento.objects.filter(edificio=edificio).filter(
        Q(fecha_programada__year=anio, fecha_programada__month=mes)
        | Q(fecha_cierre__year=anio, fecha_cierre__month=mes)
    )
    agg_mant = mantenimientos_qs.aggregate(
        total=Count("id"),
        cerrados=Count("id", filter=Q(estado=OrdenMantenimiento.Estado.CERRADO)),
        en_proceso=Count("id", filter=Q(estado=OrdenMantenimiento.Estado.EN_PROCESO)),
        pendientes=Count("id", filter=Q(estado=OrdenMantenimiento.Estado.PENDIENTE)),
        total_estimado=Sum("costo_estimado"),
        total_real=Sum("costo_real"),
    )
    resumen_mantenimientos = {
        "total": agg_mant["total"] or 0,
        "cerrados": agg_mant["cerrados"] or 0,
        "en_proceso": agg_mant["en_proceso"] or 0,
        "pendientes": agg_mant["pendientes"] or 0,
        "costo_estimado": _redondear_usd(agg_mant["total_estimado"]),
        "costo_real": _redondear_usd(agg_mant["total_real"]),
    }

    # 3. Insumos y gastos variables del período
    insumos_qs = ControlInsumoMensual.objects.select_related(
        "insumo", "insumo__area_comun", "orden_mantenimiento"
    ).filter(
        insumo__edificio=edificio,
        periodo=periodo,
    )
    agg_insumos = insumos_qs.aggregate(
        items=Count("id"),
        total_gasto_variable=Sum("monto_gasto_variable"),
        total_prorrateable=Sum(
            "monto_gasto_variable",
            filter=Q(insumo__prorrateable_alicuota=True),
        ),
        bajo_stock_count=Sum(
            1,
            filter=Q(stock_final__lt=F("insumo__stock_minimo")),
            output_field=IntegerField(),
        ),
    )
    resumen_insumos = {
        "items": agg_insumos["items"] or 0,
        "total_gasto_variable": _redondear_usd(agg_insumos["total_gasto_variable"]),
        "total_prorrateable": _redondear_usd(agg_insumos["total_prorrateable"]),
        "bajo_stock": agg_insumos["bajo_stock_count"] or 0,
    }

    # 3b. Egresos facturados del período (excluyendo anulados en totales operativos)
    egresos_qs = (
        EgresoEdificio.objects.select_related("area_comun", "orden_mantenimiento")
        .filter(
            edificio=edificio,
            periodo_anio=anio,
            periodo_mes=mes,
        )
        .order_by("-fecha_emision", "-id")
    )
    egresos_validos_qs = egresos_qs.exclude(estado=EgresoEdificio.EstadoPago.ANULADO)

    retenciones_expr = ExpressionWrapper(
        F("retencion_fuente") + F("retencion_iva"),
        output_field=DecimalField(max_digits=14, decimal_places=2),
    )
    neto_expr = Greatest(
        ExpressionWrapper(
            F("total_comprobante") - F("retencion_fuente") - F("retencion_iva"),
            output_field=DecimalField(max_digits=14, decimal_places=2),
        ),
        Value(CERO, output_field=DecimalField(max_digits=14, decimal_places=2)),
    )

    agg_egresos = egresos_validos_qs.aggregate(
        total_comprobantes=Count("id"),
        pagados_count=Count(
            "id", filter=Q(estado=EgresoEdificio.EstadoPago.PAGADO)
        ),
        pendientes_count=Count(
            "id", filter=Q(estado=EgresoEdificio.EstadoPago.PENDIENTE)
        ),
        subtotal_gravado=Sum("subtotal_gravado"),
        subtotal_cero=Sum("subtotal_cero"),
        iva_total=Sum("iva_monto"),
        total_bruto=Sum("total_comprobante"),
        total_retenciones=Sum(retenciones_expr),
        total_neto=Sum(neto_expr),
        total_ordinario=Sum(
            neto_expr,
            filter=Q(categoria=EgresoEdificio.CategoriaEgreso.ORDINARIO),
        ),
        total_extraordinario=Sum(
            neto_expr,
            filter=Q(categoria=EgresoEdificio.CategoriaEgreso.EXTRAORDINARIO),
        ),
        total_fondo_reserva=Sum(
            neto_expr,
            filter=Q(categoria=EgresoEdificio.CategoriaEgreso.FONDO_RESERVA),
        ),
    )

    etiquetas_rubro = dict(EgresoEdificio.RubroEgreso.choices)
    egresos_por_rubro_rows = (
        egresos_validos_qs.values("rubro")
        .annotate(
            cantidad=Count("id"),
            bruto=Sum("total_comprobante"),
            retenciones=Sum(retenciones_expr),
            neto=Sum(neto_expr),
        )
        .order_by("-neto", "rubro")
    )
    egresos_por_rubro = [
        {
            "codigo": row["rubro"],
            "rubro": etiquetas_rubro.get(row["rubro"], row["rubro"]),
            "cantidad": row["cantidad"] or 0,
            "bruto": _redondear_usd(row["bruto"]),
            "retenciones": _redondear_usd(row["retenciones"]),
            "neto": _redondear_usd(row["neto"]),
        }
        for row in egresos_por_rubro_rows
    ]

    resumen_egresos = {
        "total_comprobantes": agg_egresos["total_comprobantes"] or 0,
        "anulados": egresos_qs.filter(
            estado=EgresoEdificio.EstadoPago.ANULADO
        ).count(),
        "pagados": agg_egresos["pagados_count"] or 0,
        "pendientes": agg_egresos["pendientes_count"] or 0,
        "subtotal_gravado": _redondear_usd(agg_egresos["subtotal_gravado"]),
        "subtotal_cero": _redondear_usd(agg_egresos["subtotal_cero"]),
        "iva_total": _redondear_usd(agg_egresos["iva_total"]),
        "total_bruto": _redondear_usd(agg_egresos["total_bruto"]),
        "total_retenciones": _redondear_usd(agg_egresos["total_retenciones"]),
        "total_neto": _redondear_usd(agg_egresos["total_neto"]),
        "total_ordinario": _redondear_usd(agg_egresos["total_ordinario"]),
        "total_extraordinario": _redondear_usd(agg_egresos["total_extraordinario"]),
        "total_fondo_reserva": _redondear_usd(agg_egresos["total_fondo_reserva"]),
        "por_rubro": egresos_por_rubro,
    }

    # 4. Cargos, recaudación y morosidad por unidad del edificio en el período
    cargos_qs = CargoAlicuota.objects.select_related("unidad").filter(
        unidad__edificio=edificio,
        periodo=periodo,
    )
    saldo_unidad_expr = Greatest(
        ExpressionWrapper(
            F("monto_alicuota")
            + F("monto_expensas_extra")
            + F("saldo_pendiente_anterior")
            - F("monto_pagado"),
            output_field=DecimalField(max_digits=14, decimal_places=2),
        ),
        Value(CERO, output_field=DecimalField(max_digits=14, decimal_places=2)),
    )
    agg_cargos = cargos_qs.aggregate(
        unidades_facturadas=Count("id"),
        total_alicuota=Sum("monto_alicuota"),
        total_extra=Sum("monto_expensas_extra"),
        total_saldo_anterior=Sum("saldo_pendiente_anterior"),
        total_pagado=Sum("monto_pagado"),
        total_morosidad=Sum(saldo_unidad_expr),
        total_meses_atrasados=Sum("meses_morosidad"),
        unidades_con_morosidad=Count(
            "id",
            filter=Q(meses_morosidad__gt=0) | Q(estado=CargoAlicuota.EstadoPago.VENCIDO),
        ),
        pagados=Count("id", filter=Q(estado=CargoAlicuota.EstadoPago.PAGADO)),
        vencidos=Count("id", filter=Q(estado=CargoAlicuota.EstadoPago.VENCIDO)),
    )
    ord_facturado = _redondear_usd(agg_cargos["total_alicuota"])
    extra_facturado = _redondear_usd(agg_cargos["total_extra"])
    saldo_anterior_total = _redondear_usd(agg_cargos["total_saldo_anterior"])
    monto_pagado = _redondear_usd(agg_cargos["total_pagado"])
    total_facturado = _redondear_usd(ord_facturado + extra_facturado)
    total_exigible = _redondear_usd(total_facturado + saldo_anterior_total)
    total_morosidad = _redondear_usd(agg_cargos["total_morosidad"])
    total_meses_atrasados = agg_cargos["total_meses_atrasados"] or 0

    if total_facturado > CERO and monto_pagado > CERO:
        proporcion_pagada = min(monto_pagado / total_facturado, Decimal("1.00"))
        ord_recaudado = ord_facturado * proporcion_pagada
        extra_recaudado = extra_facturado * proporcion_pagada
    else:
        ord_recaudado = CERO
        extra_recaudado = CERO

    ingresos_varios = max(monto_pagado - total_exigible, CERO)

    resumen_cargos = {
        "unidades_facturadas": agg_cargos["unidades_facturadas"] or 0,
        "total_facturado": total_facturado,
        "total_saldo_anterior": saldo_anterior_total,
        "total_exigible": total_exigible,
        "total_ordinarias": ord_facturado,
        "total_extraordinarias": extra_facturado,
        "total_pagado": monto_pagado,
        "saldo_pendiente": total_morosidad,
        "total_morosidad": total_morosidad,
        "total_meses_atrasados": total_meses_atrasados,
        "unidades_con_morosidad": agg_cargos["unidades_con_morosidad"] or 0,
        "pagados": agg_cargos["pagados"] or 0,
        "vencidos": agg_cargos["vencidos"] or 0,
    }

    # 4b. Hoja de detalle de pago de expensas por unidad
    cargos_por_unidad = {cargo.unidad_id: cargo for cargo in cargos_qs}
    unidades_edificio = list(
        Unidad.objects.filter(edificio=edificio).order_by("codigo")
    )

    convenios_por_unidad: dict[int, str] = {}
    try:
        ConvenioPago = apps.get_model("building_admin", "ConvenioPago")
        if ConvenioPago is not None:
            convenios_qs = ConvenioPago.objects.filter(unidad__edificio=edificio)
            if hasattr(ConvenioPago, "activo"):
                convenios_qs = convenios_qs.filter(activo=True)
            elif hasattr(ConvenioPago, "estado"):
                convenios_qs = convenios_qs.exclude(
                    estado__in=["cancelado", "incumplido", "cerrado"]
                )
            for conv in convenios_qs.order_by("-id"):
                if conv.unidad_id not in convenios_por_unidad:
                    convenios_por_unidad[conv.unidad_id] = (
                        getattr(conv, "codigo", "") or "Vigente"
                    )
    except LookupError:
        pass

    detalle_expensas = []
    total_deuda_detalle = CERO
    unidades_con_convenio = 0

    for unidad in unidades_edificio:
        cargo = cargos_por_unidad.get(unidad.id)
        if cargo is not None:
            saldo_deuda = _redondear_usd(cargo.saldo_pendiente)
            estado_label = cargo.get_estado_display()
            estado_codigo = cargo.estado
            meses_mora = cargo.meses_morosidad or 0
            monto_pagado_u = _redondear_usd(cargo.monto_pagado)
        else:
            saldo_deuda = CERO
            estado_label = "Sin cargo"
            estado_codigo = "sin_cargo"
            meses_mora = 0
            monto_pagado_u = CERO

        tiene_convenio, convenio_display = _resolver_convenio(
            unidad, cargo, convenios_por_unidad
        )
        if tiene_convenio:
            unidades_con_convenio += 1

        total_deuda_detalle += saldo_deuda
        propietario = (getattr(unidad, "propietario_nombre", "") or "").strip() or "No registrado"
        contacto = (getattr(unidad, "telefono_contacto", "") or "").strip() or "—"

        detalle_expensas.append(
            {
                "unidad": unidad.codigo,
                "piso_o_torre": unidad.piso_o_torre or "—",
                "propietario": propietario,
                "contacto": contacto,
                "estado": estado_label,
                "estado_codigo": estado_codigo,
                "meses_morosidad": meses_mora,
                "monto_pagado": monto_pagado_u,
                "saldo_deuda": saldo_deuda,
                "tiene_convenio": tiene_convenio,
                "convenio_display": convenio_display,
            }
        )

    resumen_detalle_expensas = {
        "total_unidades": len(detalle_expensas),
        "total_deuda": _redondear_usd(total_deuda_detalle),
        "unidades_con_convenio": unidades_con_convenio,
    }

    # 5. Presupuesto anual del edificio y ejecución acumulada del año
    presupuesto = (
        PresupuestoEdificio.objects.prefetch_related("renglones")
        .filter(edificio=edificio, anio=anio)
        .first()
    )

    agg_mant_anio = (
        OrdenMantenimiento.objects.filter(edificio=edificio)
        .filter(
            Q(fecha_cierre__year=anio)
            | Q(fecha_cierre__isnull=True, fecha_programada__year=anio)
        )
        .aggregate(total=Sum(Coalesce("costo_real", "costo_estimado")))
    )
    mant_ejecutado_anio = _redondear_usd(agg_mant_anio["total"])

    agg_insumos_anio = ControlInsumoMensual.objects.filter(
        insumo__edificio=edificio,
        periodo__startswith=f"{anio}-",
    ).aggregate(total=Sum("monto_gasto_variable"))
    insumos_ejecutado_anio = _redondear_usd(agg_insumos_anio["total"])

    agg_egresos_anio = (
        EgresoEdificio.objects.filter(edificio=edificio, periodo_anio=anio)
        .exclude(estado=EgresoEdificio.EstadoPago.ANULADO)
        .aggregate(total=Sum(neto_expr))
    )
    egresos_ejecutado_anio = _redondear_usd(agg_egresos_anio["total"])

    ejecutado_anio = _redondear_usd(
        mant_ejecutado_anio + insumos_ejecutado_anio + egresos_ejecutado_anio
    )

    if presupuesto:
        renglones_lista = list(presupuesto.renglones.all())
        total_presupuesto_anio = _redondear_usd(
            sum((r.monto_usd or CERO) for r in renglones_lista)
        )
        flujo_disponible_anio = _redondear_usd(presupuesto.flujo_disponible_usd)
        caja_ahorro_anio = presupuesto.caja_ahorro_usd
        flujo_neto_anio = presupuesto.flujo_neto_operativo_usd
        estado_presupuesto = presupuesto.get_estado_display()

        totales_categoria = {
            cat: _redondear_usd(
                sum(
                    (r.monto_usd or CERO)
                    for r in renglones_lista
                    if r.categoria == cat
                )
            )
            for cat in (
                RenglonPresupuestoEdificio.Categoria.MANTENIMIENTOS,
                RenglonPresupuestoEdificio.Categoria.SERVICIOS_BASICOS,
                RenglonPresupuestoEdificio.Categoria.SERVICIOS,
                RenglonPresupuestoEdificio.Categoria.VARIOS,
            )
        }
    else:
        renglones_lista = []
        total_presupuesto_anio = CERO
        flujo_disponible_anio = CERO
        caja_ahorro_anio = CERO
        flujo_neto_anio = CERO
        estado_presupuesto = "Sin presupuesto"
        totales_categoria = {
            "mantenimientos": CERO,
            "servicios_basicos": CERO,
            "servicios": CERO,
            "varios": CERO,
        }

    saldo_presupuesto_anio = _redondear_usd(total_presupuesto_anio - ejecutado_anio)
    pct_presupuesto_ejecutado = _pct(ejecutado_anio, total_presupuesto_anio)

    # Cruce mensual de mantenimiento por rubro vs. presupuesto anual del rubro
    mant_mes_por_rubro = {
        row["rubro"]: _redondear_usd(row["total"])
        for row in mantenimientos_qs.values("rubro").annotate(
            total=Sum(Coalesce("costo_real", "costo_estimado"))
        )
    }
    presupuesto_mant_por_rubro = {
        r.rubro_mantenimiento: _redondear_usd(r.monto_usd)
        for r in renglones_lista
        if r.categoria == RenglonPresupuestoEdificio.Categoria.MANTENIMIENTOS
    }
    comparativa_rubros_mant = []
    for codigo, etiqueta in RenglonPresupuestoEdificio.RubroMantenimiento.choices:
        ppto = presupuesto_mant_por_rubro.get(codigo, CERO)
        ejec_mes = mant_mes_por_rubro.get(codigo, CERO)
        if ppto > CERO or ejec_mes > CERO:
            comparativa_rubros_mant.append(
                {
                    "codigo": codigo,
                    "rubro": etiqueta,
                    "presupuesto_anual": ppto,
                    "ejecutado_mes": ejec_mes,
                    "pct_mes_sobre_anual": _pct(ejec_mes, ppto),
                }
            )

    resumen_presupuesto = {
        "anio": anio,
        "existe": presupuesto is not None,
        "estado": estado_presupuesto,
        "flujo_disponible_usd": flujo_disponible_anio,
        "caja_ahorro_usd": caja_ahorro_anio,
        "flujo_neto_operativo_usd": flujo_neto_anio,
        "total_presupuesto_usd": total_presupuesto_anio,
        "mantenimientos_ejecutado_anio": mant_ejecutado_anio,
        "insumos_ejecutado_anio": insumos_ejecutado_anio,
        "egresos_ejecutado_anio": egresos_ejecutado_anio,
        "total_ejecutado_anio": ejecutado_anio,
        "saldo_disponible_anio": saldo_presupuesto_anio,
        "pct_ejecutado": pct_presupuesto_ejecutado,
        "por_categoria": totales_categoria,
        "comparativa_rubros_mant": comparativa_rubros_mant,
    }

    total_egresos_mes = _redondear_usd(
        resumen_mantenimientos["costo_real"]
        + resumen_insumos["total_gasto_variable"]
        + resumen_egresos["total_neto"]
    )

    analitica, graficos = _construir_graficos_y_analitica(
        edificio=edificio,
        periodo=periodo,
        resumen_cargos=resumen_cargos,
        resumen_mantenimientos=resumen_mantenimientos,
        resumen_insumos=resumen_insumos,
        resumen_limpiezas=resumen_limpiezas,
        total_egresos_mes=total_egresos_mes,
        cargos_qs=cargos_qs,
        insumos_qs=insumos_qs,
    )

    metricas = {
        "periodo": periodo,
        "limpiezas": resumen_limpiezas,
        "mantenimientos": resumen_mantenimientos,
        "insumos": resumen_insumos,
        "egresos": resumen_egresos,
        "cargos": resumen_cargos,
        "presupuesto": resumen_presupuesto,
        "total_morosidad": total_morosidad,
        "total_meses_atrasados": total_meses_atrasados,
        "total_egresos_mes": total_egresos_mes,
        "analitica": analitica,
        "ingresos_varios": ingresos_varios,
        "pct_ordinarias": _pct(ord_recaudado, ord_facturado),
        "pct_extraordinarias": _pct(extra_recaudado, extra_facturado),
    }

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=3,
        border=4,
    )
    qr_data = (
        f"REPORTE-MENSUAL | Edificio: {edificio.codigo} ({edificio.nombre}) | "
        f"Periodo: {periodo} | "
        f"Ppto {anio}: {total_presupuesto_anio} ({pct_presupuesto_ejecutado}% ej.) | "
        f"Morosidad: {total_morosidad} ({total_meses_atrasados} m) | "
        f"Insumos/Var: {resumen_insumos['total_gasto_variable']} | "
        f"Egresos Neto: {resumen_egresos['total_neto']} | "
        f"Mant. Real: {resumen_mantenimientos['costo_real']} | "
        f"Recaudado: {resumen_cargos['total_pagado']}"
    )
    qr.add_data(qr_data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    qr_url = f"data:image/png;base64,{base64.b64encode(buffer.getvalue()).decode()}"

        # Logo incrustado en base64
    ruta_logo = finders.find("css/img/homedetail.png")
    logo_url = ""
    if ruta_logo:
        with open(ruta_logo, "rb") as f:
            logo_url = f"data:image/png;base64,{base64.b64encode(f.read()).decode()}"

    html = render_to_string(
        "reportes/resumen_mensual.html",
        {
            "edificio": edificio,
            "periodo": periodo,
            "presupuesto": presupuesto,
            "metricas": metricas,
            "graficos": graficos,
            "insumos_detalle": insumos_qs,
            "egresos_detalle": egresos_qs,
            "mantenimientos_detalle": mantenimientos_qs,
            "detalle_expensas": detalle_expensas,
            "resumen_detalle_expensas": resumen_detalle_expensas,
            "qr_url": qr_url,
            "logo_url": logo_url,
        },
        request=request,
    )

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = (
        f'attachment; filename="ReporteMensual_{edificio.codigo}_{periodo}.pdf"'
    )

    weasyprint.HTML(
        string=html,
        base_url=request.build_absolute_uri("/"),
    ).write_pdf(
        response,
        stylesheets=[weasyprint.CSS(filename=finders.find("css/pdf2.css"))],
        presentational_hints=True,
    )

    return response


@staff_member_required
def proyectos(request):
    context = {
        **admin.site.each_context(request),  # Mantiene el contexto global del admin (barra lateral, usuario, etc.)
        "title": "Administracion de Edificios",
        "modulo": "Entornos",
    }
    return render(request, "admin/proyectos/proyectos.html", context)


def _safe_reverse(view_name):
    try:
        return reverse(view_name)
    except NoReverseMatch:
        return "#"


@staff_member_required
def building_admin_dashboard(request):
    context = {
        **admin.site.each_context(request),
        "title": "Dashboard Gestión de Edificios",
        "modulo": "SmartBuildingAdmin",
        "urls": {
            "admin_index": _safe_reverse("admin:index"),
            "edificios": _safe_reverse("admin:building_admin_edificio_changelist"),
            "areas_comunes": _safe_reverse("admin:building_admin_areacomun_changelist"),
            "limpieza": _safe_reverse("admin:building_admin_registrolimpieza_changelist"),
            "mantenimiento": _safe_reverse("admin:building_admin_ordenmantenimiento_changelist"),
            "unidades": _safe_reverse("admin:building_admin_unidad_changelist"),
            "alicuotas": _safe_reverse("admin:building_admin_cargoalicuota_changelist"),
            "documentos": _safe_reverse("admin:building_admin_documentonormativo_changelist"),
            "fragmentos": _safe_reverse("admin:building_admin_fragmentonormativo_changelist"),
            "agente_ia": _safe_reverse("admin:ai_agent_agentsoul_changelist"),
        },
    }
    return render(request, "admin/smartbuildingadmin/dashboard.html", context)



import json
from decimal import Decimal

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count, ExpressionWrapper, F, Q, Sum, DecimalField
from django.shortcuts import render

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


def obtener_contexto_analiticas_edificio(request):
    edificio_id = request.GET.get("edificio", "").strip()
    periodo = request.GET.get("periodo", "").strip()

    edificios_disponibles = Edificio.objects.filter(activo=True).order_by("nombre")
    edificios_qs = edificios_disponibles
    edificio_actual = None

    if edificio_id:
        edificio_actual = edificios_disponibles.filter(pk=edificio_id).first()
        if edificio_actual:
            edificios_qs = edificios_disponibles.filter(pk=edificio_actual.pk)

    # Querysets base filtrados por edificio(s)
    unidades_qs = Unidad.objects.filter(edificio__in=edificios_qs)
    areas_qs = AreaComun.objects.filter(edificio__in=edificios_qs)
    limpiezas_qs = RegistroLimpieza.objects.filter(area_comun__in=areas_qs)
    mantenimientos_qs = OrdenMantenimiento.objects.filter(edificio__in=edificios_qs)
    cargos_qs = CargoAlicuota.objects.filter(unidad__in=unidades_qs)

    # Periodos disponibles (YYYY-MM) ordenados descendentemente
    periodos_disponibles = list(
        cargos_qs.order_by("-periodo").values_list("periodo", flat=True).distinct()
    )
    if not periodo and periodos_disponibles:
        periodo = periodos_disponibles[0]

    # Filtrado por periodo cuando aplica
    if periodo:
        cargos_periodo_qs = cargos_qs.filter(periodo=periodo)
        limpiezas_periodo_qs = limpiezas_qs.filter(fecha_ejecucion__startswith=periodo)
        mantenimientos_periodo_qs = mantenimientos_qs.filter(fecha_programada__startswith=periodo)
    else:
        cargos_periodo_qs = cargos_qs
        limpiezas_periodo_qs = limpiezas_qs
        mantenimientos_periodo_qs = mantenimientos_qs

    # Documentos normativos (específicos del edificio o generales con edificio=None)
    docs_qs = DocumentoNormativo.objects.filter(
        Q(edificio__in=edificios_qs) | Q(edificio__isnull=True),
        vigente=True,
    )
    fragmentos_count = FragmentoNormativo.objects.filter(documento__in=docs_qs).count()

    # Métricas de pago de alícuotas
    total_expresion = ExpressionWrapper(
        F("monto_alicuota") + F("monto_expensas_extra"),
        output_field=DecimalField(max_digits=14, decimal_places=2),
    )
    agg_cargos = cargos_periodo_qs.aggregate(
        total_facturado=Sum(total_expresion),
        total_pagado=Sum("monto_pagado"),
    )
    monto_facturado = agg_cargos["total_facturado"] or Decimal("0.00")
    monto_recaudado = agg_cargos["total_pagado"] or Decimal("0.00")
    saldo_pendiente = max(monto_facturado - monto_recaudado, Decimal("0.00"))
    porcentaje_recaudacion = (
        round(float((monto_recaudado / monto_facturado) * Decimal("100")), 1)
        if monto_facturado > 0
        else 0.0
    )

    total_cargos_cnt = cargos_periodo_qs.count()
    base_cnt = total_cargos_cnt if total_cargos_cnt > 0 else 1

    pagados_cnt = cargos_periodo_qs.filter(estado=CargoAlicuota.EstadoPago.PAGADO).count()
    parcial_pend_cnt = cargos_periodo_qs.filter(
        estado__in=[CargoAlicuota.EstadoPago.PARCIAL, CargoAlicuota.EstadoPago.PENDIENTE]
    ).count()
    vencidos_cnt = cargos_periodo_qs.filter(estado=CargoAlicuota.EstadoPago.VENCIDO).count()

    pagado_pct = round((pagados_cnt / base_cnt) * 100, 1)
    tramite_pct = round((parcial_pend_cnt / base_cnt) * 100, 1)
    vencido_pct = round((vencidos_cnt / base_cnt) * 100, 1)

    barra_metrics = {
        "legalizado_val": pagado_pct,
        "legalizado_pct": pagado_pct,
        "tramite_val": tramite_pct,
        "tramite_pct": tramite_pct,
        "pendientes_val": vencido_pct,
        "pendientes_pct": vencido_pct,
    }

    # Métricas de mantenimientos
    mant_total = mantenimientos_periodo_qs.count()
    mant_cerrados = mantenimientos_periodo_qs.filter(
        estado=OrdenMantenimiento.Estado.CERRADO
    ).count()
    mant_pendientes = mantenimientos_periodo_qs.filter(
        estado=OrdenMantenimiento.Estado.PENDIENTE
    ).count()
    mant_en_proceso = mantenimientos_periodo_qs.filter(
        estado=OrdenMantenimiento.Estado.EN_PROCESO
    ).count()
    mant_preventivos = mantenimientos_periodo_qs.filter(
        tipo=OrdenMantenimiento.TipoMantenimiento.PREVENTIVO
    ).count()
    mant_correctivos = mantenimientos_periodo_qs.filter(
        tipo=OrdenMantenimiento.TipoMantenimiento.CORRECTIVO
    ).count()

    agg_mant = mantenimientos_periodo_qs.aggregate(
        costo_estimado=Sum("costo_estimado"),
        costo_real=Sum("costo_real"),
    )
    costo_estimado = agg_mant["costo_estimado"] or Decimal("0.00")
    costo_real = agg_mant["costo_real"] or Decimal("0.00")

    # Métricas de limpieza y áreas
    limp_completadas = limpiezas_periodo_qs.filter(
        estado=RegistroLimpieza.Estado.COMPLETADA
    ).count()
    limp_observadas = limpiezas_periodo_qs.filter(
        estado=RegistroLimpieza.Estado.OBSERVADA
    ).count()

    # Gráfico 1 (Doughnut): Alícuotas por estado de pago
    grafico_alicuotas = {
        "labels": [label for _, label in CargoAlicuota.EstadoPago.choices],
        "datasets": [
            {
                "data": [
                    cargos_periodo_qs.filter(estado=CargoAlicuota.EstadoPago.PENDIENTE).count(),
                    cargos_periodo_qs.filter(estado=CargoAlicuota.EstadoPago.PARCIAL).count(),
                    pagados_cnt,
                    vencidos_cnt,
                ],
                "backgroundColor": [
                    "var(--color-primary-900)",
                    "var(--color-primary-700)",
                    "var(--color-primary-500)",
                    "var(--color-primary-300)",
                ],
            }
        ],
    }

    # Gráfico 2 (Pie): Mantenimientos por tipo y estado
    grafico_mantenimientos = {
        "labels": [
            "Preventivo",
            "Correctivo",
            "Pendiente",
            "En proceso",
            "Cerrado",
        ],
        "datasets": [
            {
                "data": [
                    mant_preventivos,
                    mant_correctivos,
                    mant_pendientes,
                    mant_en_proceso,
                    mant_cerrados,
                ],
                "backgroundColor": [
                    "var(--color-primary-900)",
                    "var(--color-primary-700)",
                    "var(--color-primary-500)",
                    "var(--color-primary-300)",
                    "var(--color-base-400)",
                ],
            }
        ],
    }

    # Gráfico 3 (Radar): KPIs operativos del edificio
    grafico_radar = {
        "labels": [
            "Unidades",
            "Áreas Comunes",
            "Limpiezas OK",
            "Mant. Cerrados",
            "Alícuotas Pagadas",
            "Artículos Norm.",
        ],
        "datasets": [
            {
                "label": edificio_actual.codigo if edificio_actual else "Todos los Edificios",
                "data": [
                    unidades_qs.count(),
                    areas_qs.count(),
                    limp_completadas,
                    mant_cerrados,
                    pagados_cnt,
                    fragmentos_count,
                ],
            }
        ],
    }

    estado = {
        "edificios_activos": edificios_qs.count(),
        "total_unidades": unidades_qs.count(),
        "total_areas": areas_qs.count(),
        "limpiezas_completadas": limp_completadas,
        "limpiezas_observadas": limp_observadas,
        "total_mantenimientos": mant_total,
        "mantenimientos_cerrados": mant_cerrados,
        "mantenimientos_pendientes": mant_pendientes,
        "mantenimientos_en_proceso": mant_en_proceso,
        "mant_preventivos": mant_preventivos,
        "mant_correctivos": mant_correctivos,
        "monto_facturado": f"{monto_facturado:,.2f}",
        "monto_recaudado": f"{monto_recaudado:,.2f}",
        "saldo_pendiente": f"{saldo_pendiente:,.2f}",
        "porcentaje_recaudacion": porcentaje_recaudacion,
        "costo_estimado": f"{costo_estimado:,.2f}",
        "costo_real": f"{costo_real:,.2f}",
        "documentos_vigentes": docs_qs.count(),
        "total_fragmentos": fragmentos_count,
        "total_registros": (
            unidades_qs.count()
            + areas_qs.count()
            + limpiezas_periodo_qs.count()
            + mant_total
            + total_cargos_cnt
            + docs_qs.count()
        ),
    }

    return {
        "edificios_disponibles": edificios_disponibles,
        "edificio_seleccionado": edificio_id,
        "edificio_actual": edificio_actual,
        "periodos_disponibles": periodos_disponibles,
        "periodo_seleccionado": periodo,
        "estado": estado,
        "barra_metrics": barra_metrics,
        "grafico_alicuotas_json": json.dumps(grafico_alicuotas),
        "grafico_mantenimientos_json": json.dumps(grafico_mantenimientos),
        "grafico_radar_json": json.dumps(grafico_radar),
    }



import json
from decimal import Decimal

from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum
from django.shortcuts import render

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


@staff_member_required
def dashboard_edificios_view(request):
    context = {
        **admin.site.each_context(request),
        "title": "Administración de Edificios",
        "modulo": "Entornos",
    }

    edificio_id = request.GET.get("edificio", "").strip()
    periodo = request.GET.get("periodo", "").strip()

    edificios_disponibles = Edificio.objects.filter(activo=True).order_by("nombre")
    edificios_qs = edificios_disponibles
    edificio_actual = None

    if edificio_id:
        try:
            edificio_actual = edificios_disponibles.filter(pk=edificio_id).first()
            if edificio_actual:
                edificios_qs = edificios_disponibles.filter(pk=edificio_actual.pk)
            else:
                edificio_id = ""
        except (ValueError, TypeError):
            edificio_id = ""

    unidades_qs = Unidad.objects.filter(edificio__in=edificios_qs)
    areas_qs = AreaComun.objects.filter(edificio__in=edificios_qs)
    limpiezas_qs = RegistroLimpieza.objects.filter(area_comun__in=areas_qs)
    mantenimientos_qs = OrdenMantenimiento.objects.filter(edificio__in=edificios_qs)
    cargos_qs = CargoAlicuota.objects.filter(unidad__in=unidades_qs)

    periodos_disponibles = list(
        cargos_qs.order_by("-periodo").values_list("periodo", flat=True).distinct()
    )
    if not periodo and periodos_disponibles:
        periodo = periodos_disponibles[0]

    if periodo:
        cargos_p = cargos_qs.filter(periodo=periodo)
        partes_periodo = periodo.split("-")
        if len(partes_periodo) == 2 and partes_periodo[0].isdigit() and partes_periodo[1].isdigit():
            anio, mes = int(partes_periodo[0]), int(partes_periodo[1])
            limpiezas_p = limpiezas_qs.filter(
                fecha_ejecucion__year=anio,
                fecha_ejecucion__month=mes,
            )
            mantenimientos_p = mantenimientos_qs.filter(
                fecha_programada__year=anio,
                fecha_programada__month=mes,
            )
        else:
            limpiezas_p = limpiezas_qs.filter(fecha_ejecucion__startswith=periodo)
            mantenimientos_p = mantenimientos_qs.filter(fecha_programada__startswith=periodo)
    else:
        cargos_p = cargos_qs
        limpiezas_p = limpiezas_qs
        mantenimientos_p = mantenimientos_qs

    docs_qs = DocumentoNormativo.objects.filter(
        Q(edificio__in=edificios_qs) | Q(edificio__isnull=True),
        vigente=True,
    )
    fragmentos_count = FragmentoNormativo.objects.filter(documento__in=docs_qs).count()

    total_cargo_expr = ExpressionWrapper(
        F("monto_alicuota") + F("monto_expensas_extra"),
        output_field=DecimalField(max_digits=14, decimal_places=2),
    )
    agg_cargos = cargos_p.aggregate(
        facturado=Sum(total_cargo_expr),
        recaudado=Sum("monto_pagado"),
        total=Count("id"),
        pagados=Count("id", filter=Q(estado=CargoAlicuota.EstadoPago.PAGADO)),
        pendientes=Count("id", filter=Q(estado=CargoAlicuota.EstadoPago.PENDIENTE)),
        parciales=Count("id", filter=Q(estado=CargoAlicuota.EstadoPago.PARCIAL)),
        vencidos=Count("id", filter=Q(estado=CargoAlicuota.EstadoPago.VENCIDO)),
    )

    facturado = agg_cargos["facturado"] or Decimal("0.00")
    recaudado = agg_cargos["recaudado"] or Decimal("0.00")
    saldo_pendiente = max(facturado - recaudado, Decimal("0.00"))

    porcentaje_recaudacion = (
        round(float((recaudado / facturado) * Decimal("100")), 1) if facturado > 0 else 0.0
    )
    tasa_morosidad = (
        round(float((saldo_pendiente / facturado) * Decimal("100")), 1) if facturado > 0 else 0.0
    )

    total_cargos = agg_cargos["total"] or 0
    base_cargos = total_cargos if total_cargos > 0 else 1

    pagados_cnt = agg_cargos["pagados"] or 0
    pendientes_cnt = agg_cargos["pendientes"] or 0
    parciales_cnt = agg_cargos["parciales"] or 0
    vencidos_cnt = agg_cargos["vencidos"] or 0
    parcial_pend_cnt = pendientes_cnt + parciales_cnt

    pagado_pct = round((pagados_cnt / base_cargos) * 100, 1)
    pend_parcial_pct = round((parcial_pend_cnt / base_cargos) * 100, 1)
    vencido_pct = round((vencidos_cnt / base_cargos) * 100, 1)

    barra_metrics = {
        "bruto_val": pagado_pct,
        "bruto_pct": pagado_pct,
        "neto_val": pend_parcial_pct,
        "neto_pct": pend_parcial_pct,
        "rentabilidad_val": vencido_pct,
        "rentabilidad_pct": vencido_pct,
    }

    agg_mant = mantenimientos_p.aggregate(
        estimado=Sum("costo_estimado"),
        real=Sum("costo_real"),
        total=Count("id"),
        preventivo=Count("id", filter=Q(tipo=OrdenMantenimiento.TipoMantenimiento.PREVENTIVO)),
        correctivo=Count("id", filter=Q(tipo=OrdenMantenimiento.TipoMantenimiento.CORRECTIVO)),
        pendiente=Count("id", filter=Q(estado=OrdenMantenimiento.Estado.PENDIENTE)),
        proceso=Count("id", filter=Q(estado=OrdenMantenimiento.Estado.EN_PROCESO)),
        cerrado=Count("id", filter=Q(estado=OrdenMantenimiento.Estado.CERRADO)),
    )

    costo_estimado = agg_mant["estimado"] or Decimal("0.00")
    costo_real = agg_mant["real"] or Decimal("0.00")
    mant_preventivo = agg_mant["preventivo"] or 0
    mant_correctivo = agg_mant["correctivo"] or 0
    mant_pendiente = agg_mant["pendiente"] or 0
    mant_proceso = agg_mant["proceso"] or 0
    mant_cerrado = agg_mant["cerrado"] or 0

    limp_ok = limpiezas_p.filter(estado=RegistroLimpieza.Estado.COMPLETADA).count()

    grafico_gastos = {
        "labels": ["Preventivo", "Correctivo", "Pendiente", "En proceso", "Cerrado"],
        "datasets": [
            {
                "data": [
                    mant_preventivo,
                    mant_correctivo,
                    mant_pendiente,
                    mant_proceso,
                    mant_cerrado,
                ],
                "backgroundColor": [
                    "var(--color-primary-900)",
                    "var(--color-primary-700)",
                    "var(--color-primary-500)",
                    "var(--color-primary-300)",
                    "var(--color-base-400)",
                ],
            }
        ],
    }

    conteo_por_estado_pago = {
        CargoAlicuota.EstadoPago.PENDIENTE: pendientes_cnt,
        CargoAlicuota.EstadoPago.PARCIAL: parciales_cnt,
        CargoAlicuota.EstadoPago.PAGADO: pagados_cnt,
        CargoAlicuota.EstadoPago.VENCIDO: vencidos_cnt,
    }

    grafico_ingresos = {
        "labels": [str(label) for _, label in CargoAlicuota.EstadoPago.choices],
        "datasets": [
            {
                "data": [
                    conteo_por_estado_pago.get(valor, 0)
                    for valor, _ in CargoAlicuota.EstadoPago.choices
                ],
                "backgroundColor": [
                    "var(--color-primary-900)",
                    "var(--color-primary-700)",
                    "var(--color-primary-500)",
                    "var(--color-primary-300)",
                ],
            }
        ],
    }

    grafico_radar = {
        "labels": [
            "Unidades",
            "Áreas Comunes",
            "Limpiezas OK",
            "Mant. Cerrados",
            "Cargos Pagados",
            "Artículos Norm.",
        ],
        "datasets": [
            {
                "label": edificio_actual.codigo if edificio_actual else "Consolidado",
                "data": [
                    unidades_qs.count(),
                    areas_qs.count(),
                    limp_ok,
                    mant_cerrado,
                    pagados_cnt,
                    fragmentos_count,
                ],
            }
        ],
    }

    estado = {
        "total_facturado": f"${facturado:,.2f}",
        "total_recaudado": f"${recaudado:,.2f}",
        "saldo_pendiente": f"${saldo_pendiente:,.2f}",
        "porcentaje_recaudacion": porcentaje_recaudacion,
        "tasa_pagados": pagado_pct,
        "tasa_morosidad": tasa_morosidad,
        "costo_mantenimientos": f"${costo_estimado:,.2f}",
        "costo_estimado": f"${costo_estimado:,.2f}",
        "costo_real": f"${costo_real:,.2f}",
        "total_mantenimientos": agg_mant["total"] or 0,
        "mantenimientos_cerrados": mant_cerrado,
        "total_unidades": unidades_qs.count(),
        "limpiezas_completadas": limp_ok,
        "documentos_vigentes": docs_qs.count(),
        "total_fragmentos": fragmentos_count,
    }

    context.update(
        {
            "edificios_disponibles": edificios_disponibles,
            "edificio_seleccionado": edificio_id,
            "edificio_actual": edificio_actual,
            "periodos_disponibles": periodos_disponibles,
            "periodo_seleccionado": periodo,
            "estado": estado,
            "barra_metrics": barra_metrics,
            "grafico_gastos_json": json.dumps(grafico_gastos),
            "grafico_ingresos_json": json.dumps(grafico_ingresos),
            "grafico_radar_json": json.dumps(grafico_radar),
        }
    )

    return render(
        request,
        "admin/proyectos/dashboard_edificios.html",
        context,
    )




import base64
import io

import qrcode
import weasyprint
from django.contrib.admin.views.decorators import staff_member_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string

from .models import Comunicado

def _logo_data_uri():
    """Devuelve el logo en base64 para incrustarlo en los PDF."""
    ruta = finders.find("css/img/homedetail.png")
    if not ruta:
        return ""
    with open(ruta, "rb") as f:
        return f"data:image/png;base64,{base64.b64encode(f.read()).decode()}"


@staff_member_required
def pdf_comunicado(request, pk):
    """
    Genera un PDF formal para un Comunicado (general o particular)
    con código QR de trazabilidad y estilos de pdf2.css.
    """
    comunicado = get_object_or_404(
        Comunicado.objects.select_related("edificio", "unidad"),
        pk=pk,
    )

    lineas_morosidad = []
    if comunicado.tipo == Comunicado.Tipo.GENERAL and comunicado.unidades_morosas_detalle:
        lineas_morosidad = [
            linea.strip()
            for linea in comunicado.unidades_morosas_detalle.splitlines()
            if linea.strip()
        ]

    unidad_codigo = comunicado.unidad.codigo if comunicado.unidad else "N/A"
    propietario = (
        (comunicado.propietario_nombre or "").strip()
        or (comunicado.unidad.propietario_nombre if comunicado.unidad else "")
        or "No registrado"
    )
    telefono_e164 = (
        comunicado.unidad.telefono_e164
        if comunicado.unidad and comunicado.unidad.telefono_contacto
        else ""
    )

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=3,
        border=4,
    )
    if comunicado.tipo == Comunicado.Tipo.GENERAL:
        qr_data = (
            f"COMUNICADO-GRAL | ID: {comunicado.id} | "
            f"Edificio: {comunicado.edificio.codigo} | "
            f"Periodo: {comunicado.periodo or 's/p'} | "
            f"Recaudacion: {comunicado.porcentaje_recaudacion}% | "
            f"Morosidad: {comunicado.total_morosidad_usd}"
        )
    else:
        qr_data = (
            f"COMUNICADO-PART | ID: {comunicado.id} | "
            f"Edificio: {comunicado.edificio.codigo} | "
            f"Unidad: {unidad_codigo} | "
            f"Propietario: {propietario}"
        )
    qr.add_data(qr_data)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    qr_url = f"data:image/png;base64,{base64.b64encode(buffer.getvalue()).decode()}"

    html = render_to_string(
        "reportes/comunicado_pdf.html",
        {
            "comunicado": comunicado,
            "edificio": comunicado.edificio,
            "lineas_morosidad": lineas_morosidad,
            "propietario": propietario,
            "telefono_e164": telefono_e164,
            "qr_url": qr_url,
            "logo_url": _logo_data_uri(),
        },
        request=request,
    )

    sufijo = comunicado.periodo or comunicado.fecha_emision.strftime("%Y-%m-%d")
    filename = f"Comunicado_{comunicado.tipo}_{comunicado.edificio.codigo}_{sufijo}_{comunicado.id}.pdf"

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'

    weasyprint.HTML(
        string=html,
        base_url=request.build_absolute_uri("/"),
    ).write_pdf(
        response,
        stylesheets=[weasyprint.CSS(filename=finders.find("css/pdf2.css"))],
        presentational_hints=True,
    )

    return response


import weasyprint
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.utils.text import slugify

from .models import DocumentoNormativo


def pdf_documento_normativo(request, pk):
    """
    Genera un PDF formal para un DocumentoNormativo (Ley, Reglamento o Acta)
    con código QR de trazabilidad y estilos de pdf2.css.
    """
    documento = get_object_or_404(
        DocumentoNormativo.objects.select_related("edificio"),
        pk=pk,
    )

    es_acta = documento.tipo_documento == DocumentoNormativo.TipoDoc.ACTA

    lineas_orden_del_dia = (
        [
            linea.strip()
            for linea in (documento.orden_del_dia or "").splitlines()
            if linea.strip()
        ]
        if es_acta
        else []
    )
    lineas_compromisos = (
        [
            linea.strip()
            for linea in (documento.compromisos or "").splitlines()
            if linea.strip()
        ]
        if es_acta
        else []
    )

    edificio_codigo = documento.edificio.codigo if documento.edificio else "GLOBAL"
    edificio_nombre = documento.edificio.nombre if documento.edificio else "General / Multi-edificio"

    if es_acta:
        fecha_ref = documento.fecha_acta.strftime("%Y-%m-%d") if documento.fecha_acta else "s-f"
        qr_payload = (
            f"DOC-ACTA | ID: {documento.id} | "
            f"Edificio: {edificio_codigo} | "
            f"Fecha: {fecha_ref} | "
            f"Quorum: {documento.quorum or 'N/A'}"
        )
    else:
        qr_payload = (
            f"DOC-NORM | ID: {documento.id} | "
            f"Tipo: {documento.tipo_documento} | "
            f"Edificio: {edificio_codigo} | "
            f"Vigente: {'SI' if documento.vigente else 'NO'}"
        )

    html = render_to_string(
        "reportes/documento_normativo_pdf.html",
        {
            "documento": documento,
            "edificio": documento.edificio,
            "edificio_nombre": edificio_nombre,
            "es_acta": es_acta,
            "lineas_orden_del_dia": lineas_orden_del_dia,
            "lineas_compromisos": lineas_compromisos,
            "qr_url": _qr_data_url(qr_payload),
        },
    )

    slug_titulo = slugify(documento.titulo)[:40] or f"doc-{documento.id}"
    filename = f"Documento_{documento.tipo_documento}_{edificio_codigo}_{slug_titulo}_{documento.id}.pdf"

    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    weasyprint.HTML(string=html, base_url=request.build_absolute_uri()).write_pdf(
        response,
        stylesheets=[weasyprint.CSS("building_admin/static/css/pdf2.css")],
        presentational_hints=True,
    )
    return response



import weasyprint
from django.contrib.admin.views.decorators import staff_member_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string

from .models import OrdenMantenimiento
# Usa la función _logo_data_uri que ya definiste en views.py

def _logo_data_uri(archivo="css/img/homedetail.png"):
    """Devuelve el logo en base64 para incrustarlo en los PDF."""
    ruta = finders.find(archivo)
    if not ruta:
        return ""
    with open(ruta, "rb") as f:
        return f"data:image/png;base64,{base64.b64encode(f.read()).decode()}"

@staff_member_required
def pdf_orden_mantenimiento(request, pk):
    orden = get_object_or_404(
        OrdenMantenimiento.objects.select_related("edificio", "area_comun"), pk=pk
    )
    html = render_to_string(
        "reportes/orden_mantenimiento.html",
        {"orden": orden, "logo_url": _logo_data_uri("css/img/homedetail.png")},
        request=request,
    )
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = (
        f'attachment; filename="Mantenimiento_{orden.edificio.codigo}_{orden.pk}.pdf"'
    )
    weasyprint.HTML(
        string=html, base_url=request.build_absolute_uri("/")
    ).write_pdf(response)
    return response




import json
import re
from datetime import datetime, time, timedelta
from hmac import compare_digest

import requests
from django.conf import settings
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from ai_agent.models import AIAgent
from .models import CargoAlicuota, Cita, RegistroLimpieza, Unidad


def _normalizar_telefono_ec(raw: str) -> str:
    num = re.sub(r"[\s()-]+", "", raw or "")
    if num.startswith("+593"):
        return num
    if num.startswith("593"):
        return f"+{num}"
    if num.startswith("0"):
        return f"+593{num[1:]}"
    return num


def _token_valido(request) -> bool:
    esperado = getattr(settings, "N8N_INTERNAL_TOKEN", "")
    recibido = request.headers.get("X-Internal-Token", "")
    return bool(esperado and recibido and compare_digest(esperado, recibido))


def _clasificar_intencion(texto: str) -> str:
    t = texto.lower()
    if any(k in t for k in ("cita", "agendar", "reunion", "reunión", "horario", "visita", "disponible")):
        return "citas"
    if any(k in t for k in ("limpieza", "mantenimiento", "ascensor", "garaje", "terraza", "jardin", "jardín", "area", "área")):
        return "mantenimientos"
    return "expensas"


# ------------------------------------------------------------------
# Tools deterministas (el LLM nunca toca la BD directamente)
# ------------------------------------------------------------------
def tool_resumen_expensas(unidad: Unidad) -> dict:
    cargo = (
        CargoAlicuota.objects.filter(unidad=unidad)
        .order_by("-periodo")
        .first()
    )
    if not cargo:
        return {"encontrado": False, "mensaje": "No existen cargos registrados para esta unidad."}
    return {
        "encontrado": True,
        "unidad": unidad.codigo,
        "periodo": cargo.periodo,
        "estado": cargo.estado_al_dia_display,
        "monto_periodo_usd": str(cargo.monto_periodo),
        "saldo_anterior_usd": str(cargo.saldo_pendiente_anterior),
        "interes_mora_usd": str(cargo.valor_interes_mora),
        "valor_a_pagar_usd": str(cargo.valor_a_pagar),
        "fecha_vencimiento": cargo.fecha_vencimiento.isoformat(),
    }


def tool_mantenimientos(edificio_id: int, limite: int = 5) -> dict:
    registros = (
        RegistroLimpieza.objects.select_related("area_comun")
        .filter(area_comun__edificio_id=edificio_id)
        .order_by("-fecha_ejecucion", "-id")[:limite]
    )
    return {
        "registros": [
            {
                "area": r.area_comun.nombre,
                "fecha": r.fecha_ejecucion.isoformat(),
                "estado": r.get_estado_display(),
                "responsable": r.responsable,
                "observaciones": r.observaciones or "",
            }
            for r in registros
        ]
    }


def tool_horarios_disponibles(edificio_id: int, fecha_iso: str | None = None) -> dict:
    tz = timezone.get_current_timezone()
    hoy = timezone.localdate()
    if fecha_iso:
        try:
            fecha_obj = datetime.strptime(fecha_iso, "%Y-%m-%d").date()
        except ValueError:
            fecha_obj = hoy + timedelta(days=1)
    else:
        fecha_obj = hoy + timedelta(days=1)

    ocupadas = set(
        Cita.objects.filter(
            edificio_id=edificio_id,
            fecha_hora__date=fecha_obj,
        )
        .exclude(estado=Cita.Estado.CANCELADA)
        .values_list("fecha_hora", flat=True)
    )
    horas_ocupadas = {timezone.localtime(dt, tz).strftime("%H:%M") for dt in ocupadas}

    franjas = [f"{h:02d}:00" for h in range(9, 17)]
    libres = [f for f in franjas if f not in horas_ocupadas]
    return {
        "fecha": fecha_obj.isoformat(),
        "horarios_disponibles": libres,
    }


def tool_agendar_cita(
    unidad: Unidad,
    telefono: str,
    fecha_str: str,
    hora_str: str,
    motivo: str,
) -> dict:
    tz = timezone.get_current_timezone()
    try:
        dt_naive = datetime.strptime(f"{fecha_str} {hora_str}", "%Y-%m-%d %H:%M")
        dt_aware = timezone.make_aware(dt_naive, tz)
    except ValueError:
        return {"ok": False, "error": "formato_fecha_hora_invalido"}

    if dt_aware <= timezone.now():
        return {"ok": False, "error": "fecha_en_el_pasado"}

    try:
        with transaction.atomic():
            if (
                Cita.objects.filter(edificio_id=unidad.edificio_id, fecha_hora=dt_aware)
                .exclude(estado=Cita.Estado.CANCELADA)
                .exists()
            ):
                return {"ok": False, "error": "horario_ocupado"}

            cita = Cita.objects.create(
                edificio_id=unidad.edificio_id,
                unidad=unidad,
                telefono_solicitante=telefono,
                motivo=(motivo or "Consulta con administración")[:200],
                fecha_hora=dt_aware,
                estado=Cita.Estado.CONFIRMADA,
            )
    except IntegrityError:
        return {"ok": False, "error": "horario_ocupado"}

    return {
        "ok": True,
        "cita_id": cita.id,
        "fecha_hora": timezone.localtime(cita.fecha_hora, tz).strftime("%Y-%m-%d %H:%M"),
        "motivo": cita.motivo,
    }


# ------------------------------------------------------------------
# Llamada a Ollama
# ------------------------------------------------------------------
def _llamar_ollama(*, agente: AIAgent, system_prompt: str, user_prompt: str) -> str:
    base_url = (
        getattr(settings, "OLLAMA_BASE_URL", None)
        or getattr(settings, "OLLAMA_HOST", None)
        or "http://ollama:11434"
    )
    url = f"{base_url.rstrip('/')}/api/chat"

    payload = {
        "model": agente.modelo_ollama,
        "stream": False,
        "options": {"temperature": agente.temperatura},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }

    timeout = getattr(settings, "OLLAMA_TIMEOUT", 45)
    resp = requests.post(url, json=payload, timeout=timeout)
    resp.raise_for_status()

    data = resp.json()
    contenido = (data.get("message") or {}).get("content") or ""
    return contenido.strip()



# ------------------------------------------------------------------
# Endpoint principal consumido por n8n
# ------------------------------------------------------------------
@csrf_exempt
@require_POST
def webhook_agente_whatsapp(request):
    if not _token_valido(request):
        return JsonResponse({"error": "unauthorized"}, status=401)

    try:
        body = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "json_invalido"}, status=400)

    telefono_e164 = _normalizar_telefono_ec(body.get("telefono", ""))
    mensaje = (body.get("mensaje") or "").strip()
    if not telefono_e164 or not mensaje:
        return JsonResponse({"error": "faltan_parametros"}, status=400)

    # Identificación por teléfono registrado
    unidad = (
        Unidad.objects.select_related("edificio")
        .filter(telefono_contacto__endswith=telefono_e164[-9:], edificio__activo=True)
        .first()
    )
    if not unidad or unidad.telefono_e164 != telefono_e164:
        return JsonResponse(
            {
                "ok": False,
                "respuesta": (
                    "Tu número no está registrado como propietario en la administración. "
                    "Por favor contacta a la oficina para actualizar tus datos."
                ),
            },
            status=200,
        )

    agente = (
        AIAgent.objects.select_related("soul")
        .prefetch_related("skills")
        .filter(slug="asistente-edificio-whatsapp", activo=True)
        .first()
    )
    if not agente:
        return JsonResponse({"error": "agente_no_configurado"}, status=500)

    intencion = _clasificar_intencion(mensaje)
    mapa_skills = {
        "expensas": "consulta-expensas",
        "mantenimientos": "consulta-mantenimientos",
        "citas": "agendar-cita",
    }
    slug_skill = mapa_skills[intencion]
    skills_filtradas = agente.skills.filter(activa=True, slug=slug_skill)
    system_prompt = agente.compilar_system_prompt(skills_filtradas=skills_filtradas)

    # Pre-fetch determinista según intención
    if intencion == "expensas":
        contexto_datos = tool_resumen_expensas(unidad)
    elif intencion == "mantenimientos":
        contexto_datos = tool_mantenimientos(unidad.edificio_id)
    else:
        # Si el usuario envía una fecha YYYY-MM-DD y hora HH:MM explícitas, agenda directo
        match_fecha = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", mensaje)
        match_hora = re.search(r"\b([01]\d|2[0-3]):([0-5]\d)\b", mensaje)
        if match_fecha and match_hora:
            contexto_datos = tool_agendar_cita(
                unidad=unidad,
                telefono=telefono_e164,
                fecha_str=match_fecha.group(1),
                hora_str=match_hora.group(0),
                motivo=mensaje,
            )
        else:
            contexto_datos = tool_horarios_disponibles(
                edificio_id=unidad.edificio_id,
                fecha_iso=match_fecha.group(1) if match_fecha else None,
            )

    user_prompt = (
        f"Propietario: {unidad.propietario_nombre or 'Propietario'}\n"
        f"Edificio: {unidad.edificio.nombre} | Unidad: {unidad.codigo}\n"
        f"Pregunta del propietario: {mensaje}\n\n"
        f"DATOS REALES DE LA BASE DE DATOS (usa SOLO estos datos, no inventes nada):\n"
        f"{json.dumps(contexto_datos, ensure_ascii=False, indent=2)}\n\n"
        f"Responde en español natural, breve y claro para WhatsApp (máximo 5 líneas)."
    )

    try:
        respuesta = _llamar_ollama(
            agente=agente,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
        )
    except requests.RequestException:
        return JsonResponse(
            {
                "ok": False,
                "respuesta": "En este momento no puedo procesar tu consulta. Intenta nuevamente en unos minutos.",
            },
            status=503,
        )

    return JsonResponse(
        {
            "ok": True,
            "intencion": intencion,
            "unidad": unidad.codigo,
            "edificio": unidad.edificio.codigo,
            "respuesta": respuesta,
        }
    )
