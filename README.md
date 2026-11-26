# Practivoz

Plataforma web, independiente de la administración de la universidad, donde los estudiantes de Uniempresarial califican las empresas en las que hicieron sus prácticas. Los próximos estudiantes saben qué esperar, y se hace visible qué empresas ofrecen buenas o malas condiciones.

> **Aviso:** Practivoz es un proyecto académico (Proyecto Final de Pruebas de Software, Uniempresarial). **No es una plataforma oficial de la universidad.** Todos los datos de demostración (empresas, evaluaciones, usuarios) son ficticios.

> **Repositorio del backend.** Este repositorio contiene **solo el backend** (Django REST). El frontend (Angular) vive en su propio repositorio: `https://github.com/Panteve/PractiVoz_Frontend`. Practivoz **no es un monorepo**.

---

## Contenido

1. [Qué es Practivoz](#1-qué-es-practivoz)
2. [Tecnologías](#2-tecnologías)
3. [Arquitectura del backend](#3-arquitectura-del-backend)
4. [Estructura del repositorio](#4-estructura-del-repositorio)
5. [Instalación paso a paso](#5-instalación-paso-a-paso)
6. [Probar la API](#6-probar-la-api)
7. [Endpoints disponibles](#7-endpoints-disponibles)
8. [Pruebas](#8-pruebas)
9. [Flujo de trabajo del equipo](#9-flujo-de-trabajo-del-equipo)
10. [Problemas comunes](#10-problemas-comunes)
11. [Estado del proyecto](#11-estado-del-proyecto)

---

## 1. Qué es Practivoz

**Eje de impacto social:** bienestar laboral (condiciones de los practicantes).

### Roles del MVP

| Rol | Qué hace |
|---|---|
| **Estudiante** | Se registra con correo institucional, declara su práctica (y crea la empresa si no existe), evalúa la empresa y comenta |
| **Admin** | Revisa las empresas creadas por estudiantes, gestiona criterios, modera comentarios y decide qué se publica |

No hay rol ni usuarios de empresa en el MVP. Las empresas son registros creados por estudiantes y revisados por el admin.

### Los 6 CRUD (todos con borrado lógico)

1. Usuarios (con roles y login)
2. Empresas
3. Prácticas declaradas
4. Evaluaciones
5. Criterios de evaluación
6. Comentarios (con moderación)

### Reglas de negocio principales

- Máximo de **3 prácticas declaradas activas** por estudiante.
- Mínimo de **2 meses** de práctica cumplidos para poder evaluar.
- **Una evaluación por práctica** declarada.
- Puntaje ponderado por criterios (carga horaria, aprendizaje, acompañamiento, trato, condiciones), con pesos configurables por el admin que deben sumar 100 %.
- El puntaje de una empresa solo se publica con un mínimo de evaluaciones (provisional: 3).
- Estados de la empresa: **por revisión**, **visible** y **oculta**.
- Los comentarios pasan por moderación del admin antes de verse.

### Anonimato

La plataforma es anónima **hacia afuera**: el público y los demás usuarios nunca ven quién escribió una evaluación o comentario. Internamente el sistema guarda el autor y solo el admin puede consultarlo, con registro de auditoría de cada consulta.

El registro exige un correo `@uniempresarial.edu.co`, pero **solo se valida el formato**: no se comprueba que la persona sea la dueña del correo.

### Alcance de la primera versión

Aplicación web responsive (computador y celular). No incluye app móvil independiente ni integración con los sistemas de la universidad.

---

## 2. Tecnologías

| Parte | Tecnología |
|---|---|
| Backend | Python, Django, Django REST Framework |
| Autenticación | JWT (`djangorestframework-simplejwt`) |
| Base de datos | PostgreSQL |
| Frontend | Angular con un framework de CSS (en un repositorio aparte) |
| Pruebas | Pruebas unitarias y de API (Django), Selenium (funcionales), pruebas de desempeño |
| Control de versiones | Git y GitHub |

---

## 3. Arquitectura del backend

El backend se organiza **en capas**. Cada capa tiene una única responsabilidad y solo habla con la siguiente:

```
Petición HTTP
   │
   ▼
 urls.py        → ¿qué vista atiende esta ruta?
   │
   ▼
 views.py       → APIView: recibe la petición, delega y responde (sin reglas de negocio)
   │
   ▼
 serializers.py → valida el formato de los datos (regex, tipos, campos)
   │
   ▼
 services.py    → reglas de negocio (máximos, estados, cálculos)
   │
   ▼
 repositories.py→ único lugar que toca la base de datos (ORM) y aplica el borrado lógico
   │
   ▼
 models.py      → tablas en PostgreSQL
```

Reglas del equipo:

- Las vistas **no** contienen reglas de negocio ni consultas al ORM.
- Solo los **repositories** usan `Modelo.objects...`.
- Los **services** reciben el repository por constructor (`repo=None`) para poder probarlos con un repositorio falso, sin base de datos.
- Una app que necesita datos de otra usa el **service** de esa app, nunca su repository ni su modelo directamente.
- Los services lanzan errores de negocio (`ReglaNegocioError`, `NoAutorizadoError`, `NoEncontradoError`) y `common/handlers.py` los traduce a respuestas HTTP (400, 403, 404).
- **La identidad sale siempre de `request.user`** (del token). Nunca se confía en un id de usuario que llegue en el cuerpo, la URL o los parámetros.
- Los datos con dueño se consultan siempre por id **y** por dueño a la vez. Si el recurso es de otra persona, se responde 404, no 403.

---

## 4. Estructura del repositorio

Este repositorio es el **backend**. La raíz del repositorio es la raíz del proyecto Django (ahí está `manage.py`):

```
PractiVoz_Backend/
├── README.md
├── .gitignore
├── manage.py
├── requirements.txt
├── .env.example
├── config/               # configuración global del proyecto Django
│   ├── settings.py
│   └── urls.py
├── common/               # código compartido por todas las apps (no es una app)
│   ├── exceptions.py
│   └── handlers.py
└── usuarios/             # app de cuentas, login y roles
    ├── models.py
    ├── validators.py
    ├── serializers.py
    ├── repositories.py
    ├── services.py
    ├── permissions.py
    ├── views.py
    ├── urls.py
    ├── migrations/
    └── tests/
```

El frontend (Angular) está en un repositorio separado y consume esta API por HTTP.

---

## 5. Instalación paso a paso

### 5.1 Requisitos previos

Instala esto antes de empezar:

- **Git**
- **Python 3.10 o superior** (verifica con `python --version`; en Linux y Mac puede ser `python3`)
- **PostgreSQL** (con `psql` disponible en la terminal)

### 5.2 Clonar el repositorio

```bash
git clone <URL-DEL-REPOSITORIO-BACKEND>
cd <NOMBRE-DEL-REPOSITORIO>
```

Quedas en la raíz del proyecto, la carpeta donde está `manage.py`. Todos los comandos de esta guía se ejecutan desde ahí.

### 5.3 Crear el entorno virtual

El entorno virtual es una carpeta (`.venv`) con una copia aislada de Python y de las librerías del proyecto, para no mezclarlas con las de otros proyectos. Se crea una sola vez:

```bash
python -m venv .venv
```

### 5.4 Activar el entorno virtual

Hay que activarlo **cada vez que abras una terminal nueva** para trabajar en el proyecto.

**Windows (PowerShell):**
```powershell
.venv\Scripts\Activate.ps1
```
Si PowerShell bloquea el script, ejecuta una vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` y vuelve a intentarlo.

**Windows (CMD):**
```cmd
.venv\Scripts\activate.bat
```

**Linux / Mac:**
```bash
source .venv/bin/activate
```

Sabrás que quedó activo porque la terminal muestra `(.venv)` al inicio de la línea. Para salir del entorno: `deactivate`.

### 5.5 Instalar las dependencias

Con el entorno activo:

```bash
pip install -r requirements.txt
```

Si falta `requirements.txt` o está desactualizado, las librerías del proyecto son:

```bash
pip install django djangorestframework djangorestframework-simplejwt django-cors-headers "psycopg[binary]" django-environ
pip freeze > requirements.txt
```

### 5.6 Crear la base de datos en PostgreSQL

Solo hay que crear una base **vacía** llamada `practivoz`. Las tablas las crea Django después con `migrate`.

**Con pgAdmin 4:**

1. En el panel izquierdo, conéctate a tu servidor (`Servers` → tu servidor). Te pedirá la contraseña que definiste al instalar PostgreSQL.
2. Clic derecho sobre `Databases` → `Create` → `Database...`.
3. En **Database** escribe `practivoz`. En **Owner** deja el usuario con el que te conectaste (normalmente `postgres`).
4. Clic en `Save`.

**Con la terminal (alternativa):**

```sql
-- psql -U postgres
CREATE DATABASE practivoz;
```

Notas:

- El usuario y la contraseña con los que creaste la base son los que van en el `.env` (`DB_USER` y `DB_PASSWORD`).
- **No borres el esquema `public`** de la base: Django lo necesita para crear la tabla `django_migrations`.
- Cada integrante usa su **propia base de datos local**. Los datos no viajan por GitHub, solo el código.

<details>
<summary>Opcional: usar un usuario propio en vez de <code>postgres</code></summary>

Si prefieres que el proyecto no use el superusuario, crea un usuario y hazlo dueño de la base (desde `psql` como `postgres`):

```sql
CREATE USER practivoz_user WITH PASSWORD 'una_clave_segura';
ALTER DATABASE practivoz OWNER TO practivoz_user;
ALTER USER practivoz_user CREATEDB;
```

Desde PostgreSQL 15 solo el dueño de la base puede crear tablas en el esquema `public`, y `CREATEDB` permite que las pruebas de la API creen su base temporal. Luego usa `practivoz_user` como `DB_USER` en el `.env`.

</details>

### 5.7 Configurar las variables de entorno

El archivo `.env` **no está en el repositorio**: el equipo se lo pasa internamente (por un canal privado del grupo, nunca por GitHub). Pídelo a un compañero y colócalo en la raíz del proyecto, junto a `manage.py`.

Si todavía no lo tienes, créalo a partir del ejemplo y edítalo:

```bash
# Linux / Mac
cp .env.example .env
# Windows (PowerShell)
copy .env.example .env
```

Contenido de `.env` (ajusta los valores):

```
SECRET_KEY=pon-aqui-una-clave-larga-y-aleatoria
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

DB_NAME=practivoz
DB_USER=postgres
DB_PASSWORD=la_clave_de_tu_usuario_de_postgresql
DB_HOST=localhost
DB_PORT=5432
```

Para generar una `SECRET_KEY`:

```bash
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

`DB_USER` y `DB_PASSWORD` son los del usuario con el que creaste la base en pgAdmin (normalmente `postgres` y la contraseña que definiste al instalar PostgreSQL). Si recibiste el `.env` de un compañero, cambia esos dos valores por los de tu PostgreSQL local, porque cada integrante tiene su propia base de datos.

> El archivo `.env` **nunca se sube a GitHub** (está en `.gitignore`) y solo se comparte de forma interna entre los integrantes del equipo. Quien tenga el `SECRET_KEY` puede fabricar tokens válidos, incluso de administrador.

### 5.8 Aplicar las migraciones

```bash
python manage.py migrate
```

Esto crea todas las tablas en PostgreSQL. No uses `makemigrations` aquí: las migraciones ya vienen en el repositorio.

### 5.9 Crear el usuario administrador

Los estudiantes se crean desde el registro, pero **el admin solo se crea por terminal**:

```bash
python manage.py createsuperuser
```

Te pedirá:

```
Email: admin@practivoz.co      (cualquier correo, no tiene que ser institucional)
Alias: admin_01
Password: ********
Password (again): ********
```

Queda guardado en la tabla `usuarios_usuario` con `rol = admin`. Como la base es local, **cada integrante debe crear su propio admin**.

### 5.10 Ejecutar el servidor

```bash
python manage.py runserver
```

La API queda en `http://127.0.0.1:8000/`.

### 5.11 Resumen rápido (después de la primera vez)

Cada vez que vuelvas a trabajar:

```bash
cd <NOMBRE-DEL-REPOSITORIO>
source .venv/bin/activate        # o .venv\Scripts\Activate.ps1 en Windows
git pull
pip install -r requirements.txt  # por si alguien agregó librerías
python manage.py migrate         # por si alguien agregó migraciones
python manage.py runserver
```

---

## 6. Probar la API

Con el servidor corriendo. Puedes usar `curl`, Postman o Thunder Client.

**Registrar un estudiante** (correo institucional, alias y contraseña con mayúscula, minúscula, número y carácter especial, mínimo 8):

```bash
curl -X POST http://127.0.0.1:8000/api/usuarios/registro/ \
  -H "Content-Type: application/json" \
  -d '{"email": "ana@uniempresarial.edu.co", "alias": "ana_01", "password": "Clave#1234"}'
```

**Iniciar sesión** (devuelve `access` y `refresh`):

```bash
curl -X POST http://127.0.0.1:8000/api/usuarios/login/ \
  -H "Content-Type: application/json" \
  -d '{"email": "ana@uniempresarial.edu.co", "password": "Clave#1234"}'
```

**Ver mi perfil** (reemplaza `<ACCESS>` por el token recibido):

```bash
curl http://127.0.0.1:8000/api/usuarios/yo/ \
  -H "Authorization: Bearer <ACCESS>"
```

Notas sobre los tokens:

- El `access` dura 30 minutos y el `refresh` 1 día.
- Se envía en cada petición protegida con el encabezado `Authorization: Bearer <token>`.
- Sin token válido la API responde **401**. Con un rol que no corresponde, **403**.
- Para renovar el `access`, usa `POST /api/usuarios/login/refresh/` con el `refresh`.

### Conexión con el frontend

El frontend (repositorio aparte) consume esta API por HTTP:

- **URL base en desarrollo:** `http://127.0.0.1:8000/api/`
- **CORS:** el backend solo acepta peticiones desde los orígenes listados en `CORS_ALLOWED_ORIGINS` de `config/settings.py` (por defecto `http://localhost:4200`, el puerto de Angular en desarrollo). Si el frontend corre en otro puerto o dominio, hay que agregarlo ahí.
- **Autenticación:** el frontend envía `Authorization: Bearer <access>` en cada petición protegida y renueva el token con `login/refresh/` cuando expira.
- **Cambios que afectan al otro repositorio:** rutas, nombres de campos y códigos de error son el contrato entre ambos. Si se modifican, avisen al equipo del frontend.

---

## 7. Endpoints disponibles

### Usuarios (`/api/usuarios/`)

| Método | Ruta | Descripción | Acceso |
|---|---|---|---|
| POST | `registro/` | Crea una cuenta de estudiante | Público |
| POST | `login/` | Devuelve `access` y `refresh` | Público |
| POST | `login/refresh/` | Renueva el `access` | Público (con `refresh`) |
| POST | `logout/` | Invalida el `refresh` | Autenticado |
| GET | `yo/` | Mi perfil | Autenticado |
| PATCH | `yo/` | Editar mi alias o contraseña (la nueva exige la actual) | Autenticado |
| GET | `` | Listar todos los usuarios | Admin |
| POST | `<id>/suspender/` | Suspender una cuenta (borrado lógico) | Admin |
| POST | `<id>/reactivar/` | Reactivar una cuenta | Admin |

Los demás módulos (empresas, prácticas, evaluaciones, criterios, comentarios, auditoría) se documentarán aquí a medida que se implementen.

---

## 8. Pruebas

Con el entorno virtual activo y desde la raíz del repositorio (donde está `manage.py`):

```bash
python manage.py test                 # todas las pruebas
python manage.py test usuarios        # solo una app
python manage.py test usuarios.tests.test_unitarias   # solo las unitarias
```

| Tipo | Dónde | Qué cubre |
|---|---|---|
| **Unitarias** | `<app>/tests/test_unitarias.py` | Regex y reglas de los services, con repositorio falso y sin base de datos |
| **API / contrato** | `<app>/tests/test_api.py` | Endpoints reales: login con JWT, 401, 403, rutas de admin, acceso a recursos ajenos |
| **Funcionales** | Selenium (por definir) | Flujos completos de estudiante y admin |
| **Desempeño** | Por definir | Listado y ranking con muchas evaluaciones, envíos simultáneos sobre la misma práctica |

Las pruebas de API crean una base temporal `test_practivoz`; por eso el usuario de PostgreSQL necesita el permiso `CREATEDB` (`postgres` ya lo tiene; si usas otro usuario, ver la sección 10).

---

## 9. Flujo de trabajo del equipo

### Ramas

- `main`: versión estable. No se trabaja directamente sobre ella.
- `develop`: integración del trabajo del equipo.
- `feature/<nombre>`: una rama por funcionalidad (por ejemplo `feature/empresas`).

```bash
git checkout develop
git pull
git checkout -b feature/empresas
# ... trabajar, hacer commits ...
git push -u origin feature/empresas
# abrir un Pull Request hacia develop
```

### Mensajes de commit

Formato sugerido: `tipo: descripción corta`, con tipos como `feat`, `fix`, `test`, `docs`, `chore`.

```
feat: registro de estudiantes con validación de correo institucional
test: pruebas unitarias del service de usuarios
```

### Reglas para las migraciones

Las migraciones son lo que más choca en un equipo:

1. **Nunca edites ni borres una migración que ya esté en GitHub.** Si necesitas cambiar el modelo, genera una migración nueva encima (`makemigrations`).
2. Sube siempre los archivos de migración junto con el cambio del modelo.
3. Después de cada `git pull`, corre `python manage.py migrate`.
4. Si dos personas generan migraciones sobre la misma app al mismo tiempo, avisen al grupo antes de unir las ramas.

### Qué no se sube a GitHub

`.venv/`, `.env`, `__pycache__/`, `db.sqlite3`.

---

## 10. Problemas comunes

**`MigrationSchemaMissing: Unable to create the django_migrations table`**
Se borró el esquema `public` o el usuario no tiene permisos sobre él. Conéctate a la base `practivoz` como `postgres` y ejecuta (cambia `<tu_usuario>` por el `DB_USER` de tu `.env`, normalmente `postgres`):
```sql
CREATE SCHEMA IF NOT EXISTS public AUTHORIZATION <tu_usuario>;
GRANT ALL ON SCHEMA public TO <tu_usuario>;
```
Si no hay datos importantes, también puedes recrear la base entera (`DROP DATABASE practivoz; CREATE DATABASE practivoz OWNER <tu_usuario>;`).

**`No changes detected` al correr `makemigrations`**
Django no ve cambios respecto a las migraciones existentes. Verifica que guardaste `models.py` y que el cambio está dentro de la clase correcta.

**`permission denied to create database` al correr las pruebas**
Pasa solo si no usas el usuario `postgres`: al usuario le falta el permiso `CREATEDB`. Ejecuta `ALTER USER <tu_usuario> CREATEDB;` como `postgres`.

**`database "practivoz" is being accessed by other users` al borrar la base**
Cierra el servidor de Django, pgAdmin y cualquier otra conexión abierta, y vuelve a intentarlo.

**`ModuleNotFoundError` o `No module named 'django'`**
El entorno virtual no está activo. Actívalo (paso 5.4) y vuelve a ejecutar el comando.

**Error 401 al llamar a un endpoint**
Falta el encabezado `Authorization: Bearer <token>`, el token expiró (30 minutos) o la cuenta fue suspendida.

---

## 11. Estado del proyecto

### Hecho

- Proyecto Django con DRF, JWT, CORS y PostgreSQL configurados.
- App `usuarios`: modelo de usuario personalizado (correo, alias, rol), registro con validación por regex, login y logout con JWT, perfil propio, suspensión y reactivación por el admin.
- Manejo centralizado de errores de negocio.
- Pruebas unitarias y de API de `usuarios`.

### Pendiente

- Apps: `empresas`, `practicas`, `evaluaciones` (con criterios), `comentarios` y `auditoria`.
- Frontend en Angular (en su repositorio aparte).
- Pruebas funcionales (Selenium) y de desempeño.

### Decisiones abiertas

- Mínimo de evaluaciones para publicar el puntaje (provisional: 3).
- Si el alias lo elige el estudiante o lo genera el sistema.
- Confirmación del correo por enlace al registrarse.
- Si las evaluaciones y comentarios de una cuenta suspendida siguen contando.
- Criterio de desempate del ranking y límite de caracteres del comentario.

---

## Equipo

Proyecto Final de Pruebas de Software, Uniempresarial.

| Integrante | Rol |
|---|---|
| Diego Rojas | _Por definir_ |
