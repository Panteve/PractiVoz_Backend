from django.db import migrations

# Criterios de ejemplo del contexto del proyecto, con el mismo peso. El admin puede ajustarlos.
CRITERIOS = [
    ("Carga horaria", "1: horario excedido sin acuerdo ni descansos. 5: horario pactado y descansos respetados."),
    ("Aprendizaje", "1: tareas que no aportan a tu formación. 5: tareas que suman a tu formación profesional."),
    ("Acompañamiento del tutor", "1: sin guía ni retroalimentación. 5: guía y retroalimentación constantes."),
    ("Trato", "1: falta de respeto o mal ambiente. 5: respeto y buen ambiente con el equipo."),
    ("Condiciones del puesto", "1: sin herramientas ni espacio para trabajar. 5: herramientas y espacio adecuados."),
]


def crear_criterios(apps, schema_editor):
    Criterio = apps.get_model("evaluaciones", "Criterio")
    for nombre, descripcion in CRITERIOS:
        Criterio.objects.get_or_create(nombre=nombre, defaults={"descripcion": descripcion, "peso": 20})


def borrar_criterios(apps, schema_editor):
    Criterio = apps.get_model("evaluaciones", "Criterio")
    Criterio.objects.filter(nombre__in=[nombre for nombre, _ in CRITERIOS], puntajes__isnull=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("evaluaciones", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(crear_criterios, borrar_criterios),
    ]
