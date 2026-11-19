from django.conf import settings
from django.db import models

from .validators import validar_ciudad, validar_nit


class EstadoEmpresa(models.TextChoices):
    POR_REVISION = "por_revision", "Por revisión"
    VISIBLE = "visible", "Visible"
    OCULTA = "oculta", "Oculta"


class Sector(models.TextChoices):
    TECNOLOGIA = "tecnologia", "Tecnología"
    FINANZAS = "finanzas", "Finanzas y seguros"
    SALUD = "salud", "Salud"
    EDUCACION = "educacion", "Educación"
    COMERCIO = "comercio", "Comercio"
    MANUFACTURA = "manufactura", "Manufactura e industria"
    CONSTRUCCION = "construccion", "Construcción"
    LOGISTICA = "logistica", "Logística y transporte"
    CONSULTORIA = "consultoria", "Consultoría y servicios profesionales"
    TURISMO = "turismo", "Turismo y hotelería"
    PUBLICO = "publico", "Sector público"
    OTRO = "otro", "Otro"


class Empresa(models.Model):
    razon_social = models.CharField(max_length=150)
    nit = models.CharField(max_length=11, unique=True, validators=[validar_nit])
    sector = models.CharField(max_length=20, choices=Sector.choices)
    ciudad = models.CharField(max_length=60, validators=[validar_ciudad])
    descripcion = models.TextField(blank=True)
    estado = models.CharField(
        max_length=20, choices=EstadoEmpresa.choices, default=EstadoEmpresa.POR_REVISION
    )
    # Quién la registró. No se expone en la API: revelaría dónde hizo la práctica.
    creada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name="empresas_creadas",
    )
    # Si era un duplicado, apunta a la empresa real
    redirigida_a = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="duplicadas"
    )
    motivo_rechazo = models.TextField(blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["razon_social"]

    def __str__(self):
        return f"{self.razon_social} ({self.nit})"
