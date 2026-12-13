"""Datos de volumen para la prueba de desempeño D2 (CP-067, ranking bajo carga).

Crea 200 empresas visibles, cada una con 10 evaluaciones (2.000 en total), para que el
ranking se calcule sobre un volumen realista. Los datos se insertan en bloque, sin pasar
por los services, porque son solo para medir el desempeño de la consulta.

    python manage.py seed_volumen            # borra el volumen anterior y lo vuelve a crear
    python manage.py seed_volumen --borrar   # solo lo borra

Todo queda marcado para poder borrarlo sin tocar la demo ni la semilla:
- cuentas con correo vol.NNNN@uniempresarial.edu.co (sin contraseña utilizable: no inician sesión)
- empresas con NIT 950NNNNNN-D
"""
import random
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

import environ
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from empresas.models import Empresa, EstadoEmpresa, Sector
from evaluaciones.models import Criterio, EstadoEvaluacion, Evaluacion, PuntajeCriterio
from practicas.models import Practica
from usuarios.models import Rol, Usuario

EMPRESAS = 200
EVALUACIONES_POR_EMPRESA = 10  # 200 x 10 = 2.000 evaluaciones
PRACTICAS_POR_ESTUDIANTE = 3   # el máximo de prácticas activas por estudiante
PREFIJO_CORREO = "vol."
DOMINIO = "@uniempresarial.edu.co"
PREFIJO_NIT = "950"
CIUDADES = ["Bogotá", "Medellín", "Cali", "Barranquilla", "Bucaramanga"]
# Tres periodos ya terminados y sin cruzarse, uno por cada práctica del estudiante
PERIODOS = [
    (date(2025, 1, 15), date(2025, 5, 30)),
    (date(2025, 7, 1), date(2025, 11, 30)),
    (date(2026, 1, 15), date(2026, 5, 30)),
]
LOTE = 500


class Command(BaseCommand):
    help = "Crea (o borra con --borrar) los datos de volumen para la prueba de carga del ranking."

    def add_arguments(self, parser):
        parser.add_argument("--borrar", action="store_true", help="Solo borra los datos de volumen")

    def handle(self, *args, **opciones):
        if not environ.Env().bool("TEST", default=False):
            raise CommandError("Este comando solo corre con TEST=true: nunca contra la base de producción.")
        self.stdout.write(f"Base de datos: {connection.settings_dict['HOST']}")

        with transaction.atomic():
            borrados = self._borrar()
            self.stdout.write(f"Borrado el volumen anterior: {borrados}")
            if opciones["borrar"]:
                return
            self._crear()

    # --- Borrar ---

    def _borrar(self):
        usuarios = Usuario.objects.filter(email__startswith=PREFIJO_CORREO, email__endswith=DOMINIO)
        empresas = Empresa.objects.filter(nit__startswith=PREFIJO_NIT)
        practicas = Practica.objects.filter(estudiante__in=usuarios) | Practica.objects.filter(empresa__in=empresas)
        evaluaciones = Evaluacion.objects.filter(practica__in=practicas)
        resumen = {
            "evaluaciones": evaluaciones.count(),
            "prácticas": practicas.count(),
            "empresas": empresas.count(),
            "cuentas": usuarios.count(),
        }
        evaluaciones.delete()  # los puntajes por criterio se borran en cascada
        practicas.delete()
        empresas.delete()
        usuarios.delete()
        return ", ".join(f"{total} {nombre}" for nombre, total in resumen.items())

    # --- Crear ---

    def _crear(self):
        criterios = list(Criterio.objects.filter(activo=True).order_by("id"))
        if not criterios or sum(c.peso for c in criterios) != 100:
            raise CommandError("Se necesitan criterios activos que sumen 100 % (corre antes python manage.py seed).")

        azar = random.Random(2026)  # siempre los mismos datos
        total_practicas = EMPRESAS * EVALUACIONES_POR_EMPRESA
        total_estudiantes = -(-total_practicas // PRACTICAS_POR_ESTUDIANTE)  # redondeo hacia arriba

        # Cuentas: una sola contraseña no utilizable para todas (no hace falta calcular 667 hashes)
        sin_clave = make_password(None)
        estudiantes = Usuario.objects.bulk_create(
            [
                Usuario(
                    email=f"{PREFIJO_CORREO}{i:04d}{DOMINIO}",
                    alias=f"Vol_{i:04d}",
                    rol=Rol.ESTUDIANTE,
                    password=sin_clave,
                )
                for i in range(1, total_estudiantes + 1)
            ],
            batch_size=LOTE,
        )

        # Empresas visibles en varios sectores y ciudades
        sectores = [s for s in Sector.values if s != Sector.OTRO]
        empresas = Empresa.objects.bulk_create(
            [
                Empresa(
                    razon_social=f"Empresa Volumen {i:03d} S.A.S.",
                    nit=f"{PREFIJO_NIT}{i:06d}-{i % 10}",
                    sector=sectores[i % len(sectores)],
                    ciudad=CIUDADES[i % len(CIUDADES)],
                    estado=EstadoEmpresa.VISIBLE,
                )
                for i in range(1, EMPRESAS + 1)
            ],
            batch_size=LOTE,
        )

        # Prácticas: cada estudiante tiene hasta 3, una por periodo, en empresas distintas
        practicas = []
        for n in range(total_practicas):
            estudiante = estudiantes[n // PRACTICAS_POR_ESTUDIANTE]
            inicio, fin = PERIODOS[n % PRACTICAS_POR_ESTUDIANTE]
            empresa = empresas[n % EMPRESAS]
            practicas.append(
                Practica(estudiante=estudiante, empresa=empresa, fecha_inicio=inicio, fecha_fin=fin)
            )
        practicas = Practica.objects.bulk_create(practicas, batch_size=LOTE)

        # Evaluaciones con puntajes al azar, y el total ponderado igual que el service
        evaluaciones, puntajes_por_evaluacion = [], []
        for practica in practicas:
            puntajes = [azar.randint(1, 5) for _ in criterios]
            total = Decimal(sum(p * c.peso for p, c in zip(puntajes, criterios))) / 100
            evaluaciones.append(
                Evaluacion(
                    practica=practica,
                    puntaje_total=total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
                    estado=EstadoEvaluacion.ACTIVA,
                )
            )
            puntajes_por_evaluacion.append(puntajes)
        evaluaciones = Evaluacion.objects.bulk_create(evaluaciones, batch_size=LOTE)

        PuntajeCriterio.objects.bulk_create(
            [
                PuntajeCriterio(evaluacion=evaluacion, criterio=criterio, puntaje=puntaje, peso=criterio.peso)
                for evaluacion, puntajes in zip(evaluaciones, puntajes_por_evaluacion)
                for criterio, puntaje in zip(criterios, puntajes)
            ],
            batch_size=LOTE,
        )

        self.stdout.write(self.style.SUCCESS(
            f"Volumen creado: {len(empresas)} empresas, {len(estudiantes)} cuentas, "
            f"{len(practicas)} prácticas y {len(evaluaciones)} evaluaciones."
        ))
