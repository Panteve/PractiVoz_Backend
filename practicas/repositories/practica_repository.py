from django.contrib.auth import get_user_model

from ..models import EstadoPractica, Practica


class PracticaRepository:
    def obtener_por_id(self, practica_id):
        return Practica.objects.select_related("empresa", "estudiante").filter(pk=practica_id).first()

    def contar_activas(self, estudiante_id):
        return Practica.objects.filter(estudiante_id=estudiante_id, estado=EstadoPractica.ACTIVA).count()

    def existe_solapamiento(self, estudiante_id, inicio, fin, excluir_id=None):
        # Dos rangos [a, b] y [c, d] se cruzan si a <= d y c <= b
        consulta = Practica.objects.filter(
            estudiante_id=estudiante_id,
            estado=EstadoPractica.ACTIVA,
            fecha_inicio__lte=fin,
            fecha_fin__gte=inicio,
        )
        if excluir_id is not None:
            consulta = consulta.exclude(pk=excluir_id)
        return consulta.exists()

    def bloquear_estudiante(self, estudiante_id):
        # SELECT ... FOR UPDATE: si llegan dos declaraciones a la vez del mismo estudiante,
        # la segunda espera a que termine la primera. Así no se cuelan 4 prácticas activas.
        # Solo funciona dentro de una transacción (transaction.atomic en el service).
        get_user_model().objects.select_for_update().get(pk=estudiante_id)

    def tiene_evaluacion(self, practica):
        # Cuando exista la app de evaluaciones, la relación inversa "evaluacion" aparecerá sola
        return hasattr(practica, "evaluacion")

    def crear(self, **datos):
        return Practica.objects.create(**datos)

    def listar(self, estudiante_id=None, empresa_id=None, estado=None):
        consulta = Practica.objects.select_related("empresa", "estudiante")
        if estudiante_id is not None:
            consulta = consulta.filter(estudiante_id=estudiante_id)
        if empresa_id is not None:
            consulta = consulta.filter(empresa_id=empresa_id)
        if estado:
            consulta = consulta.filter(estado=estado)
        return consulta

    def mover_a_empresa(self, origen_id, destino_id):
        # Se usa al redirigir una empresa duplicada hacia la real
        return Practica.objects.filter(empresa_id=origen_id).update(empresa_id=destino_id)

    def guardar(self, practica):
        practica.save()
        return practica
