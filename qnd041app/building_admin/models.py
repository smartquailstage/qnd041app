import re
from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Q, Sum
from django.utils import timezone

# from pgvector.django import VectorField

DOS_DECIMALES = Decimal("0.01")
UN_DECIMAL = Decimal("0.1")
CIEN = Decimal("100")
CERO = Decimal("0.00")
PORCENTAJE_CAJA_AHORRO = Decimal("0.05")

PERIODO_VALIDATOR = RegexValidator(
    regex=r"^\d{4}-(0[1-9]|1[0-2])$",
    message="El período debe tener el formato YYYY-MM (ej. 2026-12).",
)

TELEFONO_EC_VALIDATOR = RegexValidator(
    regex=r"^(?:\+593|593|0)(?:9\d{8}|[2-7]\d{7})$",
    message=(
        "Ingrese un número ecuatoriano válido sin espacios ni guiones: "
        "móvil (09XXXXXXXX o +5939XXXXXXXX) o fijo (02XXXXXXX o +5932XXXXXXX)."
    ),
)


def _redondear(valor: Decimal | None, precision: Decimal = DOS_DECIMALES) -> Decimal:
    return (valor or CERO).quantize(precision, rounding=ROUND_HALF_UP)


class Edificio(models.Model):
    nombre = models.CharField(max_length=150, unique=True)
    codigo = models.SlugField(unique=True)
    direccion = models.CharField(max_length=255)
    valor_total_proyecto = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=CERO,
        validators=[MinValueValidator(CERO)],
        verbose_name="Valor total del proyecto",
    )
    presupuesto_expensas_ordinarias = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=CERO,
        validators=[MinValueValidator(CERO)],
        verbose_name="Base expensas ordinarias",
    )
    presupuesto_expensas_extraordinarias = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=CERO,
        validators=[MinValueValidator(CERO)],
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

    edificio = models.ForeignKey(
        Edificio, on_delete=models.CASCADE, related_name="areas_comunes"
    )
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

    area_comun = models.ForeignKey(
        AreaComun, on_delete=models.CASCADE, related_name="limpiezas"
    )
    fecha_ejecucion = models.DateField()
    responsable = models.CharField(max_length=120)
    estado = models.CharField(
        max_length=20, choices=Estado.choices, default=Estado.COMPLETADA
    )
    observaciones = models.TextField(blank=True)

    class Meta:
        ordering = ["-fecha_ejecucion", "-id"]


class Unidad(models.Model):
    class ComplementoChoices(models.TextChoices):
        NINGUNO = "ninguno", "Ninguno"
        BODEGA = "bodega", "Bodega"
        ESTACIONAMIENTO = "estacionamiento", "Estacionamiento"
        TERRAZA = "terraza", "Terraza"

    edificio = models.ForeignKey(
        Edificio,
        on_delete=models.CASCADE,
        related_name="unidades",
    )
    codigo = models.CharField(max_length=40)
    piso_o_torre = models.CharField(max_length=60, blank=True)
    propietario_nombre = models.CharField(
        max_length=160,
        blank=True,
        verbose_name="Nombre del propietario",
    )
    telefono_contacto = models.CharField(
        max_length=16,
        blank=True,
        validators=[TELEFONO_EC_VALIDATOR],
        verbose_name="Número de contacto (Ecuador)",
        help_text="Ej. 0963521262, +593963521262 o 022345678.",
    )
    alicuota_porcentaje = models.DecimalField(
        max_digits=6,
        decimal_places=4,
        validators=[MinValueValidator(Decimal("0.0000"))],
    )
    complemento_incluido = models.CharField(
        max_length=20,
        choices=ComplementoChoices.choices,
        default=ComplementoChoices.NINGUNO,
        verbose_name="Complemento incluido",
        help_text="Indica si la unidad incluye bodega, estacionamiento o terraza.",
    )
    bodega_porcentaje = models.DecimalField(
        max_digits=6,
        decimal_places=4,
        default=Decimal("0.0000"),
        validators=[MinValueValidator(Decimal("0.0000"))],
        verbose_name="% Bodega",
    )
    estacionamiento_porcentaje = models.DecimalField(
        max_digits=6,
        decimal_places=4,
        default=Decimal("0.0000"),
        validators=[MinValueValidator(Decimal("0.0000"))],
        verbose_name="% Estacionamiento",
    )
    terraza_porcentaje = models.DecimalField(
        max_digits=6,
        decimal_places=4,
        default=Decimal("0.0000"),
        validators=[MinValueValidator(Decimal("0.0000"))],
        verbose_name="% Terraza",
    )
    valor_descuento = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=CERO,
        validators=[MinValueValidator(CERO)],
        verbose_name="Valor de descuento (USD)",
        help_text="Monto descontado del valor asignado del proyecto a esta unidad.",
    )

    class Meta:
        unique_together = ("edificio", "codigo")

    def __str__(self):
        if self.propietario_nombre:
            return f"{self.edificio.codigo} - {self.codigo} ({self.propietario_nombre})"
        return f"{self.edificio.codigo} - {self.codigo}"

    def clean(self):
        super().clean()
        if self.telefono_contacto:
            self.telefono_contacto = re.sub(r"[\s()-]+", "", self.telefono_contacto)

        descuento = _redondear(self.valor_descuento)
        self.valor_descuento = descuento

        errores = {}
        pct_complemento = self.porcentaje_complemento_activo
        if self.complemento_incluido != self.ComplementoChoices.NINGUNO and pct_complemento <= Decimal("0.0000"):
            campo_pct = f"{self.complemento_incluido}_porcentaje"
            errores[campo_pct] = (
                f"Ingrese el porcentaje de {self.get_complemento_incluido_display().lower()}."
            )

        if self.edificio_id:
            valor_bruto = _redondear(
                (self.edificio.valor_total_proyecto or CERO) * self.factor_alicuota
            )
            if descuento > valor_bruto:
                errores["valor_descuento"] = (
                    f"El descuento (${descuento}) no puede superar el valor bruto "
                    f"asignado (${valor_bruto})."
                )

        if errores:
            raise ValidationError(errores)

    def save(self, *args, **kwargs):
        if self.complemento_incluido == self.ComplementoChoices.NINGUNO:
            self.bodega_porcentaje = Decimal("0.0000")
            self.estacionamiento_porcentaje = Decimal("0.0000")
            self.terraza_porcentaje = Decimal("0.0000")
        elif self.complemento_incluido == self.ComplementoChoices.BODEGA:
            self.estacionamiento_porcentaje = Decimal("0.0000")
            self.terraza_porcentaje = Decimal("0.0000")
        elif self.complemento_incluido == self.ComplementoChoices.ESTACIONAMIENTO:
            self.bodega_porcentaje = Decimal("0.0000")
            self.terraza_porcentaje = Decimal("0.0000")
        elif self.complemento_incluido == self.ComplementoChoices.TERRAZA:
            self.bodega_porcentaje = Decimal("0.0000")
            self.estacionamiento_porcentaje = Decimal("0.0000")

        super().save(*args, **kwargs)

    @property
    def telefono_e164(self) -> str:
        """Devuelve el número normalizado en formato internacional +593... para WhatsApp."""
        if not self.telefono_contacto:
            return ""
        num = re.sub(r"[\s()-]+", "", self.telefono_contacto)
        if num.startswith("+593"):
            return num
        if num.startswith("593"):
            return f"+{num}"
        if num.startswith("0"):
            return f"+593{num[1:]}"
        return num

    @property
    def porcentaje_complemento_activo(self) -> Decimal:
        mapa = {
            self.ComplementoChoices.BODEGA: self.bodega_porcentaje,
            self.ComplementoChoices.ESTACIONAMIENTO: self.estacionamiento_porcentaje,
            self.ComplementoChoices.TERRAZA: self.terraza_porcentaje,
        }
        return mapa.get(self.complemento_incluido, Decimal("0.0000")) or Decimal("0.0000")

    @property
    def porcentaje_total(self) -> Decimal:
        base = self.alicuota_porcentaje or Decimal("0.0000")
        return base + self.porcentaje_complemento_activo

    @property
    def factor_alicuota(self) -> Decimal:
        return self.porcentaje_total / CIEN

    @property
    def valor_asignado_proyecto_bruto(self) -> Decimal:
        valor_proyecto = self.edificio.valor_total_proyecto or CERO
        return _redondear(valor_proyecto * self.factor_alicuota)

    @property
    def valor_asignado_proyecto(self) -> Decimal:
        bruto = self.valor_asignado_proyecto_bruto
        descuento = _redondear(self.valor_descuento)
        neto = bruto - descuento
        return neto if neto > CERO else CERO

    def calcular_expensa_ordinaria(self, base_ordinaria: Decimal | None = None) -> Decimal:
        base = (
            base_ordinaria
            if base_ordinaria is not None
            else (self.edificio.presupuesto_expensas_ordinarias or CERO)
        )
        return _redondear(base * self.factor_alicuota)

    def calcular_expensa_extraordinaria(
        self, base_extraordinaria: Decimal | None = None
    ) -> Decimal:
        base = (
            base_extraordinaria
            if base_extraordinaria is not None
            else (self.edificio.presupuesto_expensas_extraordinarias or CERO)
        )
        return _redondear(base * self.factor_alicuota)

    @property
    def expensa_ordinaria(self) -> Decimal:
        return self.calcular_expensa_ordinaria()

    @property
    def expensa_extraordinaria(self) -> Decimal:
        return self.calcular_expensa_extraordinaria()

    def calcular_expensa_sobre_proyecto(
        self,
        tasa_ordinaria: Decimal = CERO,
        tasa_extraordinaria: Decimal = CERO,
    ) -> dict[str, Decimal]:
        asignado = self.valor_asignado_proyecto
        ordinaria = _redondear(asignado * tasa_ordinaria)
        extraordinaria = _redondear(asignado * tasa_extraordinaria)
        return {
            "valor_asignado_proyecto": asignado,
            "expensa_ordinaria": ordinaria,
            "expensa_extraordinaria": extraordinaria,
            "total": _redondear(ordinaria + extraordinaria),
        }



