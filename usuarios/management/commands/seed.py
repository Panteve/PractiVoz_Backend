"""Datos semilla para las pruebas de contrato (Postman)"""

import json
import uuid
from datetime import date
from decimal import Decimal

import environ
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.db.models import Q
from django.utils import timezone

from auditoria.models import ConsultaAutor
from empresas.models import Empresa, EstadoEmpresa
from evaluaciones.models import (
    Criterio,
    EstadoComentario,
    EstadoEvaluacion,
    Evaluacion,
    PuntajeCriterio,
)
from practicas.models import EstadoPractica, Practica
from usuarios.models import Rol, Usuario

PASSWORD = "Practica2026!"
DOMINIO = "@uniempresarial.edu.co"

# --- Cuentas: clave interna -> (correo, alias, rol, activa) ---
CUENTAS = {
    "admin": ("admin.pruebas", "Admin_Pruebas", Rol.ADMIN, True),
    "laura": ("laura.gomez", "Colibri_Azul", Rol.ESTUDIANTE, True),        # token_estudiante
    "sofia": ("sofia.martinez", "Ceiba_Alta", Rol.ESTUDIANTE, True),       # token_otro
    "carlos": ("carlos.ruiz", "Rio_Claro", Rol.ESTUDIANTE, True),          # se suspende en CP-009
    "pedro": ("pedro.suspendido", "Nube_oscura", Rol.ESTUDIANTE, False),     # cuenta suspendida
    # Estudiantes que solo aportan evaluaciones para los puntajes y el ranking
    "ana": ("ana.torres", "Guadua_Verde", Rol.ESTUDIANTE, True),
    "juan": ("juan.perez", "Condor_Andino", Rol.ESTUDIANTE, True),
    "maria": ("maria.lopez", "Frailejon_Sol", Rol.ESTUDIANTE, True),
    "david": ("david.castro", "Puma_Lento", Rol.ESTUDIANTE, True),
    "paula": ("paula.rios", "Orquidea_Luna", Rol.ESTUDIANTE, True),
    "sebastian": ("sebastian.vega", "Tucan_Rojo", Rol.ESTUDIANTE, True),
}

# --- Criterios: los 5 de la migración con los pesos del plan, y uno inactivo ---
CRITERIOS = [
    ("carga", "Carga horaria", 20),
    ("aprendizaje", "Aprendizaje", 30),
    ("tutor", "Acompañamiento del tutor", 25),
    ("trato", "Trato", 15),
    ("condiciones", "Condiciones del puesto", 10),
]
CRITERIO_INACTIVO = ("ubicacion", "Ubicación", "1: muy difícil llegar. 5: muy fácil llegar.", 10)
# Criterios que crean los casos de prueba (CP-036) y que se borran al recargar
CRITERIOS_DE_PRUEBA = ["Ambiente laboral"]

# Empresas: clave -> (razón social, NIT, sector, ciudad, estado) 
EMPRESAS = {
    "andinas": ("Soluciones Andinas S.A.S.", "900123456-7", "tecnologia", "Bogotá", EstadoEmpresa.VISIBLE),      # ranking A: 4,50
    "datos_norte": ("Datos del Norte S.A.S.", "900234567-1", "tecnologia", "Medellín", EstadoEmpresa.VISIBLE),  # ranking C: 4,10
    "andes": ("Grupo Financiero Andes S.A.", "900345678-2", "finanzas", "Bogotá", EstadoEmpresa.VISIBLE),       # ranking B: 3,80
    "mirador": ("Hotel Mirador Andino", "900456789-3", "turismo", "Cartagena", EstadoEmpresa.VISIBLE),          # D: 5,00 con 2 evaluaciones
    "sabana": ("Logística Sabana S.A.S.", "901234567-8", "logistica", "Bogotá", EstadoEmpresa.VISIBLE),         # 2 evaluaciones
    "cumbre": ("Constructora Cumbre S.A.S.", "900567890-4", "construccion", "Cali", EstadoEmpresa.VISIBLE),     # 4, 4, 4 y 1 (CP-056)
    "montana": ("Café Montaña Ltda.", "900678901-5", "comercio", "Manizales", EstadoEmpresa.POR_REVISION),
    "xyz": ("Empresa Prueba XYZ", "900789012-6", "otro", "Bogotá", EstadoEmpresa.OCULTA),
    "falsa": ("Empresa Falsa ABC", "900890123-7", "otro", "Bogotá", EstadoEmpresa.POR_REVISION),
    "duplicada": ("Soluciones Andinas SAS", "900123457-5", "tecnologia", "Bogotá", EstadoEmpresa.POR_REVISION),
}
# Quién registró las empresas por revisión
CREADORES = {"montana": "juan", "falsa": "david", "duplicada": "sofia"}
# NITs que los casos registran como empresas nuevas: se borran al recargar
NITS_DE_PRUEBA = ["903456789-1", "902345678-9"]

