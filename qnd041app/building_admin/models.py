from django.db import models
#from pgvector.django import VectorField


from decimal import Decimal
from django.core.validators import MinValueValidator

from decimal import Decimal, ROUND_HALF_UP
from django.core.validators import MinValueValidator
from django.db import models

DOS_DECIMALES = Decimal("0.01")
CIEN = Decimal("100")


def _redondear_moneda(valor: Decimal) -> Decimal:
    return valor.quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)


class Edificio(models.Model):
    nombre = models.CharField(max_length=150, unique=True)
    codigo = models.SlugField(unique=True)
    direccion = models.CharField(max_length=255)
    valor_total_proyecto = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="Valor total del proyecto",
    )
    presupuesto_expensas_ordinarias = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="Base expensas ordinarias",
    )
    presupuesto_expensas_extraordinarias = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="Base expensas extraordinarias",
    )
    numero_unidades = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Número de unidades",
    )
    activo = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre



class AreaComun(models.Model):
    class TipoArea(models.TextChoices):
        LOBBY = "lobby", "Lobby y recepción"
        ASCENSORES = "ascensores", "Ascensores"
        GARAJE = "garaje", "Garaje y accesos"
        TERRAZA = "terraza", "Terraza y áreas sociales"
        JARDINES = "jardines", "Jardines y exteriores"
        OTRO = "otro", "Otra área común"

    edificio = models.ForeignKey(Edificio, on_delete=models.CASCADE, related_name="areas_comunes")
    nombre = models.CharField(max_length=120)
    tipo_area = models.CharField(max_length=30, choices=TipoArea.choices)
    frecuencia_limpieza_dias = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.edificio.codigo} - {self.nombre}"


class RegistroLimpieza(models.Model):
    class Estado(models.TextChoices):
        PROGRAMADA = "programada", "Programada"
        COMPLETADA = "completada", "Completada"
        OBSERVADA = "observada", "Observada"

    area_comun = models.ForeignKey(AreaComun, on_delete=models.CASCADE, related_name="limpiezas")
    fecha_ejecucion = models.DateField()
    responsable = models.CharField(max_length=120)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.COMPLETADA)
    observaciones = models.TextField(blank=True)

    class Meta:
        ordering = ["-fecha_ejecucion", "-id"]


class OrdenMantenimiento(models.Model):
    class TipoMantenimiento(models.TextChoices):
        PREVENTIVO = "preventivo", "Preventivo"
        CORRECTIVO = "correctivo", "Correctivo"

    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        EN_PROCESO = "en_proceso", "En proceso"
        CERRADO = "cerrado", "Cerrado"

    edificio = models.ForeignKey(Edificio, on_delete=models.CASCADE, related_name="mantenimientos")
    area_comun = models.ForeignKey(
        AreaComun, on_delete=models.SET_NULL, null=True, blank=True, related_name="mantenimientos"
    )
    tipo = models.CharField(max_length=20, choices=TipoMantenimiento.choices)
    titulo = models.CharField(max_length=180)
    descripcion = models.TextField(blank=True)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PENDIENTE)
    fecha_programada = models.DateField()
    fecha_cierre = models.DateField(null=True, blank=True)
    costo_estimado = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    costo_real = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ["-fecha_programada", "-id"]