# --- Imports adicionales necesarios ---
import math
from datetime import date

from django.core.validators import MaxValueValidator, MinValueValidator

# Último día del mes en que se puede pagar sin mora (del 1 al 5 inclusive).
DIA_LIMITE_PAGO = 5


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
    periodo = models.CharField(
        max_length=7,
        validators=[PERIODO_VALIDATOR],
        help_text="Formato YYYY-MM",
    )
    monto_alicuota = models.DecimalField(max_digits=12, decimal_places=2)
    monto_expensas_extra = models.DecimalField(
        max_digits=12, decimal_places=2, default=CERO
    )
    saldo_pendiente_anterior = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=CERO,
        validators=[MinValueValidator(CERO)],
        verbose_name="Saldo pendiente anterior",
        help_text="Saldo arrastrado de períodos anteriores no liquidado.",
    )
    meses_morosidad = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Meses de morosidad",
        help_text="Cantidad de meses acumulados en mora.",
    )
    # NUEVO: se ingresa a mano (tasa activa vigente del BCE, % anual / 12).
    porcentaje_interes_mora = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=CERO,
        validators=[MinValueValidator(CERO), MaxValueValidator(Decimal("100"))],
        verbose_name="Interés de mora (% mensual)",
        help_text=(
            "Porcentaje que se aplica por cada mes o fracción de mes vencido. "
            "Ejemplo: tasa BCE 6,94 % anual ÷ 12 = 0,58 % mensual."
        ),
    )
    monto_pagado = models.DecimalField(max_digits=12, decimal_places=2, default=CERO)
    estado = models.CharField(
        max_length=20,
        choices=EstadoPago.choices,
        default=EstadoPago.PENDIENTE,
    )
    es_historico = models.BooleanField(
        default=False,
        verbose_name="Registro histórico",
        help_text=(
            "Carga de períodos pasados: conserva el estado que ingreses y "
            "no genera interés de mora ni se marca vencido automáticamente."
        ),
    )
    # Ahora opcional: si se deja vacío se calcula (día 5 del mes del período).
    fecha_vencimiento = models.DateField(blank=True)

    class Meta:
        unique_together = ("unidad", "periodo")
        ordering = ["-periodo", "unidad__codigo"]

    def __str__(self):
        return f"{self.unidad} — {self.periodo}"

    # ------------------------------------------------------------------
    # Fechas y estado automáticos
    # ------------------------------------------------------------------
    @staticmethod
    def fecha_limite_de_periodo(periodo: str) -> date:
        anio, mes = (int(p) for p in periodo.split("-"))
        return date(anio, mes, DIA_LIMITE_PAGO)

    @property
    def esta_vencido_por_fecha(self) -> bool:
        """Vencido desde el día 6 del mes (la fecha límite es inclusiva)."""
        if self.es_historico:
            return False
        return bool(
            self.fecha_vencimiento
            and self.fecha_vencimiento < timezone.localdate()
        )

    def calcular_estado(self) -> str:
        if self.esta_pagado_completo:
            return self.EstadoPago.PAGADO
        if self.esta_vencido_por_fecha:
            return self.EstadoPago.VENCIDO
        if (self.monto_pagado or CERO) > CERO:
            return self.EstadoPago.PARCIAL
        return self.EstadoPago.PENDIENTE

    def save(self, *args, **kwargs):
        if not self.fecha_vencimiento and self.periodo:
            self.fecha_vencimiento = self.fecha_limite_de_periodo(self.periodo)
        if not self.es_historico:
            self.estado = self.calcular_estado()
        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            extra = {"fecha_vencimiento"} | (set() if self.es_historico else {"estado"})
            kwargs["update_fields"] = set(update_fields) | extra
        super().save(*args, **kwargs)

    @classmethod
    def marcar_vencidos(cls) -> int:
        """Pasa a VENCIDO lo impago fuera de plazo. Ejecutar a diario (cron/Celery)."""
        return (
            cls.objects.filter(
                fecha_vencimiento__lt=timezone.localdate(), es_historico=False
            )
            .exclude(estado__in=[cls.EstadoPago.PAGADO, cls.EstadoPago.VENCIDO])
            .update(estado=cls.EstadoPago.VENCIDO)
        )

    # ------------------------------------------------------------------
    # Montos
    # ------------------------------------------------------------------
    @property
    def monto_periodo(self) -> Decimal:
        return _redondear((self.monto_alicuota or CERO) + (self.monto_expensas_extra or CERO))

    @property
    def monto_total(self) -> Decimal:
        return _redondear(self.monto_periodo + (self.saldo_pendiente_anterior or CERO))

    @property
    def saldo_pendiente_periodo(self) -> Decimal:
        restante = self.monto_periodo - (self.monto_pagado or CERO)
        return _redondear(restante) if restante > CERO else CERO

    @property
    def saldo_pendiente(self) -> Decimal:
        restante = self.monto_total - (self.monto_pagado or CERO)
        return _redondear(restante) if restante > CERO else CERO

    # ------------------------------------------------------------------
    # Interés de mora
    # ------------------------------------------------------------------
    @property
    def meses_vencidos_periodo(self) -> int:
        """Meses o fracción de mes transcurridos desde el vencimiento."""
        if self.esta_pagado_completo or not self.esta_vencido_por_fecha:
            return 0
        dias = (timezone.localdate() - self.fecha_vencimiento).days
        return math.ceil(dias / 30)

    @property
    def valor_interes_mora(self) -> Decimal:
        """Interés simple sobre lo impago de este período (no capitaliza)."""
        meses = self.meses_vencidos_periodo
        tasa = self.porcentaje_interes_mora or CERO
        if meses <= 0 or tasa <= CERO:
            return CERO
        interes = self.saldo_pendiente_periodo * (tasa / CIEN) * meses
        return _redondear(interes)

    @property
    def valor_a_pagar(self) -> Decimal:
        """Saldo pendiente (incluye saldo anterior) + interés de mora."""
        return _redondear(self.saldo_pendiente + self.valor_interes_mora)

    # ------------------------------------------------------------------
    @property
    def esta_pagado_completo(self) -> bool:
        return self.saldo_pendiente == CERO

    @property
    def tiene_vencidos(self) -> bool:
        if self.esta_pagado_completo:
            return False
        if (self.meses_morosidad or 0) > 0:
            return True
        return self.estado == self.EstadoPago.VENCIDO or self.esta_vencido_por_fecha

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
        if total <= CERO:
            return CIEN
        pagado = self.monto_pagado or CERO
        if pagado >= total:
            return CIEN
        if pagado <= CERO:
            return Decimal("0.0")
        return _redondear((pagado / total) * CIEN, UN_DECIMAL)

    @property
    def porcentaje_faltante(self) -> Decimal:
        total = self.monto_total
        if total <= CERO or self.esta_pagado_completo:
            return Decimal("0.0")
        faltante = (self.saldo_pendiente / total) * CIEN
        return _redondear(min(max(faltante, Decimal("0.0")), CIEN), UN_DECIMAL)



