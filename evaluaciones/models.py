from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

PUNTAJE_MINIMO = 1
PUNTAJE_MAXIMO = 5


class Criterio(models.Model):
    nombre = models.CharField(max_length=60, unique=True)
    # Qué significa puntuar bajo o alto, para orientar al estudiante
    descripcion = models.TextField(blank=True)
    # Porcentaje: los pesos de los criterios activos deben sumar 100
    peso = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(100)])
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.nombre} ({self.peso}%)"


class EstadoEvaluacion(models.TextChoices):
    ACTIVA = "activa", "Activa"
    RETIRADA = "retirada", "Retirada"
    OCULTA = "oculta", "Oculta"


class EstadoComentario(models.TextChoices):
    PENDIENTE = "pendiente", "Pendiente"
    APROBADO = "aprobado", "Aprobado"
    RECHAZADO = "rechazado", "Rechazado"
    RETIRADO = "retirado", "Retirado"
    OCULTO = "oculto", "Oculto"


class Evaluacion(models.Model):
    # Una sola evaluación por práctica. La empresa y el autor salen de la práctica, así que
    # al redirigir una empresa duplicada la evaluación se mueve sola con su práctica.
    practica = models.OneToOneField("practicas.Practica", on_delete=models.PROTECT, related_name="evaluacion")
    # Promedio ponderado calculado por el servidor, de 1.00 a 5.00
    puntaje_total = models.DecimalField(max_digits=3, decimal_places=2)
    estado = models.CharField(max_length=20, choices=EstadoEvaluacion.choices, default=EstadoEvaluacion.ACTIVA)
    # El comentario es opcional y va dentro de la evaluación: estado_comentario vacío = sin comentario
    comentario = models.TextField(blank=True)
    estado_comentario = models.CharField(max_length=20, choices=EstadoComentario.choices, blank=True)
    motivo_rechazo = models.TextField(blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-fecha_creacion"]

    def __str__(self):
        return f"Evaluación de la práctica {self.practica_id} ({self.puntaje_total})"


class PuntajeCriterio(models.Model):
    evaluacion = models.ForeignKey(Evaluacion, on_delete=models.CASCADE, related_name="puntajes")
    # PROTECT: un criterio usado no se borra, se desactiva
    criterio = models.ForeignKey(Criterio, on_delete=models.PROTECT, related_name="puntajes")
    puntaje = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(PUNTAJE_MINIMO), MaxValueValidator(PUNTAJE_MAXIMO)]
    )
    # Copia del peso al evaluar: si el admin cambia el peso, las evaluaciones viejas no se recalculan
    peso = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["criterio_id"]
        constraints = [
            models.UniqueConstraint(fields=["evaluacion", "criterio"], name="un_puntaje_por_criterio"),
            models.CheckConstraint(
                condition=models.Q(puntaje__gte=PUNTAJE_MINIMO, puntaje__lte=PUNTAJE_MAXIMO),
                name="puntaje_entre_1_y_5",
            ),
        ]