class Unidad(models.Model):
    edificio = models.ForeignKey(
        Edificio,
        on_delete=models.CASCADE,
        related_name="unidades",
    )
    codigo = models.CharField(max_length=40)
    piso_o_torre = models.CharField(max_length=60, blank=True)
    alicuota_porcentaje = models.DecimalField(
        max_digits=6,
        decimal_places=4,
        validators=[MinValueValidator(Decimal("0.0000"))],
    )

    class Meta:
        unique_together = ("edificio", "codigo")

    def __str__(self):
        return f"{self.edificio.codigo} - {self.codigo}"

    @property
    def factor_alicuota(self) -> Decimal:
        """Convierte el porcentaje (ej. 3.2500%) a factor decimal (0.032500)."""
        return (self.alicuota_porcentaje or Decimal("0.0000")) / CIEN

    @property
    def valor_asignado_proyecto(self) -> Decimal:
        """Parte del valor total del proyecto correspondiente a la alícuota de la unidad."""
        valor_proyecto = self.edificio.valor_total_proyecto or Decimal("0.00")
        return _redondear_moneda(valor_proyecto * self.factor_alicuota)

    def calcular_expensa_ordinaria(self, base_ordinaria: Decimal | None = None) -> Decimal:
        """
        Calcula la expensa ordinaria de la unidad según su porcentaje de alícuota.
        Si no se pasa base_ordinaria, usa presupuesto_expensas_ordinarias del edificio.
        """
        base = (
            base_ordinaria
            if base_ordinaria is not None
            else (self.edificio.presupuesto_expensas_ordinarias or Decimal("0.00"))
        )
        return _redondear_moneda(base * self.factor_alicuota)

    def calcular_expensa_extraordinaria(
        self, base_extraordinaria: Decimal | None = None
    ) -> Decimal:
        """
        Calcula la expensa extraordinaria de la unidad según su porcentaje de alícuota.
        Si no se pasa base_extraordinaria, usa presupuesto_expensas_extraordinarias del edificio.
        """
        base = (
            base_extraordinaria
            if base_extraordinaria is not None
            else (self.edificio.presupuesto_expensas_extraordinarias or Decimal("0.00"))
        )
        return _redondear_moneda(base * self.factor_alicuota)

    @property
    def expensa_ordinaria(self) -> Decimal:
        return self.calcular_expensa_ordinaria()

    @property
    def expensa_extraordinaria(self) -> Decimal:
        return self.calcular_expensa_extraordinaria()

    def calcular_expensa_sobre_proyecto(
        self, tasa_ordinaria: Decimal = Decimal("0.00"), tasa_extraordinaria: Decimal = Decimal("0.00")
    ) -> dict[str, Decimal]:
        """
        Variante cuando los montos ordinarios/extraordinarios se expresan como proporción
        o tasa directa sobre `valor_asignado_proyecto` (por ejemplo 0.005 = 0.5%).
        """
        asignado = self.valor_asignado_proyecto
        ordinaria = _redondear_moneda(asignado * tasa_ordinaria)
        extraordinaria = _redondear_moneda(asignado * tasa_extraordinaria)
        return {
            "valor_asignado_proyecto": asignado,
            "expensa_ordinaria": ordinaria,
            "expensa_extraordinaria": extraordinaria,
            "total": _redondear_moneda(ordinaria + extraordinaria),
        }


from decimal import Decimal, ROUND_HALF_UP
from django.db import models
from django.utils import timezone

DOS_DECIMALES = Decimal("0.01")
UN_DECIMAL = Decimal("0.1")
CIEN = Decimal("100")



def _redondear(valor: Decimal, precision: Decimal = DOS_DECIMALES) -> Decimal:
    return valor.quantize(precision, rounding=ROUND_HALF_UP)


