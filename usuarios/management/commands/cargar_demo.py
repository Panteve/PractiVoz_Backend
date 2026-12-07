"""Carga (o borra) datos de demostración para exponer el producto.

Uso:
    $env:DEMO_PASSWORD = "<contraseña para todas las cuentas demo>"
    python manage.py cargar_demo
    python manage.py cargar_demo --borrar

Todo lo que crea se reconoce para poder borrarlo:
- cuentas con correo demo.*@uniempresarial.edu.co
- empresas con los NIT de EMPRESAS (rango 901900xxx) o registradas por una cuenta demo

Las fechas se calculan desde el día en que se corre, así los escenarios
(práctica lista para evaluar, práctica esperando los 2 meses...) siempre cuadran.
"""

import os
from datetime import datetime, time, timedelta

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from auditoria.models import ConsultaAutor
from empresas.models import Empresa, EstadoEmpresa
from evaluaciones.models import Criterio, Evaluacion
from evaluaciones.services import EvaluacionService
from practicas.models import Practica
from practicas.services import PracticaService
from usuarios.models import Rol, Usuario
from usuarios.services import UsuarioService
from usuarios.validators import validar_password

DOMINIO = "@uniempresarial.edu.co"
PREFIJO = "demo."

# clave: (razón social, NIT, sector, ciudad, descripción, estado inicial)
EMPRESAS = {
    "nimbus": ("Nimbus Software S.A.S.", "901900101-3", "tecnologia", "Bogotá",
               "Desarrollo de software a la medida y aplicaciones móviles para el sector retail.", "visible"),
    "cordillera": ("Banco Cordillera", "901900102-1", "finanzas", "Bogotá",
                   "Entidad financiera con foco en crédito para pymes.", "visible"),
    "altamira": ("Clínica Altamira", "901900103-8", "salud", "Bogotá",
                 "Clínica de mediana complejidad en el norte de la ciudad.", "visible"),
    "andes": ("Logística Andes Express", "901900104-6", "logistica", "Funza",
              "Operador logístico: bodegaje, alistamiento y última milla.", "visible"),
    "ceiba": ("Consultores Ceiba", "901900105-4", "consultoria", "Bogotá",
              "Consultoría en procesos, calidad y transformación digital.", "visible"),
    "sabana": ("Grupo Retail Sabana", "901900106-2", "comercio", "Chía",
               "Cadena de almacenes de hogar y tecnología en la Sabana.", "visible"),
    "mirador": ("Hotel Mirador Andino", "901900107-0", "turismo", "Cartagena",
                "Hotel boutique con 60 habitaciones en el centro histórico.", "visible"),
    "telar": ("Textiles El Telar", "901900108-9", "manufactura", "Soacha",
              "Fábrica de textiles para uniformes corporativos.", "visible"),
    "fantasma": ("Inversiones Fantasma Ltda.", "901900109-7", "otro", "Bogotá",
                 "", "oculta"),
}
# Empresas que entran por revisión porque las declara un estudiante (escenarios de moderación)
EMPRESAS_DECLARADAS = {
    "colibri": ("Colibrí Labs", "901900110-5", "tecnologia", "Bogotá",
                "Startup de analítica de datos para comercios de barrio."),
    "nimbus_dup": ("Nimbus Sofware SAS", "901900111-3", "tecnologia", "Bogotá", ""),
    "asdf": ("asdf prueba", "901900112-1", "otro", "Bogotá", "aaaa"),
}
NITS_DEMO = {datos[1] for datos in EMPRESAS.values()} | {datos[1] for datos in EMPRESAS_DECLARADAS.values()}