from django.core.exceptions import ValidationError
from django.db import models


class DocumentoNormativo(models.Model):
    class TipoDoc(models.TextChoices):
        LEY_PH = "ley_propiedad_horizontal", "Ley de Propiedad Horizontal"
        REGLAMENTO = "reglamento_interno", "Reglamento Interno"
        ACTA = "acta", "Acta"

    edificio = models.ForeignKey(
        Edificio,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="documentos_normativos",
    )
    tipo_documento = models.CharField(
        max_length=40,
        choices=TipoDoc.choices,
        db_index=True,
    )
    titulo = models.CharField(max_length=200)
    vigente = models.BooleanField(default=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    # --- Campos exclusivos cuando tipo_documento == ACTA ---
    fecha_acta = models.DateField(
        null=True,
        blank=True,
        verbose_name="Fecha del acta",
    )
    quorum = models.CharField(
        max_length=160,
        blank=True,
        verbose_name="Quórum",
        help_text="Ej. 18 de 24 copropietarios (75%) o 65% de alícuotas.",
    )
    orden_del_dia = models.TextField(
        blank=True,
        verbose_name="Orden del día",
        help_text="Puntos tratados en la sesión (uno por línea).",
    )
    compromisos = models.TextField(
        blank=True,
        verbose_name="Compromisos / acuerdos",
        help_text="Responsables, tareas y fechas límite.",
    )

    class Meta:
        ordering = ["-fecha_acta", "-actualizado_en", "-id"]
        verbose_name = "Documento normativo"
        verbose_name_plural = "Documentos normativos"

    def __str__(self):
        if self.tipo_documento == self.TipoDoc.ACTA and self.fecha_acta:
            return f"{self.titulo} ({self.fecha_acta:%Y-%m-%d})"
        return self.titulo

    def clean(self):
        super().clean()
        errores = {}

        if self.tipo_documento == self.TipoDoc.ACTA:
            if not self.fecha_acta:
                errores["fecha_acta"] = "La fecha es obligatoria cuando el documento es un acta."
            if not (self.quorum or "").strip():
                errores["quorum"] = "El quórum es obligatorio cuando el documento es un acta."
            if not (self.orden_del_dia or "").strip():
                errores["orden_del_dia"] = "El orden del día es obligatorio cuando el documento es un acta."
            if not (self.compromisos or "").strip():
                errores["compromisos"] = "Los compromisos son obligatorios cuando el documento es un acta."

        if errores:
            raise ValidationError(errores)

    def save(self, *args, **kwargs):
        if self.tipo_documento != self.TipoDoc.ACTA:
            self.fecha_acta = None
            self.quorum = ""
            self.orden_del_dia = ""
            self.compromisos = ""
        else:
            self.quorum = (self.quorum or "").strip()
            self.orden_del_dia = (self.orden_del_dia or "").strip()
            self.compromisos = (self.compromisos or "").strip()

        super().save(*args, **kwargs)



class FragmentoNormativo(models.Model):
    documento = models.ForeignKey(
        DocumentoNormativo, on_delete=models.CASCADE, related_name="fragmentos"
    )
    referencia = models.CharField(max_length=120, help_text="Ej. Art. 14 / Capítulo III")
    contenido = models.TextField()
    # embedding = VectorField(dimensions=768, null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["referencia"])]


class PresupuestoEdificio(models.Model):
    class Estado(models.TextChoices):
        BORRADOR = "borrador", "Borrador"
        APROBADO = "aprobado", "Aprobado"
        CERRADO = "cerrado", "Cerrado"

    edificio = models.ForeignKey(
        Edificio,
        on_delete=models.CASCADE,
        related_name="presupuestos",
    )
    anio = models.PositiveSmallIntegerField(
        verbose_name="Año del período",
        help_text="Ejemplo: 2026, 2027",
    )
    flujo_disponible_usd = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=CERO,
        validators=[MinValueValidator(CERO)],
        verbose_name="Flujo disponible total (USD)",
        help_text="Ingreso o liquidez proyectada disponible para el período anual.",
    )
    estado = models.CharField(
        max_length=16,
        choices=Estado.choices,
        default=Estado.BORRADOR,
    )
    observaciones = models.TextField(blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("edificio", "anio")
        ordering = ["-anio", "edificio__codigo"]
        verbose_name = "Presupuesto de edificio"
        verbose_name_plural = "Presupuestos de edificios"

    def __str__(self):
        return f"{self.edificio.codigo} — Presupuesto {self.anio}"

    @property
    def total_egresos_usd(self) -> Decimal:
        total = self.renglones.aggregate(total=Sum("monto_usd"))["total"]
        return _redondear(total)

    @property
    def caja_ahorro_usd(self) -> Decimal:
        return _redondear((self.flujo_disponible_usd or CERO) * PORCENTAJE_CAJA_AHORRO)

    @property
    def flujo_neto_operativo_usd(self) -> Decimal:
        return _redondear((self.flujo_disponible_usd or CERO) - self.caja_ahorro_usd)

    @property
    def superavit_o_deficit_usd(self) -> Decimal:
        return _redondear(self.flujo_neto_operativo_usd - self.total_egresos_usd)

    def total_por_categoria(self, categoria: str) -> Decimal:
        total = self.renglones.filter(categoria=categoria).aggregate(
            total=Sum("monto_usd")
        )["total"]
        return _redondear(total)


class RenglonPresupuestoEdificio(models.Model):
    class Categoria(models.TextChoices):
        MANTENIMIENTOS = "mantenimientos", "Mantenimientos"
        SERVICIOS_BASICOS = "servicios_basicos", "Servicios básicos"
        SERVICIOS = "servicios", "Servicios"
        VARIOS = "varios", "Varios"

    class RubroMantenimiento(models.TextChoices):
        ASCENSORES = "ascensores", "Ascensores"
        PUERTAS = "puertas", "Puertas"
        GENERAL = "general", "General"
        BOMBAS_PRESION = "bombas_presion", "Bombas de presión"
        CERCA_PERIMETRAL = "cerca_perimetral", "Cerca perimetral"
        CAMARAS = "camaras", "Cámaras"
        CISTERNA = "cisterna", "Cisterna"
        GIMNASIO = "gimnasio", "Gimnasio"
        SISTEMA_HIDRONEUMATICO = "sistema_hidroneumatico", "Sistema hidroneumático"
        JARDINES = "jardines", "Jardines"
        EXTINTORES = "extintores", "Extintores"
        GENERADOR = "generador", "Generador"
        CONTROL_PLAGAS = "control_plagas", "Control de plagas"

    class RubroServicioBasico(models.TextChoices):
        EMPRESA_ELECTRICA = "empresa_electrica", "Empresa eléctrica"
        AGUA_POTABLE = "agua_potable", "Empresa de agua potable"
        RECOLECCION_BASURA = "recoleccion_basura", "Tasa de recolección de basura"

    class RubroServicio(models.TextChoices):
        ADMINISTRACION = "administracion", "Administración"
        SEGURIDAD_VIGILANCIA = "seguridad_vigilancia", "Seguridad y vigilancia"
        SEGUROS = "seguros", "Seguros"
        LEGALES = "legales", "Legales"
        LIMPIEZA = "limpieza", "Limpieza"

    class RubroVarios(models.TextChoices):
        SUMINISTROS_LIMPIEZA = "suministros_limpieza", "Suministros de limpieza"
        GASTOS_BANCARIOS = "gastos_bancarios", "Gastos bancarios"
        COMBUSTIBLE_GENERADOR = "combustible_generador", "Combustible de generador"
        FONDO_ROTATIVO = "fondo_rotativo", "Fondo rotativo"
        CHEQUERA = "chequera", "Chequera"

    presupuesto = models.ForeignKey(
        PresupuestoEdificio,
        on_delete=models.CASCADE,
        related_name="renglones",
    )
    categoria = models.CharField(
        max_length=24,
        choices=Categoria.choices,
        verbose_name="Categoría",
    )
    rubro_mantenimiento = models.CharField(
        max_length=32,
        choices=RubroMantenimiento.choices,
        blank=True,
        verbose_name="Rubro de mantenimiento",
    )
    rubro_servicio_basico = models.CharField(
        max_length=32,
        choices=RubroServicioBasico.choices,
        blank=True,
        verbose_name="Rubro de servicio básico",
    )
    rubro_servicio = models.CharField(
        max_length=32,
        choices=RubroServicio.choices,
        blank=True,
        verbose_name="Rubro de servicio",
    )
    rubro_varios = models.CharField(
        max_length=32,
        choices=RubroVarios.choices,
        blank=True,
        verbose_name="Rubro de varios",
    )
    monto_usd = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=CERO,
        validators=[MinValueValidator(CERO)],
        verbose_name="Monto anual (USD)",
    )
    notas = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["categoria", "id"]
        verbose_name = "Rubro de presupuesto"
        verbose_name_plural = "Rubros de presupuesto"
        constraints = [
            models.UniqueConstraint(
                fields=["presupuesto", "categoria", "rubro_mantenimiento"],
                condition=Q(categoria="mantenimientos"),
                name="uniq_presupuesto_mant_rubro",
            ),
            models.UniqueConstraint(
                fields=["presupuesto", "categoria", "rubro_servicio_basico"],
                condition=Q(categoria="servicios_basicos"),
                name="uniq_presupuesto_basico_rubro",
            ),
            models.UniqueConstraint(
                fields=["presupuesto", "categoria", "rubro_servicio"],
                condition=Q(categoria="servicios"),
                name="uniq_presupuesto_serv_rubro",
            ),
            models.UniqueConstraint(
                fields=["presupuesto", "categoria", "rubro_varios"],
                condition=Q(categoria="varios"),
                name="uniq_presupuesto_varios_rubro",
            ),
        ]

    @property
    def codigo_rubro(self) -> str:
        mapa = {
            self.Categoria.MANTENIMIENTOS: self.rubro_mantenimiento,
            self.Categoria.SERVICIOS_BASICOS: self.rubro_servicio_basico,
            self.Categoria.SERVICIOS: self.rubro_servicio,
            self.Categoria.VARIOS: self.rubro_varios,
        }
        return mapa.get(self.categoria, "")

    @property
    def rubro_display(self) -> str:
        mapa = {
            self.Categoria.MANTENIMIENTOS: self.get_rubro_mantenimiento_display,
            self.Categoria.SERVICIOS_BASICOS: self.get_rubro_servicio_basico_display,
            self.Categoria.SERVICIOS: self.get_rubro_servicio_display,
            self.Categoria.VARIOS: self.get_rubro_varios_display,
        }
        fn = mapa.get(self.categoria)
        return fn() if fn else "—"

    def clean(self):
        super().clean()
        campos = {
            self.Categoria.MANTENIMIENTOS: "rubro_mantenimiento",
            self.Categoria.SERVICIOS_BASICOS: "rubro_servicio_basico",
            self.Categoria.SERVICIOS: "rubro_servicio",
            self.Categoria.VARIOS: "rubro_varios",
        }
        campo_activo = campos.get(self.categoria)
        if not campo_activo:
            raise ValidationError({"categoria": "Categoría inválida."})

        errores = {}
        for cat, nombre_campo in campos.items():
            valor = getattr(self, nombre_campo)
            if cat == self.categoria and not valor:
                errores[nombre_campo] = "Debe seleccionar un rubro para esta categoría."
            elif cat != self.categoria and valor:
                errores[nombre_campo] = "No aplica para la categoría seleccionada."

        if errores:
            raise ValidationError(errores)

    def save(self, *args, **kwargs):
        self.monto_usd = _redondear(self.monto_usd)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.get_categoria_display()} — {self.rubro_display}: ${self.monto_usd:,.2f}"