class CargoAlicuota(models.Model):
    class EstadoPago(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        PARCIAL = "parcial", "Pago parcial"
        PAGADO = "pagado", "Pagado"
        VENCIDO = "vencido", "Vencido"

    unidad = models.ForeignKey(
        Unidad,
        on_delete=models.CASCADE,
        related_name="cargos_alicuota",
    )
    periodo = models.CharField(max_length=7, help_text="Formato YYYY-MM")
    monto_alicuota = models.DecimalField(max_digits=12, decimal_places=2)
    monto_expensas_extra = models.DecimalField(
        max_digits=12, decimal_places=2, default=0
    )
    saldo_pendiente_anterior = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="Saldo pendiente anterior",
        help_text="Saldo arrastrado de períodos anteriores no liquidado.",
    )
    meses_morosidad = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Meses de morosidad",
        help_text="Cantidad de meses acumulados en mora.",
    )
    monto_pagado = models.DecimalField(
        max_digits=12, decimal_places=2, default=0
    )
    estado = models.CharField(
        max_length=20,
        choices=EstadoPago.choices,
        default=EstadoPago.PENDIENTE,
    )
    fecha_vencimiento = models.DateField()

    class Meta:
        unique_together = ("unidad", "periodo")
        ordering = ["-periodo", "unidad__codigo"]

    def __str__(self):
        return f"{self.unidad} — {self.periodo}"

    @property
    def monto_periodo(self) -> Decimal:
        """Total facturado solo del período actual (alícuota + expensas extra)."""
        alicuota = self.monto_alicuota or Decimal("0.00")
        extra = self.monto_expensas_extra or Decimal("0.00")
        return _redondear(alicuota + extra)

    @property
    def monto_total(self) -> Decimal:
        """Total exigible (período actual + saldo pendiente anterior)."""
        anterior = self.saldo_pendiente_anterior or Decimal("0.00")
        return _redondear(self.monto_periodo + anterior)

    @property
    def saldo_pendiente_periodo(self) -> Decimal:
        """Saldo restante del período actual descontando monto_pagado."""
        pagado = self.monto_pagado or Decimal("0.00")
        restante = self.monto_periodo - pagado
        return _redondear(restante) if restante > Decimal("0.00") else Decimal("0.00")

    @property
    def saldo_pendiente(self) -> Decimal:
        """Saldo total pendiente (período + saldo anterior - monto pagado)."""
        pagado = self.monto_pagado or Decimal("0.00")
        restante = self.monto_total - pagado
        return _redondear(restante) if restante > Decimal("0.00") else Decimal("0.00")

    @property
    def esta_pagado_completo(self) -> bool:
        """Indica si el cargo y el saldo anterior están cubiertos al 100 %."""
        return self.saldo_pendiente == Decimal("0.00")

    @property
    def tiene_vencidos(self) -> bool:
        """
        Indica si hay deuda vencida por meses de morosidad, estado explícito
        o fecha_vencimiento pasada con saldo pendiente.
        """
        if self.esta_pagado_completo:
            return False
        if (self.meses_morosidad or 0) > 0:
            return True
        hoy = timezone.localdate()
        vencido_por_fecha = bool(self.fecha_vencimiento and self.fecha_vencimiento < hoy)
        return self.estado == self.EstadoPago.VENCIDO or vencido_por_fecha

    @property
    def esta_al_dia(self) -> bool:
        return not self.tiene_vencidos

    @property
    def estado_al_dia_display(self) -> str:
        if self.tiene_vencidos:
            if (self.meses_morosidad or 0) > 0:
                return f"Tiene vencidos ({self.meses_morosidad} m)"
            return "Tiene vencidos"
        return "Al día"

    @property
    def porcentaje_pagado(self) -> Decimal:
        total = self.monto_total
        if total <= Decimal("0.00"):
            return CIEN
        pagado = self.monto_pagado or Decimal("0.00")
        if pagado >= total:
            return CIEN
        if pagado <= Decimal("0.00"):
            return Decimal("0.0")
        return _redondear((pagado / total) * CIEN, UN_DECIMAL)

    @property
    def porcentaje_faltante(self) -> Decimal:
        total = self.monto_total
        if total <= Decimal("0.00") or self.esta_pagado_completo:
            return Decimal("0.0")
        faltante = (self.saldo_pendiente / total) * CIEN
        return _redondear(min(max(faltante, Decimal("0.0")), CIEN), UN_DECIMAL)


    @property
    def esta_al_dia(self) -> bool:
        """Indica si el cargo está pagado o no tiene vencidos pendientes."""
        return not self.tiene_vencidos

    @property
    def estado_al_dia_display(self) -> str:
        """Etiqueta legible: 'Al día' o 'Tiene vencidos'."""
        return "Al día" if self.esta_al_dia else "Tiene vencidos"

    @property
    def porcentaje_pagado(self) -> Decimal:
        """Porcentaje del cargo ya cubierto (0.0 a 100.0)."""
        total = self.monto_total
        if total <= Decimal("0.00"):
            return CIEN
        pagado = self.monto_pagado or Decimal("0.00")
        if pagado >= total:
            return CIEN
        if pagado <= Decimal("0.00"):
            return Decimal("0.0")
        pct = (pagado / total) * CIEN
        return _redondear(min(pct, CIEN), UN_DECIMAL)

    @property
    def porcentaje_faltante(self) -> Decimal:
        """Porcentaje faltante para llegar al 100.0 % del pago."""
        total = self.monto_total
        if total <= Decimal("0.00") or self.saldo_pendiente == Decimal("0.00"):
            return Decimal("0.0")
        faltante = (self.saldo_pendiente / total) * CIEN
        return _redondear(min(max(faltante, Decimal("0.0")), CIEN), UN_DECIMAL)