# Puntajes en el orden de los criterios activos:
# Carga horaria, Aprendizaje, Acompañamiento del tutor, Trato, Condiciones del puesto
# Cada práctica: (empresa, inicio en días desde hoy, fin en días desde hoy, cargo, evaluación o None)
# Evaluación: dict(puntajes, comentario, comentario_estado, motivo, estado)
ESTUDIANTES = [
    ("valentina", "Mochila_Azul", [
        ("cordillera", -700, -520, "Auxiliar de operaciones", dict(
            puntajes=[4, 4, 3, 4, 4], estado_comentario="aprobado",
            comentario="Buen ambiente y horario respetado. El tutor estaba muy ocupado y a veces "
                       "tocaba resolver sola, pero aprendí mucho de procesos bancarios.")),
        ("nimbus", -480, -300, "Desarrolladora Jr. (Frontend)", dict(
            puntajes=[5, 5, 5, 4, 4], estado_comentario="aprobado",
            comentario="La mejor práctica que pude pedir: code reviews todas las semanas, me dejaron "
                       "subir cambios a producción y siempre había alguien para preguntar.")),
        # Escenario: práctica en curso que todavía no cumple los 2 meses para evaluar
        ("altamira", -30, 150, "Practicante de sistemas", None),
    ]),
    ("santiago", "Cafe_Tinto", [
        ("andes", -400, -220, "Auxiliar de bodega", dict(
            puntajes=[2, 3, 2, 3, 2], estado_comentario="aprobado",
            comentario="Turnos más largos de lo acordado y poco acompañamiento. Sirve para conocer "
                       "la operación, pero hay que pedir que se respete el horario de práctica.")),
        # Escenario: práctica terminada, lista para evaluar en vivo
        ("mirador", -150, -10, "Recepcionista", None),
        # Escenario: empresa basura que el admin debe rechazar
        ("asdf", -5, 170, "Practicante", None),
    ]),
    ("camila", "Lapiz_Rojo", [
        ("nimbus", -500, -320, "Analista QA", dict(
            puntajes=[5, 4, 5, 5, 4], estado_comentario="aprobado",
            comentario="Equipo muy humano. Me enseñaron pruebas automatizadas desde cero.")),
        ("altamira", -300, -120, "Auxiliar de facturación", dict(
            puntajes=[4, 4, 5, 4, 4], estado_comentario="aprobado",
            comentario="La coordinadora de facturación fue una gran tutora. El trabajo es repetitivo "
                       "al inicio, pero luego te rotan por varias áreas.")),
        # Escenario: empresa nueva que el admin debe aprobar
        ("colibri", -100, -5, "Analista de datos", None),
    ]),
    ("mateo", "Bus_Naranja", [
        ("cordillera", -700, -520, "Practicante de riesgos", dict(
            puntajes=[3, 4, 4, 3, 4], estado_comentario="rechazado",
            motivo="El comentario identifica a una persona con nombre y cargo. Edítalo sin datos personales.",
            comentario="El jefe del área, el señor Hernán Ruiz, nos gritaba en las reuniones.")),
        # Escenario: comentario bueno pendiente de aprobar
        ("nimbus", -260, -80, "Desarrollador Jr. (Backend)", dict(
            puntajes=[4, 5, 4, 5, 5], estado_comentario="pendiente",
            comentario="Muy buena experiencia. Trabajé con Django y Docker, y la empresa paga el "
                       "transporte. Lo único: el primer mes fue solo de inducción.")),
        # Escenario: empresa duplicada (mal escrita) que el admin debe redirigir a Nimbus
        ("nimbus_dup", -60, 120, "Desarrollador Jr. (Backend)", None),
    ]),
    ("daniela", "Nube_Gris", [
        ("cordillera", -500, -330, "Auxiliar contable", dict(puntajes=[4, 3, 4, 4, 3])),
        ("altamira", -300, -120, "Practicante administrativa", dict(
            puntajes=[4, 5, 4, 4, 4], estado_comentario="aprobado",
            comentario="Aprendí a manejar el sistema de citas y la atención a pacientes. Recomendada.")),
        # Escenario: comentario ofensivo pendiente que el admin debe rechazar
        ("ceiba", -100, -2, "Practicante de procesos", dict(
            puntajes=[3, 3, 4, 3, 3], estado_comentario="pendiente",
            comentario="Una empresa de payasos, no vayan, son unos ladrones.")),
    ]),
    ("andres", "Rio_Verde", [
        ("altamira", -600, -420, "Auxiliar de sistemas", dict(
            puntajes=[5, 4, 4, 4, 4], estado_comentario="aprobado",
            comentario="Soporte técnico en toda la clínica. Se aprende a trabajar bajo presión.")),
        ("andes", -380, -200, "Analista de inventarios", dict(
            puntajes=[3, 2, 3, 2, 3], estado_comentario="aprobado",
            comentario="Mucho trabajo operativo y poco aprendizaje. El trato con los compañeros, bien.")),
        # Escenario: comentario pendiente con datos personales (para rechazar con motivo)
        ("ceiba", -180, -20, "Consultor junior", dict(
            puntajes=[4, 3, 3, 4, 3], estado_comentario="pendiente",
            comentario="Buenos proyectos, pero mi tutora, la ingeniera Marcela Ortiz (cel. 300 123 4567), "
                       "casi nunca respondía.")),
    ]),
    ("sofia", "Gato_Lunar", [
        ("ceiba", -650, -470, "Practicante de calidad", dict(
            puntajes=[3, 4, 3, 4, 3], estado_comentario="aprobado",
            comentario="Conocí normas ISO y auditorías internas. El horario era flexible.")),
        ("sabana", -400, -230, "Auxiliar de mercadeo", dict(
            puntajes=[4, 4, 4, 5, 4], estado_comentario="aprobado",
            comentario="Muy buen trato y me dejaron proponer campañas para redes sociales.")),
        ("andes", -200, -40, "Auxiliar de despachos", dict(puntajes=[2, 2, 3, 2, 2])),
    ]),
    ("julian", "Faro_Norte", [
        ("mirador", -700, -560, "Auxiliar de reservas", dict(
            puntajes=[5, 4, 4, 5, 4], estado_comentario="aprobado",
            comentario="Practiqué inglés todos los días con huéspedes. Incluyen alimentación.")),
        # Escenario: evaluación que el estudiante retiró (no cuenta en el puntaje)
        ("nimbus", -540, -360, "Soporte de aplicaciones", dict(
            puntajes=[4, 4, 5, 4, 4], estado="retirada")),
        ("sabana", -300, -130, "Auxiliar de inventarios", dict(puntajes=[3, 3, 4, 4, 3])),
    ]),
    # Escenario: cuenta suspendida, con su evaluación ocultada por moderación
    ("laura", "Tren_Lento", [
        ("cordillera", -300, -150, "Cajera practicante", dict(
            puntajes=[1, 1, 1, 1, 1], estado_comentario="oculto", estado="oculta",
            comentario="PÉSIMO todo, todos son unos inútiles!!!")),
    ]),
]
SUSPENDIDOS = {"laura"}