# Periodos de práctica (todos ya terminados)
P1 = (date(2025, 2, 1), date(2025, 6, 30))
P2 = (date(2025, 7, 15), date(2025, 12, 15))
P3 = (date(2026, 1, 15), date(2026, 6, 30))

# Prácticas: (clave, estudiante, empresa, periodo, cargo, evaluación) 
# Evaluación: (puntajes en el orden de CRITERIOS, estado, comentario, estado del comentario)
PRACTICAS = [
    # laura: 1 práctica activa, evaluada con 3,85 y comentario aprobado (HU-11, CP-040 a CP-043, CP-060)
    ("laura_andinas", "laura", "andinas", (date(2026, 2, 1), date(2026, 6, 30)), "Practicante de desarrollo",
     ([5, 4, 3, 4, 3], "activa", "El tutor siempre estuvo pendiente y aprendí mucho de bases de datos.", "aprobado")),

    # Soluciones Andinas (A): 3,85 + 4,70 + 4,70 + 4,75 = 4,50 con 4 evaluaciones y 2 comentarios aprobados
    ("ana_andinas", "ana", "andinas", P1, "Practicante de soporte",
     ([5, 4, 5, 5, 5], "activa", "Buen ambiente y horarios claros. Recomendada.", "aprobado")),
    ("juan_andinas", "juan", "andinas", P1, "Practicante de QA",
     ([5, 4, 5, 5, 5], "activa", "Mi compañero de práctica es un inútil y nadie lo soporta.", "pendiente")),
    ("maria_andinas", "maria", "andinas", P1, "Practicante de datos",
     ([5, 5, 4, 5, 5], "activa", "Buen acompañamiento del tutor, pero la carga horaria fue alta", "pendiente")),

    # Grupo Financiero Andes (B): 3,80 x 3
    ("ana_andes", "ana", "andes", P2, "Auxiliar contable",
     ([3, 4, 4, 4, 4], "activa", "Las tareas eran repetitivas, pero el equipo fue amable.", "pendiente")),
    ("juan_andes", "juan", "andes", P2, "Auxiliar de riesgos",
     ([3, 4, 4, 4, 4], "activa", "El jefe inmediato nunca daba retroalimentación.", "pendiente")),
    ("maria_andes", "maria", "andes", P2, "Auxiliar de tesorería",
     ([3, 4, 4, 4, 4], "activa", "", "")),

    # Datos del Norte (C): 4,10 x 3
    ("ana_datos_norte", "ana", "datos_norte", P3, "Analista junior",
     ([4, 4, 4, 4, 5], "activa", "Me pagaban el auxilio a tiempo y aprendí Power BI.", "pendiente")),
    ("juan_datos_norte", "juan", "datos_norte", P3, "Practicante de BI",
     ([4, 4, 4, 4, 5], "activa", "Proyectos reales desde la primera semana.", "aprobado")),
    ("maria_datos_norte", "maria", "datos_norte", P3, "Practicante de ETL",
     ([4, 4, 4, 4, 5], "activa", "", "")),

    # Hotel Mirador (D): 5,00 x 2, no llega al mínimo de 3
    ("david_mirador", "david", "mirador", P1, "Auxiliar de recepción", ([5, 5, 5, 5, 5], "activa", "", "")),
    ("paula_mirador", "paula", "mirador", P1, "Auxiliar de reservas", ([5, 5, 5, 5, 5], "activa", "", "")),

    # Logística Sabana: 3,75 x 2 (puntaje sin publicar) + una evaluación retirada de una práctica anulada
    ("david_sabana", "david", "sabana", P2, "Auxiliar de inventarios", ([4, 4, 3, 4, 4], "activa", "", "")),
    ("paula_sabana", "paula", "sabana", P2, "Auxiliar de despachos", ([4, 4, 3, 4, 4], "activa", "", "")),
    ("sebastian_sabana", "sebastian", "sabana", P2, "Auxiliar de bodega", ([4, 4, 4, 4, 4], "retirada", "", "")),

    # Constructora Cumbre: 4,00 + 4,00 + 4,00 + 1,00 = 3,25 (la de 1,00 es la sospechosa de CP-056)
    ("david_cumbre", "david", "cumbre", P3, "Auxiliar de obra", ([4, 4, 4, 4, 4], "activa", "", "")),
    ("paula_cumbre", "paula", "cumbre", P3, "Auxiliar de presupuestos", ([4, 4, 4, 4, 4], "activa", "", "")),
    ("sebastian_cumbre", "sebastian", "cumbre", P3, "Auxiliar de compras", ([4, 4, 4, 4, 4], "activa", "", "")),
    ("sofia_cumbre", "sofia", "cumbre", P1, "Auxiliar SST", ([1, 1, 1, 1, 1], "activa", "", "")),

    # La empresa duplicada tiene una práctica sin evaluación (se mueve a Andinas en CP-019)
    ("sofia_duplicada", "sofia", "duplicada", (date(2026, 2, 1), date(2026, 7, 31)), "Practicante de redes", None),
]
# Prácticas que quedan anuladas
ANULADAS = {"sebastian_sabana"}