class DocumentoNormativo(models.Model):
    class TipoDoc(models.TextChoices):
        LEY_PH = "ley_propiedad_horizontal", "Ley de Propiedad Horizontal"
        REGLAMENTO = "reglamento_interno", "Reglamento Interno"

    edificio = models.ForeignKey(
        Edificio, on_delete=models.CASCADE, null=True, blank=True, related_name="documentos_normativos"
    )
    tipo_documento = models.CharField(max_length=40, choices=TipoDoc.choices)
    titulo = models.CharField(max_length=200)
    vigente = models.BooleanField(default=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.titulo


class FragmentoNormativo(models.Model):
    documento = models.ForeignKey(
        DocumentoNormativo, on_delete=models.CASCADE, related_name="fragmentos"
    )
    referencia = models.CharField(max_length=120, help_text="Ej. Art. 14 / Capítulo III")
    contenido = models.TextField()
    #embedding = VectorField(dimensions=768, null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["referencia"])]




class Insumo(models.Model):
    class Categoria(models.TextChoices):
        LIMPIEZA = "limpieza", "Limpieza e higiene"
        ILUMINACION = "iluminacion", "Iluminación y eléctrico"
        PLOMERIA = "plomeria", "Plomería y bombeo"
        JARDINERIA = "jardinería", "Jardinería y exteriores"
        SEGURIDAD = "seguridad", "Seguridad y accesos"
        GASTO_VARIABLE = "gasto_variable", "Otro gasto variable"

    edificio = models.ForeignKey(Edificio, on_delete=models.CASCADE, related_name="insumos")
    area_comun = models.ForeignKey(
        AreaComun, on_delete=models.SET_NULL, null=True, blank=True, related_name="insumos"
    )
    nombre = models.CharField(max_length=140)
    categoria = models.CharField(max_length=30, choices=Categoria.choices, default=Categoria.LIMPIEZA)
    unidad_medida = models.CharField(max_length=30, default="unidad", help_text="Ej. litro, galón, caja, unidad, global")
    stock_minimo = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    prorrateable_alicuota = models.BooleanField(
        default=True, help_text="Indica si el gasto variable se prorratea entre unidades según alícuota"
    )
    activo = models.BooleanField(default=True)

    class Meta:
        unique_together = ("edificio", "nombre")
        ordering = ["nombre"]

    def __str__(self):
        return f"{self.edificio.codigo} - {self.nombre}"


class ControlInsumoMensual(models.Model):
    insumo = models.ForeignKey(Insumo, on_delete=models.CASCADE, related_name="controles_mensuales")
    orden_mantenimiento = models.ForeignKey(
        OrdenMantenimiento,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="insumos_consumidos",
    )
    periodo = models.CharField(max_length=7, help_text="Formato YYYY-MM")
    stock_inicial = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    cantidad_comprada = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    cantidad_consumida = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    stock_final = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    monto_gasto_variable = models.DecimalField(
        max_digits=12, decimal_places=2, help_text="Costo total del insumo o gasto variable en el período"
    )
    comprobante = models.CharField(max_length=80, blank=True, help_text="Nro. de factura o recibo")
    observaciones = models.TextField(blank=True)

    class Meta:
        unique_together = ("insumo", "periodo")
        ordering = ["-periodo", "insumo__nombre"]

    def __str__(self):
        return f"{self.insumo} ({self.periodo})"