from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models


def _ruta_proforma_mantenimiento(instance, filename):
    edificio_codigo = instance.edificio.codigo if instance.edificio_id else "sin_edificio"
    return f"mantenimientos/{edificio_codigo}/proformas/{filename}"


PROFORMA_VALIDATOR = FileExtensionValidator(
    allowed_extensions=["pdf", "png", "jpg", "jpeg", "webp"],
    message="Solo se permiten archivos PDF o imágenes (PNG, JPG, JPEG, WEBP).",
)


class OrdenMantenimiento(models.Model):
    class TipoMantenimiento(models.TextChoices):
        PREVENTIVO = "preventivo", "Preventivo"
        CORRECTIVO = "correctivo", "Correctivo"

    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        EN_PROCESO = "en_proceso", "En proceso"
        CERRADO = "cerrado", "Cerrado"

    class ProformaAprobada(models.TextChoices):
        NINGUNA = "ninguna", "No aprobada / Pendiente"
        PROFORMA_1 = "proforma_1", "Proforma 1 aprobada"
        PROFORMA_2 = "proforma_2", "Proforma 2 aprobada"
        PROFORMA_3 = "proforma_3", "Proforma 3 aprobada"

    edificio = models.ForeignKey(
        Edificio, on_delete=models.CASCADE, related_name="mantenimientos"
    )
    area_comun = models.ForeignKey(
        AreaComun,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mantenimientos",
    )
    rubro = models.CharField(
        max_length=32,
        choices=RenglonPresupuestoEdificio.RubroMantenimiento.choices,
        default=RenglonPresupuestoEdificio.RubroMantenimiento.GENERAL,
        db_index=True,
        verbose_name="Rubro de mantenimiento",
        help_text="Alineado con el catálogo de egresos del presupuesto anual.",
    )
    tipo = models.CharField(max_length=20, choices=TipoMantenimiento.choices)
    titulo = models.CharField(max_length=180)
    descripcion = models.TextField(blank=True)
    estado = models.CharField(
        max_length=20, choices=Estado.choices, default=Estado.PENDIENTE
    )
    fecha_programada = models.DateField()
    fecha_cierre = models.DateField(null=True, blank=True)
    costo_estimado = models.DecimalField(max_digits=12, decimal_places=2, default=CERO)
    costo_real = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )

    proforma_1_proveedor = models.CharField("Proveedor proforma 1", max_length=180, blank=True)
    proforma_1_valor = models.DecimalField("Valor proforma 1", max_digits=12, decimal_places=2, null=True, blank=True)
    proforma_2_proveedor = models.CharField("Proveedor proforma 2", max_length=180, blank=True)
    proforma_2_valor = models.DecimalField("Valor proforma 2", max_digits=12, decimal_places=2, null=True, blank=True)
    proforma_3_proveedor = models.CharField("Proveedor proforma 3", max_length=180, blank=True)
    proforma_3_valor = models.DecimalField("Valor proforma 3", max_digits=12, decimal_places=2, null=True, blank=True)

    # --- Proformas de mantenimiento ---
    proforma_1 = models.FileField(
        upload_to=_ruta_proforma_mantenimiento,
        validators=[PROFORMA_VALIDATOR],
        null=True,
        blank=True,
        verbose_name="Proforma 1",
    )
    proforma_2 = models.FileField(
        upload_to=_ruta_proforma_mantenimiento,
        validators=[PROFORMA_VALIDATOR],
        null=True,
        blank=True,
        verbose_name="Proforma 2",
    )
    proforma_3 = models.FileField(
        upload_to=_ruta_proforma_mantenimiento,
        validators=[PROFORMA_VALIDATOR],
        null=True,
        blank=True,
        verbose_name="Proforma 3",
    )
    proforma_aprobada = models.CharField(
        max_length=16,
        choices=ProformaAprobada.choices,
        default=ProformaAprobada.NINGUNA,
        verbose_name="Estado de aprobación de proforma",
    )

    class Meta:
        ordering = ["-fecha_programada", "-id"]

    def __str__(self):
        return f"[{self.get_rubro_display()}] {self.titulo}"

    @property
    def proformas(self):
        lista = []
        for n in (1, 2, 3):
            proveedor = getattr(self, f"proforma_{n}_proveedor")
            valor = getattr(self, f"proforma_{n}_valor")
            if proveedor or valor is not None or getattr(self, f"proforma_{n}"):
                lista.append({
                    "numero": n,
                    "proveedor": proveedor or "Sin proveedor",
                    "valor": valor,
                    "aprobada": self.proforma_aprobada == f"proforma_{n}",
                })
        return lista

    @property
    def esta_proforma_aprobada(self) -> bool:
        return self.proforma_aprobada != self.ProformaAprobada.NINGUNA

    @property
    def archivo_proforma_aprobada(self):
        mapa = {
            self.ProformaAprobada.PROFORMA_1: self.proforma_1,
            self.ProformaAprobada.PROFORMA_2: self.proforma_2,
            self.ProformaAprobada.PROFORMA_3: self.proforma_3,
        }
        return mapa.get(self.proforma_aprobada)

    def clean(self):
        super().clean()
        if self.proforma_aprobada != self.ProformaAprobada.NINGUNA:
            archivo = self.archivo_proforma_aprobada
            if not archivo:
                raise ValidationError(
                    {
                        "proforma_aprobada": (
                            f"No puedes marcar {self.get_proforma_aprobada_display().lower()} "
                            "si no has subido ese archivo."
                        )
                    }
                )