class Command(BaseCommand):
    help = "Crea los datos semilla de la base de pruebas (borra antes los anteriores)."

    def add_arguments(self, parser):
        parser.add_argument("--borrar", action="store_true", help="Solo borra los datos semilla")
        parser.add_argument("--postman-env", metavar="RUTA", help="Escribe el environment de Postman con los ids")
        parser.add_argument("--base-url", default="http://127.0.0.1:8000", help="base_url del environment")

    def handle(self, *args, **opciones):
        if not environ.Env().bool("TEST", default=False):
            raise CommandError("Este comando solo corre con TEST=true: nunca contra la base de producción.")
        self.stdout.write(f"Base de datos: {connection.settings_dict['HOST']}")

        with transaction.atomic():
            self._borrar()
            if opciones["borrar"]:
                return
            ids = self._cargar()

        self._imprimir(ids)
        if opciones["postman_env"]:
            self._escribir_env(opciones["postman_env"], opciones["base_url"], ids)

    # --- Borrar ---

    def _borrar(self):
        correos = [_correo(c[0]) for c in CUENTAS.values()]
        usuarios = Usuario.objects.filter(email__in=correos)
        nits = [e[1] for e in EMPRESAS.values()] + NITS_DE_PRUEBA
        empresas = Empresa.objects.filter(Q(nit__in=nits) | Q(creada_por__in=usuarios))
        practicas = Practica.objects.filter(Q(estudiante__in=usuarios) | Q(empresa__in=empresas))
        evaluaciones = Evaluacion.objects.filter(practica__in=practicas)

        # El registro de auditoría es de solo lectura por diseño. En la base de PRUEBAS las consultas
        # de autor que crean los casos (CP-058, CP-061) tienen que poder limpiarse para recargar la
        # semilla, así que aquí se borran con SQL directo. Nunca se hace en producción (ver handle).
        consultas = ConsultaAutor.objects.filter(Q(evaluacion__in=evaluaciones) | Q(admin__in=usuarios))
        consultas._raw_delete(consultas.db)

        evaluaciones.delete()  # los puntajes por criterio se borran en cascada
        practicas.delete()
        Empresa.objects.filter(redirigida_a__in=empresas).update(redirigida_a=None)
        empresas.delete()
        usuarios.delete()
        Criterio.objects.filter(nombre__in=CRITERIOS_DE_PRUEBA, puntajes__isnull=True).delete()

    # --- Cargar ---

    def _cargar(self):
        ids = {}

        # Criterios: los 5 activos con sus pesos (suman 100) y los demás inactivos
        criterios = []
        for clave, nombre, peso in CRITERIOS:
            criterio, _ = Criterio.objects.get_or_create(nombre=nombre, defaults={"peso": peso})
            criterio.peso, criterio.activo = peso, True
            criterio.save()
            criterios.append(criterio)
            ids[f"id_{clave}"] = criterio.id
        clave, nombre, descripcion, peso = CRITERIO_INACTIVO
        inactivo, _ = Criterio.objects.update_or_create(
            nombre=nombre, defaults={"descripcion": descripcion, "peso": peso, "activo": False}
        )
        ids[f"id_{clave}"] = inactivo.id
        Criterio.objects.exclude(id__in=[c.id for c in criterios]).update(activo=False)

        # Cuentas
        usuarios = {}
        for clave, (nombre, alias, rol, activa) in CUENTAS.items():
            extra = {"alias": alias, "rol": rol, "is_active": activa}
            if rol == Rol.ADMIN:
                usuario = Usuario.objects.create_superuser(_correo(nombre), PASSWORD, **extra)
            else:
                usuario = Usuario.objects.create_user(_correo(nombre), PASSWORD, **extra)
            usuarios[clave] = usuario
        ids["id_carlos"] = usuarios["carlos"].id
        ids["id_pedro"] = usuarios["pedro"].id
        ids["id_laura"] = usuarios["laura"].id

        # Empresas
        empresas = {}
        for clave, (razon_social, nit, sector, ciudad, estado) in EMPRESAS.items():
            creador = usuarios.get(CREADORES.get(clave))
            empresas[clave] = Empresa.objects.create(
                razon_social=razon_social, nit=nit, sector=sector, ciudad=ciudad,
                estado=estado, creada_por=creador,
            )
            ids[f"id_{clave}"] = empresas[clave].id

        # Prácticas y evaluaciones (en orden: los comentarios pendientes quedan con horas distintas)
        practicas = {}
        evaluaciones = {}
        for clave, estudiante, empresa, (inicio, fin), cargo, evaluacion in PRACTICAS:
            practica = Practica.objects.create(
                estudiante=usuarios[estudiante], empresa=empresas[empresa],
                fecha_inicio=inicio, fecha_fin=fin, cargo=cargo,
            )
            practicas[clave] = practica
            if evaluacion is not None:
                evaluaciones[clave] = _evaluar(practica, criterios, *evaluacion)
        for clave in ANULADAS:
            Practica.objects.filter(pk=practicas[clave].pk).update(
                estado=EstadoPractica.ANULADA, fecha_anulacion=timezone.now()
            )

        ids["id_practica_evaluada"] = practicas["laura_andinas"].id
        ids["id_practica_duplicada"] = practicas["sofia_duplicada"].id
        ids["id_evaluacion"] = evaluaciones["laura_andinas"].id
        ids["id_eval_ofensiva"] = evaluaciones["juan_andinas"].id
        ids["id_eval_pendiente_andinas"] = evaluaciones["maria_andinas"].id
        ids["id_eval_pendiente"] = evaluaciones["ana_andes"].id
        ids["id_eval_pendiente2"] = evaluaciones["juan_andes"].id
        ids["id_eval_pendiente3"] = evaluaciones["ana_datos_norte"].id
        ids["id_eval_aprobado"] = evaluaciones["juan_datos_norte"].id
        ids["id_eval_sospechosa"] = evaluaciones["sofia_cumbre"].id
        ids["id_evaluacion_anulada"] = evaluaciones["sebastian_sabana"].id
        return ids

    # --- Salida ---

    def _imprimir(self, ids):
        self.stdout.write(self.style.SUCCESS(
            f"Semilla cargada: {len(CUENTAS)} cuentas, {len(EMPRESAS)} empresas, {len(PRACTICAS)} prácticas. "
            f"Contraseña de todas las cuentas: {PASSWORD}"
        ))
        for clave, valor in ids.items():
            self.stdout.write(f"  {clave:28} {valor}")

    def _escribir_env(self, ruta, base_url, ids):
        valores = {
            "base_url": base_url,
            "password": PASSWORD,
            "email_admin": _correo(CUENTAS["admin"][0]),
            "email_estudiante": _correo(CUENTAS["laura"][0]),
            "email_otro": _correo(CUENTAS["sofia"][0]),
            "email_carlos": _correo(CUENTAS["carlos"][0]),
            "email_suspendido": _correo(CUENTAS["pedro"][0]),
            # Los tokens los llenan las peticiones de login de la colección
            "token_admin": "",
            "token_estudiante": "",
            "token_otro": "",
            "refresh": "",
            **{clave: str(valor) for clave, valor in ids.items()},
        }
        entorno = {
            "id": str(uuid.uuid4()),
            "name": "Practivoz - pruebas",
            "values": [{"key": k, "value": v, "type": "default", "enabled": True} for k, v in valores.items()],
            "_postman_variable_scope": "environment",
        }
        with open(ruta, "w", encoding="utf-8") as archivo:
            json.dump(entorno, archivo, ensure_ascii=False, indent=2)
        self.stdout.write(self.style.SUCCESS(f"Environment de Postman escrito en {ruta}"))


def _correo(nombre):
    return f"{nombre}{DOMINIO}"


def _evaluar(practica, criterios, puntajes, estado, comentario, estado_comentario):
    total = sum(p * c.peso for p, c in zip(puntajes, criterios))
    evaluacion = Evaluacion.objects.create(
        practica=practica,
        puntaje_total=(Decimal(total) / 100).quantize(Decimal("0.01")),
        estado=EstadoEvaluacion(estado),
        comentario=comentario,
        estado_comentario=EstadoComentario(estado_comentario) if estado_comentario else "",
    )
    PuntajeCriterio.objects.bulk_create(
        PuntajeCriterio(evaluacion=evaluacion, criterio=c, puntaje=p, peso=c.peso)
        for p, c in zip(puntajes, criterios)
    )
    return evaluacion
