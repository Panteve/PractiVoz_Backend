from django.conf import settings
from django.db import models

from .validators import validar_cargo


class EstadoPractica(models.TextChoices):
    ACTIVA = "activa", "Activa"
    ANULADA = "anulada", "Anulada"


class Practica(models.Model):
    # PROTECT: no se puede borrar físicamente un usuario o una empresa que tenga prácticas
    estudiante = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="practicas"
    )
    # Referencia en texto ("app.Modelo") para no importar la app empresas desde aquí
    empresa = models.ForeignKey("empresas.Empresa", on_delete=models.PROTECT, related_name="practicas")
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    cargo = models.CharField(max_length=100, blank=True, validators=[validar_cargo])
    estado = models.CharField(max_length=20, choices=EstadoPractica.choices, default=EstadoPractica.ACTIVA)
    fecha_anulacion = models.DateTimeField(null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha_inicio"]
        constraints = [
            # Respaldo en la BD de la regla "fin no puede ser antes que inicio"
            models.CheckConstraint(
                condition=models.Q(fecha_fin__gte=models.F("fecha_inicio")),
                name="practica_fin_despues_de_inicio",
            ),
        ]

    def __str__(self):
        return f"{self.estudiante_id} en {self.empresa_id} ({self.fecha_inicio} a {self.fecha_fin})"