class Insumo(models.Model):
    class Categoria(models.TextChoices):
        LIMPIEZA = "limpieza", "Limpieza e higiene"
        ILUMINACION = "iluminacion", "Iluminación y eléctrico"
        PLOMERIA = "plomeria", "Plomería y bombeo"
        JARDINERIA = "jardineria", "Jardinería y exteriores"
        SEGURIDAD = "seguridad", "Seguridad y accesos"
        GASTO_VARIABLE = "gasto_variable", "Otro gasto variable"

    edificio = models.ForeignKey(Edificio, on_delete=models.CASCADE, related_name="insumos")
    area_comun = models.ForeignKey(
        AreaComun, on_delete=models.SET_NULL, null=True, blank=True, related_name="insumos"
    )
    nombre = models.CharField(max_length=140)
    categoria = models.CharField(
        max_length=30, choices=Categoria.choices, default=Categoria.LIMPIEZA
    )
    unidad_medida = models.CharField(
        max_length=30,
        default="unidad",
        help_text="Ej. litro, galón, caja, unidad, global",
    )
    stock_minimo = models.DecimalField(max_digits=12, decimal_places=2, default=CERO)
    prorrateable_alicuota = models.BooleanField(
        default=True,
        help_text="Indica si el gasto variable se prorratea entre unidades según alícuota",
    )
    activo = models.BooleanField(default=True)

    class Meta:
        unique_together = ("edificio", "nombre")
        ordering = ["nombre"]

    def __str__(self):
        return f"{self.edificio.codigo} - {self.nombre}"


