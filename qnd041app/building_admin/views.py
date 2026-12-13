from django.contrib import admin
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from django.urls import NoReverseMatch, reverse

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