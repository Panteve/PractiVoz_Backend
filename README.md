# Practivoz · Backend

Plataforma web, independiente de la administración de la universidad, donde los estudiantes de Uniempresarial califican las empresas en las que hicieron sus prácticas. Los próximos estudiantes saben qué esperar, y se hace visible qué empresas ofrecen buenas o malas condiciones.

> **Aviso:** Practivoz es un proyecto académico (Proyecto Final de Pruebas de Software, Uniempresarial). **No es una plataforma oficial de la universidad.** Los datos de demostración (empresas, evaluaciones, usuarios) son ficticios.

> **Repositorio del backend.** Este repositorio contiene **solo el backend** (Django REST). El frontend (Angular) vive en su propio repositorio: `https://github.com/Panteve/PractiVoz_Frontend`. Practivoz **no es un monorepo**.

| Entorno | URL |
|---|---|
| API en producción | https://practi-voz-backend.vercel.app/api/ |
| Frontend en producción | https://practi-voz-frontend.vercel.app |
| API local | http://127.0.0.1:8000/api/ |

---

## Contenido

1. [Qué es Practivoz](#1-qué-es-practivoz)
2. [Tecnologías](#2-tecnologías)
3. [Arquitectura del backend](#3-arquitectura-del-backend)
4. [Estructura del repositorio](#4-estructura-del-repositorio)
5. [Instalación paso a paso](#5-instalación-paso-a-paso)
6. [Probar la API](#6-probar-la-api)
7. [Endpoints](#7-endpoints)
8. [Datos de demostración](#8-datos-de-demostración)
9. [Pruebas](#9-pruebas)
10. [Despliegue](#10-despliegue)
11. [Flujo de trabajo del equipo](#11-flujo-de-trabajo-del-equipo)
12. [Problemas comunes](#12-problemas-comunes)
13. [Estado del proyecto](#13-estado-del-proyecto)

---

## 1. Qué es Practivoz

**Eje de impacto social:** bienestar laboral (condiciones de los practicantes).

### Roles

| Rol | Qué hace |
|---|---|
| **Estudiante** | Se registra con correo institucional, declara sus prácticas (y registra la empresa si no existe), evalúa la empresa y comenta |
| **Admin** | Revisa las empresas nuevas, gestiona criterios, modera comentarios, suspende cuentas y, con motivo, consulta el autor de una evaluación |

No hay rol ni usuarios de empresa. Las empresas son registros creados por estudiantes y revisados por el admin.

### Los 6 CRUD (con borrado lógico)

| CRUD | App | Borrado lógico |
|---|---|---|
| Usuarios (roles y login) | `usuarios` | Suspender cuenta |
| Empresas | `empresas` | Ocultar |
| Prácticas declaradas | `practicas` | Anular |
| Evaluaciones | `evaluaciones` | Retirar (estudiante) / ocultar (admin) |
| Criterios de evaluación | `evaluaciones` | Desactivar |
| Comentarios (con moderación) | `evaluaciones` | Retirar / rechazar / ocultar |

Además, `auditoria` guarda cada consulta de autor que hace el admin. Ese registro es de solo lectura: no se edita ni se borra.

### Reglas de negocio

**Prácticas**
- Máximo **3 prácticas activas** por estudiante, sin fechas que se crucen.
- La fecha de fin no puede ser anterior a la de inicio, y no se declara una práctica que no ha empezado.
- Si la empresa no existe, el estudiante la registra al declarar y queda **por revisión**.

**Evaluaciones**
- Se puede evaluar cuando la práctica **terminó o lleva al menos 2 meses**.
- Se puede declarar y evaluar en el mismo paso si ya cumple el tiempo (todo o nada).
- **Una evaluación por práctica.** Se puede editar, retirar y volver a publicar.
- Cada criterio se puntúa de 1 a 5. El total es el promedio ponderado por los pesos de los criterios activos, que deben sumar 100.
- El comentario es opcional (máximo 1000 caracteres) y queda **pendiente** hasta que el admin lo aprueba. Si se edita, vuelve a revisión.

**Empresas y ranking**
- Estados: **por revisión**, **visible** y **oculta**. Una duplicada se redirige a la real y sus prácticas pasan a esa empresa.
- El puntaje de una empresa solo se publica con **3 evaluaciones o más**. Solo cuentan las evaluaciones activas de prácticas activas.
- El ranking ordena por puntaje (redondeado a 1 decimal), luego por número de evaluaciones y luego por nombre.

### Anonimato

La plataforma es anónima **hacia afuera**: el público y los demás usuarios nunca ven quién escribió una evaluación o comentario. Cada cuenta tiene un **alias** que asigna el sistema. Internamente se guarda el autor y solo el admin puede consultarlo, dando un motivo; cada consulta queda en `auditoria`.

El registro exige un correo `@uniempresarial.edu.co`, pero **solo se valida el formato**: no se comprueba que la persona sea la dueña del correo.

---

## 2. Tecnologías

| Parte | Tecnología |
|---|---|
| Backend | Python, Django 6, Django REST Framework |
| Autenticación | JWT (`djangorestframework-simplejwt`) con lista negra para el logout |
| Base de datos | PostgreSQL en Neon (rama de producción y rama de pruebas) |
| Configuración | `django-environ` (variables en `.env`) |
| CORS | `django-cors-headers` |
| Despliegue | Vercel |
| Frontend | Angular 21 + Tailwind 4 (repositorio aparte) |

---

## 3. Arquitectura del backend

El backend se organiza **en capas**. Cada capa tiene una única responsabilidad y solo habla con la siguiente:

```
Petición HTTP
   │
   ▼
 urls.py         → ¿qué vista atiende esta ruta?
   │
   ▼
 views.py        → APIView: permisos, delega y responde (sin reglas de negocio)
   │
   ▼
 serializers/    → valida el formato de los datos (regex, tipos, campos)
   │
   ▼
 services/       → reglas de negocio (máximos, estados, cálculos)
   │
   ▼
 repositories/   → único lugar que toca la base de datos (ORM) y aplica el borrado lógico
   │
   ▼
 models.py       → tablas en PostgreSQL
```

Reglas del equipo:

- Las vistas **no** contienen reglas de negocio ni consultas al ORM.
- Solo los **repositories** usan `Modelo.objects...`.
- Los **services** reciben sus dependencias por constructor (`repo=None`) para poder probarlos con un repositorio falso, sin base de datos.
- Una app que necesita datos de otra usa el **service** de esa app, nunca su repository ni su modelo directamente.
- Los services lanzan errores de negocio (`ReglaNegocioError`, `NoAutorizadoError`, `NoEncontradoError`). `common/handlers.py` los traduce a respuestas HTTP (400, 403, 404) con el formato `{"detail": "mensaje"}`.
- **La identidad sale siempre de `request.user`** (del token). Nunca se confía en un id de usuario que llegue en el cuerpo, la URL o los parámetros.
- Los datos con dueño se consultan siempre por id **y** por dueño a la vez. Si el recurso es de otra persona, se responde 404, no 403.
- Las operaciones que tocan varias tablas van en `transaction.atomic()` (declarar y evaluar, redirigir una empresa, consultar autor y registrar la auditoría).
- Cada ruta tiene `name=` con el patrón `recurso-acción`, por ejemplo `practicas-getAll-create`.

---

## 4. Estructura del repositorio

La raíz del repositorio es la raíz del proyecto Django (ahí está `manage.py`). Todas las apps siguen la misma forma:

```
PractiVoz_Backend/
├── manage.py
├── requirements.txt
├── .env.example              # plantilla de variables de entorno
├── config/                   # configuración global
│   ├── settings.py           # apps, base de datos, JWT, CORS
│   └── urls.py               # /api/<app>/
├── common/                   # compartido por todas las apps (no es una app)
│   ├── exceptions.py         # ReglaNegocioError, NoAutorizadoError, NoEncontradoError
│   └── handlers.py           # convierte esos errores en respuestas HTTP
│
├── usuarios/                 # cuentas, login con JWT, roles y alias
│   ├── models.py
│   ├── permissions.py        # EsAdmin, EsEstudiante
│   ├── validators/           # correo institucional, alias, contraseña
│   ├── serializers/
│   ├── services/             # usuario_service.py, generador_alias.py
│   ├── repositories/
│   ├── management/commands/
│   │   └── cargar_demo.py    # datos de demostración
│   ├── views.py · urls.py
│   ├── migrations/ · tests/
│   └── README.md
├── empresas/                 # empresas, revisión, perfil con puntajes y ranking
├── practicas/                # prácticas declaradas y regla de tiempo para evaluar
├── evaluaciones/             # criterios, evaluaciones y moderación de comentarios
└── auditoria/                # registro de solo lectura de las consultas de autor
```

`empresas`, `practicas`, `evaluaciones` y `auditoria` tienen las mismas carpetas que `usuarios` (`validators/`, `serializers/`, `services/`, `repositories/`, `views.py`, `urls.py`, `migrations/`). Cada app tiene su propio `README.md` con el detalle de sus reglas.

---

## 5. Instalación paso a paso

### 5.1 Requisitos previos

- **Git**
- **Python 3.12 o superior** (Django 6 lo exige). Verifica con `python --version`; en Linux y Mac puede ser `python3`.
- Acceso a la base de datos del equipo (las URLs de Neon van en el `.env`).

No hace falta instalar PostgreSQL: la base está en la nube.

### 5.2 Clonar el repositorio

```bash
git clone https://github.com/Panteve/PractiVoz_Backend.git
cd PractiVoz_Backend
```

Todos los comandos de esta guía se ejecutan desde esta carpeta, donde está `manage.py`.

### 5.3 Crear y activar el entorno virtual

El entorno virtual (`.venv`) es una copia aislada de Python con las librerías del proyecto. Se crea una sola vez:

```bash
python -m venv .venv
```

Y se activa **cada vez que abras una terminal nueva**:

```powershell
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
```
```bash
# Linux / Mac
source .venv/bin/activate
```

Si PowerShell bloquea el script, ejecuta una vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. Sabrás que quedó activo porque la terminal muestra `(.venv)`.

### 5.4 Instalar las dependencias

```bash
pip install -r requirements.txt
```

### 5.5 Configurar las variables de entorno

El archivo `.env` **no está en el repositorio**: el equipo se lo pasa por un canal privado, nunca por GitHub. Pídelo a un compañero y ponlo junto a `manage.py`. Si no lo tienes, cópialo de la plantilla y llena los valores:

```powershell
copy .env.example .env      # Windows
```
```bash
cp .env.example .env        # Linux / Mac
```

| Variable | Para qué sirve |
|---|---|
| `SECRET_KEY` | Firma los tokens. Quien la tenga puede fabricar tokens de admin: no se comparte fuera del equipo |
| `DEBUG` | `True` en local, `False` en producción |
| `ALLOWED_HOSTS` | Dominios desde los que se sirve la API, separados por comas |
| `DATABASE_URL` | Base de **producción** |
| `DATABASE_URL_TEST` | Base de **pruebas** |
| `TEST` | `true` usa `DATABASE_URL_TEST`; `false` usa `DATABASE_URL` |
| `DB_POOLED` | `True` si la URL usa el pooler de Neon (host con `-pooler`) |
| `CORS_ALLOWED_ORIGINS` | Dominios del frontend que pueden llamar a la API, separados por comas y sin `/` al final |

> **Trabaja siempre con `TEST=true`.** Nunca corras pruebas (`manage.py test`, Postman, Selenium, pruebas de carga) contra la base de producción. Los comentarios de `.env.example` explican cómo cambiar de una base a otra.

Para generar una `SECRET_KEY`:

```bash
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

### 5.6 Aplicar las migraciones

```bash
python manage.py migrate
```

Crea las tablas y carga los 5 criterios iniciales (cada uno con peso 20). No uses `makemigrations` aquí: las migraciones ya vienen en el repositorio.

### 5.7 Crear el usuario administrador

Los estudiantes se crean desde el registro, pero **el admin solo se crea por terminal**:

```bash
python manage.py createsuperuser
```

Pide correo (no tiene que ser institucional), alias y contraseña. Queda con `rol = admin`.

### 5.8 Ejecutar el servidor

```bash
python manage.py runserver
```

La API queda en `http://127.0.0.1:8000/api/`.

### 5.9 Resumen rápido (después de la primera vez)

```bash
cd PractiVoz_Backend
.venv\Scripts\Activate.ps1       # o source .venv/bin/activate
git pull
pip install -r requirements.txt  # por si alguien agregó librerías
python manage.py migrate         # por si alguien agregó migraciones
python manage.py runserver
```

---

## 6. Probar la API

Con el servidor corriendo. Puedes usar `curl`, Postman o Thunder Client.

**Registrar un estudiante.** Solo se envían el correo institucional y la contraseña (mínimo 8 caracteres, con mayúscula, minúscula, número y carácter especial). El sistema asigna el alias:

```bash
curl -X POST http://127.0.0.1:8000/api/usuarios/registro/ \
  -H "Content-Type: application/json" \
  -d '{"email": "ana@uniempresarial.edu.co", "password": "<tu-contraseña>"}'
```

**Iniciar sesión** (devuelve `access` y `refresh`):

```bash
curl -X POST http://127.0.0.1:8000/api/usuarios/login/ \
  -H "Content-Type: application/json" \
  -d '{"email": "ana@uniempresarial.edu.co", "password": "<tu-contraseña>"}'
```

**Ver mi perfil** (reemplaza `<ACCESS>` por el token recibido):

```bash
curl http://127.0.0.1:8000/api/usuarios/yo/ \
  -H "Authorization: Bearer <ACCESS>"
```

Sobre los tokens:

- El `access` dura 30 minutos y el `refresh` 1 día.
- Se envía en cada petición protegida con `Authorization: Bearer <token>`.
- Sin token válido la API responde **401**. Con un rol que no corresponde, **403**.
- Para renovar el `access`: `POST /api/usuarios/login/refresh/` con el `refresh`.
- Los errores de negocio llegan como `{"detail": "mensaje"}`, pensado para mostrarse tal cual al usuario.

### Conexión con el frontend

- El frontend llama a `http://127.0.0.1:8000/api/` en desarrollo y a `https://practi-voz-backend.vercel.app/api/` en producción.
- El backend solo acepta peticiones de los orígenes de `CORS_ALLOWED_ORIGINS` (por defecto `http://localhost:4200`).
- Rutas, nombres de campos y códigos de error son el contrato entre los dos repositorios. Si cambian, avisen al equipo del frontend.

---

## 7. Endpoints

Todas las rutas empiezan por `/api/`. "Sesión" significa cualquier usuario autenticado.

### Usuarios (`/api/usuarios/`)

| Método | Ruta | Descripción | Acceso |
|---|---|---|---|
| POST | `registro/` | Crea una cuenta de estudiante | Público |
| POST | `login/` | Devuelve `access` y `refresh` | Público |
| POST | `login/refresh/` | Renueva el `access` | Público (con `refresh`) |
| POST | `logout/` | Invalida el `refresh` | Sesión |
| GET | `yo/` | Mi perfil | Sesión |
| PATCH | `yo/` | Cambiar mi contraseña (exige la actual) | Sesión |
| GET | `` | Listar usuarios | Admin |
| POST | `<id>/suspender/` | Suspender una cuenta | Admin |
| POST | `<id>/reactivar/` | Reactivar una cuenta | Admin |

### Empresas (`/api/empresas/`)

| Método | Ruta | Descripción | Acceso |
|---|---|---|---|
| GET | `` | Listar con búsqueda y filtros (`q`, `sector`, `ciudad`; el admin también `estado`). Incluye puntaje y total de evaluaciones | Sesión |
| GET | `ranking/` | Ranking de empresas con puntaje publicado (`sector`, `ciudad`, `limite`) | Sesión |
| GET | `<id>/` | Perfil: puntaje, puntaje por criterio y comentarios aprobados | Sesión |
| PATCH | `<id>/` | Editar datos | Admin |
| POST | `<id>/aprobar/` | Aprobar una empresa por revisión | Admin |
| POST | `<id>/rechazar/` | Rechazar con motivo | Admin |
| POST | `<id>/redirigir/` | Marcar como duplicada de otra empresa visible | Admin |
| POST | `<id>/ocultar/` · `<id>/mostrar/` | Ocultar o volver a mostrar | Admin |

Las empresas nuevas no se crean aquí: entran al declarar una práctica con `empresa_nueva`.

### Prácticas (`/api/practicas/`)

| Método | Ruta | Descripción | Acceso |
|---|---|---|---|
| GET | `` | Mis prácticas (el admin ve todas). Filtros: `empresa`, `estado` | Sesión |
| POST | `` | Declarar una práctica. Opcional: `empresa_nueva` y `evaluacion` para evaluar en el mismo paso | Estudiante |
| GET | `<id>/` | Ver una práctica | Dueño o admin |
| PATCH | `<id>/` | Editar fechas o cargo | Dueño |
| POST | `<id>/anular/` | Anular | Dueño o admin |

### Evaluaciones, comentarios y criterios (`/api/evaluaciones/`)

| Método | Ruta | Descripción | Acceso |
|---|---|---|---|
| GET | `` | Mis evaluaciones (el admin ve todas). Filtros: `empresa`, `estado` | Sesión |
| POST | `` | Evaluar una práctica | Estudiante |
| GET | `<id>/` | Ver una evaluación | Autor o admin |
| PATCH | `<id>/` | Editar puntajes o comentario | Autor |
| POST | `<id>/retirar/` · `<id>/publicar/` | Retirar o volver a publicar | Autor |
| POST | `<id>/ocultar/` | Ocultar por moderación | Admin |
| POST | `<id>/comentario/retirar/` | Retirar mi comentario | Autor |
| GET | `comentarios/` | Cola de moderación (`estado`, por defecto pendientes) | Admin |
| POST | `<id>/comentario/aprobar/` · `rechazar/` · `ocultar/` | Moderar un comentario (rechazar exige motivo) | Admin |
| GET | `criterios/` | Criterios (el estudiante ve solo los activos) | Sesión |
| POST | `criterios/` | Crear un criterio | Admin |
| PATCH | `criterios/<id>/` | Editar nombre, descripción, peso o estado | Admin |

### Auditoría (`/api/auditoria/`)

| Método | Ruta | Descripción | Acceso |
|---|---|---|---|
| POST | `consultas-autor/` | Consultar el autor de una evaluación con motivo; queda registrado antes de responder | Admin |
| GET | `consultas-autor/` | Historial de consultas. Filtros: `admin`, `evaluacion`, `desde`, `hasta` | Admin |
| GET | `consultas-autor/<id>/` | Ver una consulta | Admin |

---

## 8. Datos de demostración

Para exponer el producto hay un comando que crea cuentas, empresas, prácticas y evaluaciones ficticias con escenarios listos:
- Una estudiante con dos prácticas evaluadas y una que todavía no cumple los 2 meses.
- Una práctica lista para evaluar en vivo.
- Empresas por revisión para aprobar, redirigir y rechazar.
- Comentarios pendientes de moderar y una cuenta suspendida.

```powershell
$env:DEMO_PASSWORD = "<contraseña para todas las cuentas demo>"
python manage.py cargar_demo           # carga
python manage.py cargar_demo --borrar  # borra solo lo de la demo
```

- Las cuentas demo usan correos `demo.*@uniempresarial.edu.co` y comparten la contraseña de `DEMO_PASSWORD`. La contraseña no está en el repositorio: el equipo la guarda en un archivo `*.local.md`, ignorado por git.
- Las fechas se calculan desde el día en que se corre. Conviene recargar la demo cerca de una exposición.
- El comando crea los datos con los mismos services de la API, así que respeta todas las reglas de negocio.
- Si el admin consultó el autor de una evaluación demo, `--borrar` se detiene: el registro de auditoría no se puede borrar.

---

## 9. Pruebas

Con `TEST=true` en el `.env` y el entorno virtual activo:

```bash
python manage.py test                              # todas
python manage.py test usuarios                     # una app
python manage.py test practicas.tests.test_unitarias
python manage.py test --keepdb                     # reutiliza la base temporal
```

`manage.py test` crea una base temporal `test_practivoz` en la rama de pruebas y la borra al terminar. Para eso `DATABASE_URL_TEST` debe ir **sin** `-pooler` en el host.

| Tipo | Dónde | Qué cubre |
|---|---|---|
| **Unitarias** | `<app>/tests/test_unitarias.py` | Reglas de los services con repositorios falsos y validadores, sin base de datos. Hoy existen para `usuarios`, `empresas` y `practicas` |
| **API / contrato** | Por implementar | Endpoints reales: JWT, 401, 403, rutas de admin, acceso a recursos ajenos |
| **Funcionales** | Por implementar (Selenium) | Flujos completos de estudiante y admin |
| **Desempeño** | Por implementar | Listado y ranking con muchas evaluaciones, envíos simultáneos sobre la misma práctica |

---

## 10. Despliegue

La API está desplegada en Vercel: https://practi-voz-backend.vercel.app. En la configuración del proyecto en Vercel deben estar las variables de la sección 5.5, con estos valores:
- `TEST=false` y `DB_POOLED=True`, que apuntan a la rama de producción de Neon con el pooler.
- `DEBUG=False` y una `SECRET_KEY` propia de producción, distinta de la de desarrollo.
- `ALLOWED_HOSTS` con el dominio de Vercel.
- `CORS_ALLOWED_ORIGINS=https://practi-voz-frontend.vercel.app`.

Las migraciones nuevas se aplican a producción a mano, una vez revisadas, con `TEST=false python manage.py migrate`.

---

## 11. Flujo de trabajo del equipo

### Mensajes de commit

En español, atómicos y con el formato `tipo(alcance): descripción`:

```
feat(evaluaciones): permitir declarar y evaluar en el mismo paso
fix(empresas): exportar las constantes del servicio
test(practicas): pruebas unitarias de la regla de 2 meses
docs(readme): documentar los endpoints
```

Tipos: `feat`, `fix`, `test`, `docs`, `chore`, `refactor`.

### Reglas para las migraciones

1. **Nunca edites ni borres una migración que ya esté en GitHub.** Si cambia el modelo, genera una migración nueva (`makemigrations`).
2. Sube siempre los archivos de migración junto con el cambio del modelo.
3. Después de cada `git pull`, corre `python manage.py migrate`.
4. Si dos personas generan migraciones sobre la misma app al mismo tiempo, avisen antes de unir el trabajo.

### Qué no se sube a GitHub

`.venv/`, `.env`, `__pycache__/`, `*.local.md` (credenciales de la demo).

---

## 12. Problemas comunes

**`ModuleNotFoundError` o `No module named 'django'`**
El entorno virtual no está activo. Actívalo (paso 5.3) y vuelve a ejecutar el comando.

**`database "test_practivoz" is being accessed by other users` al correr las pruebas**
`DATABASE_URL_TEST` usa el pooler de Neon. Quita `-pooler` del host para que la conexión sea directa.

**Error 401 al llamar a un endpoint**
Falta el encabezado `Authorization: Bearer <token>`, el token expiró (30 minutos) o la cuenta fue suspendida.

**El frontend dice "CORS" o no recibe respuesta**
Su dominio no está en `CORS_ALLOWED_ORIGINS`. Agrégalo (sin `/` al final) y reinicia el servidor o vuelve a desplegar.

**`No changes detected` al correr `makemigrations`**
Django no ve cambios en los modelos. Verifica que guardaste `models.py` y que el cambio está dentro de la clase correcta.

**"Los criterios de evaluación se están ajustando" al evaluar**
Los pesos de los criterios activos no suman 100. El admin debe corregirlos.

---

## 13. Estado del proyecto

### Hecho

- Las 5 apps: `usuarios`, `empresas`, `practicas`, `evaluaciones` (con criterios y comentarios) y `auditoria`.
- Puntajes ponderados, perfil de empresa, ranking y mínimo de 3 evaluaciones para publicar.
- Moderación de empresas y comentarios, suspensión de cuentas y consulta de autor con auditoría.
- Despliegue en Vercel con Neon y CORS por variable de entorno.
- Frontend completo para estudiante y admin, en su repositorio.
- Comando de datos de demostración.
- Pruebas unitarias de `usuarios`, `empresas` y `practicas`.

### Pendiente

- Pruebas unitarias de `evaluaciones` y `auditoria`.
- Pruebas de API, funcionales (Selenium) y de desempeño.

### Decisiones abiertas

- Confirmación del correo por enlace al registrarse.
- Si las evaluaciones de una cuenta suspendida siguen contando en el puntaje.
- Si el estudiante puede cambiar su alias.

---

## Equipo

Proyecto Final de Pruebas de Software, Uniempresarial.

| Integrante | Rol |
|---|---|
| Diego Rojas | _Por definir_ |