class ControlInsumoMensual(models.Model):
    insumo = models.ForeignKey(
        Insumo, on_delete=models.CASCADE, related_name="controles_mensuales"
    )
    orden_mantenimiento = models.ForeignKey(
        OrdenMantenimiento,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="insumos_consumidos",
    )
    periodo = models.CharField(
        max_length=7,
        validators=[PERIODO_VALIDATOR],
        help_text="Formato YYYY-MM",
    )
    stock_inicial = models.DecimalField(max_digits=12, decimal_places=2, default=CERO)
    cantidad_comprada = models.DecimalField(max_digits=12, decimal_places=2, default=CERO)
    cantidad_consumida = models.DecimalField(max_digits=12, decimal_places=2, default=CERO)
    stock_final = models.DecimalField(max_digits=12, decimal_places=2, default=CERO)
    monto_gasto_variable = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Costo total del insumo o gasto variable en el período",
    )
    comprobante = models.CharField(
        max_length=80, blank=True, help_text="Nro. de factura o recibo"
    )
    observaciones = models.TextField(blank=True)

    class Meta:
        unique_together = ("insumo", "periodo")
        ordering = ["-periodo", "insumo__nombre"]

    def __str__(self):
        return f"{self.insumo} ({self.periodo})"



class Comunicado(models.Model):
    class Tipo(models.TextChoices):
        GENERAL = "general", "General"
        PARTICULAR = "particular", "Particular"

    class Estado(models.TextChoices):
        BORRADOR = "borrador", "Borrador"
        EMITIDO = "emitido", "Emitido"
        ENVIADO = "enviado", "Enviado"

    edificio = models.ForeignKey(
        Edificio,
        on_delete=models.CASCADE,
        related_name="comunicados",
    )
    tipo = models.CharField(
        max_length=16,
        choices=Tipo.choices,
        default=Tipo.GENERAL,
        db_index=True,
        verbose_name="Tipo de comunicado",
    )
    estado = models.CharField(
        max_length=16,
        choices=Estado.choices,
        default=Estado.BORRADOR,
    )
    fecha_emision = models.DateField(default=timezone.localdate)

    # --- Campos para comunicado GENERAL (informe global y morosidad) ---
    periodo = models.CharField(
        max_length=7,
        blank=True,
        validators=[PERIODO_VALIDATOR],
        help_text="Formato YYYY-MM (ej. 2026-12).",
    )
    total_facturado_usd = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=CERO,
        validators=[MinValueValidator(CERO)],
        verbose_name="Total facturado (USD)",
    )
    total_recaudado_usd = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=CERO,
        validators=[MinValueValidator(CERO)],
        verbose_name="Total recaudado de expensas (USD)",
    )
    porcentaje_recaudacion = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=CERO,
        validators=[MinValueValidator(CERO)],
        verbose_name="% de recaudación",
    )
    unidades_morosas_count = models.PositiveIntegerField(
        default=0,
        verbose_name="Cantidad de unidades morosas",
    )
    total_morosidad_usd = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=CERO,
        validators=[MinValueValidator(CERO)],
        verbose_name="Valor total de morosidad (USD)",
    )
    meses_morosidad_acumulados = models.PositiveIntegerField(
        default=0,
        verbose_name="Meses de morosidad acumulados",
    )
    unidades_morosas_detalle = models.TextField(
        blank=True,
        verbose_name="Detalle de unidades morosas y valores",
        help_text="Ej. Apto 302 (Juan Pérez): $240.00 (2 m) — uno por línea.",
    )

    # --- Campos para comunicado PARTICULAR ---
    unidad = models.ForeignKey(
        Unidad,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="comunicados",
        verbose_name="Unidad",
    )
    propietario_nombre = models.CharField(
        max_length=160,
        blank=True,
        verbose_name="Nombre del propietario",
    )
    asunto = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Asunto",
    )
    cuerpo = models.TextField(
        blank=True,
        verbose_name="Contenido del comunicado",
    )

    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-fecha_emision", "-id"]
        verbose_name = "Comunicado"
        verbose_name_plural = "Comunicados"

    def __str__(self):
        if self.tipo == self.Tipo.PARTICULAR:
            ref = self.unidad.codigo if self.unidad else "Sin unidad"
            return f"[Particular] {self.edificio.codigo} — {ref}: {self.asunto or 'Sin asunto'}"
        return f"[General] {self.edificio.codigo} — Informe {self.periodo or 's/p'}"

    def clean(self):
        super().clean()
        errores = {}

        if self.unidad and self.unidad.edificio_id != self.edificio_id:
            errores["unidad"] = "La unidad seleccionada no pertenece al edificio indicado."

        if self.tipo == self.Tipo.PARTICULAR:
            if not self.unidad:
                errores["unidad"] = "Seleccione una unidad para el comunicado particular."
            nombre_prop = (self.propietario_nombre or "").strip()
            if not nombre_prop and self.unidad:
                nombre_prop = (self.unidad.propietario_nombre or "").strip()
            if not nombre_prop:
                errores["propietario_nombre"] = "Indique el nombre del propietario."
            if not (self.asunto or "").strip():
                errores["asunto"] = "El asunto es obligatorio en comunicados particulares."
            if not (self.cuerpo or "").strip():
                errores["cuerpo"] = "El texto del comunicado es obligatorio."
        else:
            if not (self.periodo or "").strip():
                errores["periodo"] = "El período (YYYY-MM) es obligatorio en comunicados generales."
            if (self.total_recaudado_usd or CERO) > (self.total_facturado_usd or CERO) and (self.total_facturado_usd or CERO) > CERO:
                # Permite pagos arrastrados sin bloquear, pero avisa si prefieres estricta validación
                pass

        if errores:
            raise ValidationError(errores)

    def save(self, *args, **kwargs):
        if self.tipo == self.Tipo.PARTICULAR:
            if self.unidad and not (self.propietario_nombre or "").strip():
                self.propietario_nombre = self.unidad.propietario_nombre or ""
            self.total_facturado_usd = CERO
            self.total_recaudado_usd = CERO
            self.porcentaje_recaudacion = CERO
            self.unidades_morosas_count = 0
            self.total_morosidad_usd = CERO
            self.meses_morosidad_acumulados = 0
            self.unidades_morosas_detalle = ""
        else:
            self.total_facturado_usd = _redondear(self.total_facturado_usd)
            self.total_recaudado_usd = _redondear(self.total_recaudado_usd)
            self.total_morosidad_usd = _redondear(self.total_morosidad_usd)
            if self.total_facturado_usd > CERO:
                pct = (self.total_recaudado_usd / self.total_facturado_usd) * CIEN
                self.porcentaje_recaudacion = _redondear(pct)
            else:
                self.porcentaje_recaudacion = CERO
            self.unidad = None
            self.propietario_nombre = ""
            self.asunto = ""
            self.cuerpo = ""

        super().save(*args, **kwargs)


