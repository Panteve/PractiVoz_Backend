from django.db.models import Avg, Count, Prefetch

from practicas.models import EstadoPractica

from ..models import EstadoComentario, EstadoEvaluacion, Evaluacion, PuntajeCriterio


class EvaluacionRepository:
    def _base(self):
        return Evaluacion.objects.select_related("practica__empresa").prefetch_related(
            Prefetch("puntajes", queryset=PuntajeCriterio.objects.select_related("criterio"))
        )

    def obtener_por_id(self, evaluacion_id):
        return self._base().filter(pk=evaluacion_id).first()

    def listar(self, estudiante_id=None, empresa_id=None, estado=None, estado_comentario=None):
        consulta = self._base()
        if estudiante_id is not None:
            consulta = consulta.filter(practica__estudiante_id=estudiante_id)
        if empresa_id is not None:
            consulta = consulta.filter(practica__empresa_id=empresa_id)
        if estado:
            consulta = consulta.filter(estado=estado)
        if estado_comentario:
            consulta = consulta.filter(estado_comentario=estado_comentario)
        return consulta

    # --- Lo público de una empresa (perfil) ---

    def _publicadas(self, empresa_id):
        # Mismo criterio que el puntaje general: evaluación activa de una práctica activa
        return Evaluacion.objects.filter(
            practica__empresa_id=empresa_id,
            practica__estado=EstadoPractica.ACTIVA,
            estado=EstadoEvaluacion.ACTIVA,
        )

    def promedios_por_criterio(self, empresa_id):
        """Promedio de cada criterio activo entre las evaluaciones publicadas de la empresa."""
        return (
            PuntajeCriterio.objects.filter(
                evaluacion__in=self._publicadas(empresa_id), criterio__activo=True
            )
            .values("criterio_id", "criterio__nombre")
            .annotate(promedio=Avg("puntaje"), total=Count("id"))
            .order_by("criterio_id")
        )

    def comentarios_aprobados(self, empresa_id):
        return (
            self._publicadas(empresa_id)
            .filter(estado_comentario=EstadoComentario.APROBADO)
            .order_by("-fecha_actualizacion")
            .values("id", "comentario", "puntaje_total", "fecha_creacion")
        )

    def crear(self, practica, puntaje_total, puntajes, comentario, estado_comentario):
        evaluacion = Evaluacion.objects.create(
            practica=practica,
            puntaje_total=puntaje_total,
            comentario=comentario,
            estado_comentario=estado_comentario,
        )
        self._crear_puntajes(evaluacion, puntajes)
        return self.obtener_por_id(evaluacion.pk)

    def reemplazar_puntajes(self, evaluacion, puntajes):
        evaluacion.puntajes.all().delete()
        self._crear_puntajes(evaluacion, puntajes)

    def _crear_puntajes(self, evaluacion, puntajes):
        # puntajes: lista de (criterio, puntaje); el peso se copia del criterio en este momento
        PuntajeCriterio.objects.bulk_create(
            PuntajeCriterio(evaluacion=evaluacion, criterio=criterio, puntaje=puntaje, peso=criterio.peso)
            for criterio, puntaje in puntajes
        )

    def guardar(self, evaluacion):
        evaluacion.save()
        return self.obtener_por_id(evaluacion.pk)
