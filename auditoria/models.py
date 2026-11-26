from django.conf import settings
from django.db import models

MOTIVO_MIN = 10
MOTIVO_MAX = 500


class RegistroSoloLecturaError(Exception):
    """Un registro de auditoría no se edita ni se borra."""


class ConsultaAutorQuerySet(models.QuerySet):
    # Bloquea también los cambios masivos (QuerySet.update / delete)
    def update(self, **kwargs):
        raise RegistroSoloLecturaError("El registro de auditoría es de solo lectura")

    def delete(self):
        raise RegistroSoloLecturaError("El registro de auditoría es de solo lectura")


class ConsultaAutor(models.Model):
    """Cada vez que un admin consulta quién escribió una evaluación (o su comentario)."""

    # PROTECT: mientras exista el registro, ni el admin ni la evaluación se pueden borrar
    admin = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="consultas_de_autor"
    )
    evaluacion = models.ForeignKey(
        "evaluaciones.Evaluacion", on_delete=models.PROTECT, related_name="consultas_de_autor"
    )
    motivo = models.TextField()
    fecha = models.DateTimeField(auto_now_add=True)

    objects = ConsultaAutorQuerySet.as_manager()

    class Meta:
        ordering = ["-fecha"]

    def save(self, *args, **kwargs):
        # Solo se crea: guardar un registro que ya existe sería editarlo
        if self.pk is not None:
            raise RegistroSoloLecturaError("El registro de auditoría es de solo lectura")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RegistroSoloLecturaError("El registro de auditoría es de solo lectura")

    def __str__(self):
        return f"Admin {self.admin_id} consultó el autor de la evaluación {self.evaluacion_id} ({self.fecha})"