from decimal import Decimal
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MinValueValidator, RegexValidator
from django.db import models
from django.utils import timezone


def _ruta_comprobante_egreso(instance, filename):
    codigo = instance.edificio.codigo if instance.edificio_id else "sin_edificio"
    fecha = instance.fecha_emision or timezone.localdate()
    return f"egresos/{codigo}/{fecha:%Y/%m}/{filename}"


COMPROBANTE_VALIDATOR = FileExtensionValidator(
    allowed_extensions=["pdf", "xml", "png", "jpg", "jpeg", "webp"],
    message="Solo se permiten comprobantes en PDF, XML o imágenes (PNG, JPG, JPEG, WEBP).",
)

RUC_CI_VALIDATOR = RegexValidator(
    regex=r"^(\d{10}|\d{13})$",
    message="Ingrese un RUC (13 dígitos) o cédula (10 dígitos) válido.",
)


class EgresoEdificio(models.Model):
    class RubroEgreso(models.TextChoices):
        GENERAL = "general", "General"
        SERVICIOS = "servicios", "Servicios"
        LIMPIEZA = "limpieza", "Limpieza"
        SEGURIDAD = "seguridad", "Seguridad"
        ADMINISTRACION = "administracion", "Administración"
        LUZ = "luz", "Luz"
        AGUA = "agua", "Agua"

    class TipoComprobante(models.TextChoices):
        FACTURA = "factura", "Factura"
        NOTA_VENTA = "nota_venta", "Nota de venta"
        LIQUIDACION_COMPRA = "liquidacion_compra", "Liquidación de compra"
        RECIBO = "recibo", "Recibo / Comprobante interno"
        NOTA_DEBITO = "nota_debito", "Nota de débito"

    class CategoriaEgreso(models.TextChoices):
        ORDINARIO = "ordinario", "Ordinario (expensa común)"
        EXTRAORDINARIO = "extraordinario", "Extraordinario"
        FONDO_RESERVA = "fondo_reserva", "Fondo de reserva"

    class MetodoPago(models.TextChoices):
        TRANSFERENCIA = "transferencia", "Transferencia bancaria"
        DEPOSITO = "deposito", "Depósito"
        CHEQUE = "cheque", "Cheque"
        EFECTIVO = "efectivo", "Efectivo / Caja chica"
        TARJETA = "tarjeta", "Tarjeta corporativa"

    class EstadoPago(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente de pago"
        PAGADO = "pagado", "Pagado"
        ANULADO = "anulado", "Anulado"

    edificio = models.ForeignKey(
        Edificio,
        on_delete=models.CASCADE,
        related_name="egresos",
    )
    orden_mantenimiento = models.ForeignKey(
        OrdenMantenimiento,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="egresos",
        verbose_name="Orden de mantenimiento",
    )
    area_comun = models.ForeignKey(
        AreaComun,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="egresos",
        verbose_name="Área común",
    )
    rubro = models.CharField(
        max_length=32,
        choices=RubroEgreso.choices,
        default=RubroEgreso.GENERAL,
        db_index=True,
        verbose_name="Rubro presupuestario",
    )
    categoria = models.CharField(
        max_length=20,
        choices=CategoriaEgreso.choices,
        default=CategoriaEgreso.ORDINARIO,
        db_index=True,
    )

    # --- Datos del proveedor y comprobante ---
    proveedor_nombre = models.CharField(
        max_length=180,
        verbose_name="Proveedor / Razón social",
    )
    proveedor_identificacion = models.CharField(
        max_length=13,
        blank=True,
        validators=[RUC_CI_VALIDATOR],
        verbose_name="RUC / CI proveedor",
    )
    tipo_comprobante = models.CharField(
        max_length=24,
        choices=TipoComprobante.choices,
        default=TipoComprobante.FACTURA,
    )
    numero_comprobante = models.CharField(
        max_length=40,
        verbose_name="Número de factura / comprobante",
        help_text="Ej. 001-001-000001234.",
    )
    clave_acceso_sri = models.CharField(
        max_length=49,
        blank=True,
        verbose_name="Clave de acceso / Autorización SRI",
    )
    concepto = models.CharField(max_length=240)
    observaciones = models.TextField(blank=True)

    # --- Fechas y período contable ---
    fecha_emision = models.DateField(db_index=True, verbose_name="Fecha de emisión")
    fecha_vencimiento = models.DateField(
        null=True, blank=True, verbose_name="Fecha de vencimiento"
    )
    fecha_pago = models.DateField(null=True, blank=True, verbose_name="Fecha de pago")
    periodo_anio = models.PositiveSmallIntegerField(db_index=True)
    periodo_mes = models.PositiveSmallIntegerField(db_index=True)

    # --- Montos e impuestos ---
    subtotal_gravado = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=CERO,
        validators=[MinValueValidator(CERO)],
        verbose_name="Subtotal gravado (IVA)",
    )
    subtotal_cero = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=CERO,
        validators=[MinValueValidator(CERO)],
        verbose_name="Subtotal tarifa 0%",
    )
    iva_monto = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=CERO,
        validators=[MinValueValidator(CERO)],
        verbose_name="IVA",
    )
    retencion_fuente = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=CERO,
        validators=[MinValueValidator(CERO)],
        verbose_name="Retención en la fuente",
    )
    retencion_iva = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=CERO,
        validators=[MinValueValidator(CERO)],
        verbose_name="Retención de IVA",
    )
    total_comprobante = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=CERO,
        validators=[MinValueValidator(CERO)],
        verbose_name="Total comprobante",
    )

    # --- Tesorería y soporte ---
    estado = models.CharField(
        max_length=16,
        choices=EstadoPago.choices,
        default=EstadoPago.PENDIENTE,
        db_index=True,
    )
    metodo_pago = models.CharField(
        max_length=20,
        choices=MetodoPago.choices,
        blank=True,
        verbose_name="Método de pago",
    )
    referencia_pago = models.CharField(
        max_length=80,
        blank=True,
        verbose_name="Referencia / N.º transferencia o cheque",
    )
    archivo_comprobante = models.FileField(
        upload_to=_ruta_comprobante_egreso,
        validators=[COMPROBANTE_VALIDATOR],
        null=True,
        blank=True,
        verbose_name="Archivo de factura / soporte",
    )

    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-fecha_emision", "-id"]
        verbose_name = "Egreso del edificio"
        verbose_name_plural = "Egresos del edificio"
        indexes = [
            models.Index(fields=["edificio", "periodo_anio", "periodo_mes"]),
            models.Index(fields=["edificio", "estado"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["edificio", "proveedor_identificacion", "numero_comprobante"],
                condition=~models.Q(numero_comprobante=""),
                name="uniq_egreso_comprobante_por_edificio",
            ),
        ]

    def __str__(self):
        return f"{self.edificio.codigo} | {self.numero_comprobante} - {self.proveedor_nombre}"

    @property
    def subtotal_total(self) -> Decimal:
        return _redondear(
            (self.subtotal_gravado or CERO) + (self.subtotal_cero or CERO)
        )

    @property
    def total_retenciones(self) -> Decimal:
        return _redondear(
            (self.retencion_fuente or CERO) + (self.retencion_iva or CERO)
        )

    @property
    def valor_neto_a_pagar(self) -> Decimal:
        neto = (self.total_comprobante or CERO) - self.total_retenciones
        return neto if neto > CERO else CERO

    def clean(self):
        super().clean()
        errores = {}

        if self.fecha_emision:
            if not self.periodo_anio:
                self.periodo_anio = self.fecha_emision.year
            if not self.periodo_mes:
                self.periodo_mes = self.fecha_emision.month

        if self.periodo_mes and not (1 <= self.periodo_mes <= 12):
            errores["periodo_mes"] = "El mes del período debe estar entre 1 y 12."

        calculado_total = _redondear(
            (self.subtotal_gravado or CERO)
            + (self.subtotal_cero or CERO)
            + (self.iva_monto or CERO)
        )
        if self.total_comprobante and self.total_comprobante != calculado_total:
            errores["total_comprobante"] = (
                f"El total (${self.total_comprobante}) no coincide con "
                f"subtotal gravado + subtotal 0% + IVA (${calculado_total})."
            )

        if self.estado == self.EstadoPago.PAGADO and not self.fecha_pago:
            errores["fecha_pago"] = "Indica la fecha de pago cuando el egreso está pagado."

        if (
            self.orden_mantenimiento_id
            and self.edificio_id
            and self.orden_mantenimiento.edificio_id != self.edificio_id
        ):
            errores["orden_mantenimiento"] = (
                "La orden de mantenimiento pertenece a otro edificio."
            )

        if errores:
            raise ValidationError(errores)

    def save(self, *args, **kwargs):
        if self.fecha_emision:
            self.periodo_anio = self.periodo_anio or self.fecha_emision.year
            self.periodo_mes = self.periodo_mes or self.fecha_emision.month

        if not self.total_comprobante or self.total_comprobante == CERO:
            self.total_comprobante = _redondear(
                (self.subtotal_gravado or CERO)
                + (self.subtotal_cero or CERO)
                + (self.iva_monto or CERO)
            )

        if (
            self.estado == self.EstadoPago.PAGADO
            and self.orden_mantenimiento_id
            and self.orden_mantenimiento.costo_real is None
        ):
            self.orden_mantenimiento.costo_real = self.valor_neto_a_pagar
            self.orden_mantenimiento.save(update_fields=["costo_real"])

        super().save(*args, **kwargs)




class Cita(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        CONFIRMADA = "confirmada", "Confirmada"
        CANCELADA = "cancelada", "Cancelada"

    edificio = models.ForeignKey(Edificio, on_delete=models.CASCADE, related_name="citas")
    unidad = models.ForeignKey(Unidad, on_delete=models.SET_NULL, null=True, blank=True, related_name="citas")
    telefono_solicitante = models.CharField(max_length=16, validators=[TELEFONO_EC_VALIDATOR])
    motivo = models.CharField(max_length=200)
    fecha_hora = models.DateTimeField(db_index=True)
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.CONFIRMADA)
    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("edificio", "fecha_hora")
        ordering = ["fecha_hora"]