ADMIN = ("moderacion", "Moderador_Demo")


def _correo(nombre):
    return f"{PREFIJO}{nombre}{DOMINIO}"


def _momento(fecha):
    return timezone.make_aware(datetime.combine(fecha, time(10, 0)))


class Command(BaseCommand):
    help = "Carga datos de demostración (o los borra con --borrar)."

    def add_arguments(self, parser):
        parser.add_argument("--borrar", action="store_true", help="Borra los datos de demostración")

    def handle(self, *args, **opciones):
        self.stdout.write(f"Base de datos: {self._host()}")
        if opciones["borrar"]:
            self._borrar()
        else:
            self._cargar()

    def _host(self):
        from django.db import connection
        return connection.settings_dict["HOST"]

    # --- Borrar ---

    def _borrar(self):
        usuarios = Usuario.objects.filter(email__startswith=PREFIJO, email__endswith=DOMINIO)
        empresas = Empresa.objects.filter(Q(nit__in=NITS_DEMO) | Q(creada_por__in=usuarios))
        practicas = Practica.objects.filter(Q(estudiante__in=usuarios) | Q(empresa__in=empresas))
        evaluaciones = Evaluacion.objects.filter(practica__in=practicas)

        consultas = ConsultaAutor.objects.filter(Q(evaluacion__in=evaluaciones) | Q(admin__in=usuarios))
        if consultas.exists():
            raise CommandError(
                f"Hay {consultas.count()} consulta(s) de autor sobre datos demo. El registro de "
                "auditoría no se puede borrar, así que esas evaluaciones y la cuenta del admin "
                "demo tienen que quedarse. No se borró nada."
            )

        with transaction.atomic():
            resumen = {
                "evaluaciones": evaluaciones.count(),
                "prácticas": practicas.count(),
                "empresas": empresas.count(),
                "cuentas": usuarios.count(),
            }
            evaluaciones.delete()
            practicas.delete()
            Empresa.objects.filter(redirigida_a__in=empresas).update(redirigida_a=None)
            empresas.delete()
            usuarios.delete()
        self.stdout.write(self.style.SUCCESS(
            "Borrado: " + ", ".join(f"{total} {nombre}" for nombre, total in resumen.items())
        ))

    # --- Cargar ---

    def _cargar(self):
        password = os.environ.get("DEMO_PASSWORD", "")
        try:
            validar_password(password)
        except ValidationError:
            raise CommandError(
                "Define DEMO_PASSWORD con una contraseña válida (8+ caracteres, mayúscula, "
                "minúscula, número y carácter especial)."
            )
        if Usuario.objects.filter(email__startswith=PREFIJO, email__endswith=DOMINIO).exists():
            raise CommandError("Los datos demo ya están cargados. Usa --borrar primero si quieres recargarlos.")
        if Empresa.objects.filter(nit__in=NITS_DEMO).exists():
            raise CommandError("Ya existen empresas con los NIT de la demo. Usa --borrar primero.")

        criterios = list(Criterio.objects.filter(activo=True).order_by("id"))
        if len(criterios) != 5 or sum(c.peso for c in criterios) != 100:
            raise CommandError("La demo espera 5 criterios activos que sumen 100.")

        hoy = timezone.localdate()
        with transaction.atomic():
            self._crear_todo(password, criterios, hoy)
        self.stdout.write(self.style.SUCCESS("Datos demo cargados."))

    def _crear_todo(self, password, criterios, hoy):
        practicas_svc = PracticaService()
        evaluaciones_svc = EvaluacionService(practica_service=practicas_svc)

        admin = Usuario.objects.create_user(
            email=_correo(ADMIN[0]), password=password, alias=ADMIN[1], rol=Rol.ADMIN
        )
        Usuario.objects.filter(pk=admin.pk).update(date_joined=_momento(hoy - timedelta(days=800)))

        estudiantes = {
            nombre: Usuario.objects.create_user(email=_correo(nombre), password=password, alias=alias)
            for nombre, alias, _ in ESTUDIANTES
        }

        empresas = {}
        for clave, (razon, nit, sector, ciudad, descripcion, estado) in EMPRESAS.items():
            empresa = Empresa.objects.create(
                razon_social=razon, nit=nit, sector=sector, ciudad=ciudad, descripcion=descripcion,
                estado=estado, creada_por=estudiantes["laura"] if estado == "oculta" else None,
                motivo_rechazo="No se encontró evidencia de que la empresa exista." if estado == "oculta" else "",
            )
            Empresa.objects.filter(pk=empresa.pk).update(fecha_creacion=_momento(hoy - timedelta(days=760)))
            empresas[clave] = empresa

        for nombre, _, practicas in ESTUDIANTES:
            estudiante = estudiantes[nombre]
            primera = min(hoy + timedelta(days=inicio) for _, inicio, _, _, _ in practicas)
            Usuario.objects.filter(pk=estudiante.pk).update(date_joined=_momento(primera - timedelta(days=15)))

            for clave, inicio, fin, cargo, evaluacion in practicas:
                fecha_inicio = hoy + timedelta(days=inicio)
                fecha_fin = hoy + timedelta(days=fin)
                datos = dict(fecha_inicio=fecha_inicio, fecha_fin=fecha_fin, cargo=cargo)
                if clave in EMPRESAS_DECLARADAS:
                    razon, nit, sector, ciudad, descripcion = EMPRESAS_DECLARADAS[clave]
                    datos["empresa_nueva"] = dict(
                        razon_social=razon, nit=nit, sector=sector, ciudad=ciudad, descripcion=descripcion
                    )
                else:
                    datos["empresa_id"] = empresas[clave].id
                practica = practicas_svc.declarar(estudiante, **datos)

                declarada = _momento(min(fecha_inicio + timedelta(days=7), hoy))
                Practica.objects.filter(pk=practica.pk).update(fecha_creacion=declarada)
                if clave in EMPRESAS_DECLARADAS:
                    Empresa.objects.filter(pk=practica.empresa_id).update(fecha_creacion=declarada)

                if evaluacion:
                    self._evaluar(evaluaciones_svc, estudiante, practica, criterios, evaluacion, hoy)

        for nombre in SUSPENDIDOS:
            UsuarioService().suspender(admin, estudiantes[nombre].id)

    def _evaluar(self, svc, estudiante, practica, criterios, datos, hoy):
        puntajes = {criterio.id: valor for criterio, valor in zip(criterios, datos["puntajes"])}
        comentario = datos.get("comentario", "")
        evaluacion = svc.crear(estudiante, practica.id, puntajes, comentario)

        estado_comentario = datos.get("estado_comentario", "")
        if estado_comentario in ("aprobado", "oculto"):
            svc.aprobar_comentario(evaluacion.id)
        if estado_comentario == "oculto":
            svc.ocultar_comentario(evaluacion.id)
        if estado_comentario == "rechazado":
            svc.rechazar_comentario(evaluacion.id, datos["motivo"])

        estado = datos.get("estado", "activa")
        if estado == "retirada":
            svc.retirar(estudiante, evaluacion.id)
        if estado == "oculta":
            svc.ocultar(evaluacion.id)

        # Fechas realistas: se evaluó unos días después de terminar
        fecha = _momento(min(practica.fecha_fin + timedelta(days=10), hoy))
        Evaluacion.objects.filter(pk=evaluacion.pk).update(fecha_creacion=fecha, fecha_actualizacion=fecha)
