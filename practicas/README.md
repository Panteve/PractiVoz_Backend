# Módulo `practicas`

Gestiona las prácticas que declaran los estudiantes: en qué empresa la hicieron, en qué fechas y con qué cargo. Una práctica es lo que le da derecho al estudiante a evaluar esa empresa: se declara y se evalúa en el mismo momento.

Rutas base: **`/api/practicas/`**

---

## Qué hace el módulo

- **El estudiante declara sus prácticas.** Indica la empresa, la fecha de inicio, la fecha de fin y, si quiere, el cargo.
- **Declarar ahora, evaluar cuando cumpla el tiempo.** Se puede declarar una práctica en curso. La empresa se puede evaluar cuando la práctica **ya terminó** o el estudiante **lleva al menos 2 meses** en ella.
- **O declarar y evaluar de una vez.** Si la práctica ya cumple el tiempo, el estudiante puede enviar la evaluación en la misma petición en que la declara (campo opcional `evaluacion`).
- **Es la puerta de entrada de las empresas nuevas.** Si la empresa no existe en la plataforma, el estudiante la registra en la misma petición en que declara la práctica. La empresa queda `por_revision` (ver el módulo `empresas`). No hay otra forma de crear empresas por la API.
- **Todo o nada.** Si la práctica no se puede crear (por ejemplo, porque las fechas se cruzan), la empresa nueva tampoco se guarda.
- **Máximo 3 prácticas activas por estudiante.** Para declarar una cuarta, primero hay que anular otra.
- **Sin cruces de fechas.** Las prácticas activas de un mismo estudiante no pueden solaparse en el tiempo.
- **Anular en vez de borrar.** Las prácticas no se eliminan: se anulan. Una práctica anulada deja de contar para el límite y ya no se puede editar.
- **Privacidad.** Cada estudiante solo ve sus propias prácticas. Ni siquiera el admin ve el correo del estudiante: solo su alias.

### Modelo `Practica`

| Campo | Descripción |
|---|---|
| `estudiante` | Quien hizo la práctica. No se puede borrar un usuario que tenga prácticas |
| `empresa` | Dónde la hizo. No se puede borrar una empresa que tenga prácticas |
| `fecha_inicio` | Fecha en que empezó |
| `fecha_fin` | Fecha en que terminó (o terminará) |
| `cargo` | Cargo que tuvo, opcional |
| `estado` | `activa` (por defecto) o `anulada` |
| `fecha_anulacion` | Cuándo se anuló. Solo la ve el admin |
| `fecha_creacion` | Cuándo se declaró |

### Reglas de negocio

| Regla | Detalle |
|---|---|
| Fechas coherentes | La fecha de fin no puede ser anterior a la de inicio. La base de datos también lo impide |
| Práctica ya empezada | La fecha de inicio no puede ser futura. La de fin sí puede serlo (práctica en curso) |
| Lista para evaluar | La práctica ya terminó (`fecha_fin` hoy o antes) o lleva al menos 2 meses (`MESES_MINIMOS_PARA_EVALUAR`). No se exige al declarar, solo al evaluar |
| Límite de activas | Máximo 3 prácticas `activa` por estudiante |
| Sin solapamiento | Las fechas no pueden cruzarse con otra práctica `activa` del mismo estudiante. Compartir un día también cuenta como cruce |
| Empresa disponible | Se puede declarar en empresas `visible` o `por_revision`, pero no en empresas `oculta` |
| Empresa fija | La empresa de una práctica no se puede cambiar. Si se eligió mal, se anula y se declara otra |
| Evaluación | Si la práctica ya tiene una evaluación, solo se puede cambiar el cargo, no las fechas |

### Reglas de validación

| Dato | Regla |
|---|---|
| Fechas | Formato `AAAA-MM-DD` |
| Cargo | Opcional. Si se envía: entre 2 y 100 caracteres, empieza con letra o número, y solo admite letras (con tildes y ñ), números, espacios y `. , ( ) / & ' -` |
| Empresa nueva | Las mismas reglas que en el módulo `empresas` (NIT, ciudad, sector, razón social) |

---

## Quién ve qué

| Situación | Estudiante | Admin |
|---|---|---|
| Listado | Solo sus prácticas, y además sus cupos usados | Todas las prácticas |
| Práctica de otro estudiante | Para él no existe (`404`) | La ve |
| Campos | Datos de la práctica | Lo mismo, más `estudiante_alias` y `fecha_anulacion` |

**Campos que ve el estudiante:** `id`, `empresa` (resumen con `id`, `razon_social` y `estado`), `fecha_inicio`, `fecha_fin`, `cargo`, `estado`, `puede_evaluar` y `fecha_creacion`.

---

## Resumen de endpoints

Todos los endpoints exigen sesión (`Authorization: Bearer <access>`).

| Método | Ruta | Quién puede usarlo | Qué hace |
|---|---|---|---|
| GET | `` (raíz) | Estudiante y admin | Lista prácticas (el estudiante, solo las suyas) |
| POST | `` (raíz) | Estudiante | Declara una práctica, y si hace falta crea la empresa |
| GET | `<id>/` | El estudiante dueño y el admin | Muestra el detalle de una práctica |
| PATCH | `<id>/` | El estudiante dueño | Edita fechas o cargo |
| POST | `<id>/anular/` | El estudiante dueño y el admin | Anula una práctica |

---

## Detalle de cada endpoint

### `GET /api/practicas/`

**Quién:** estudiante y admin.

Lista las prácticas, de la más reciente a la más antigua (por fecha de inicio).

- **Estudiante:** solo ve las suyas y recibe también `cupos`, para mostrar cuántas prácticas activas lleva de las 3 permitidas.
- **Admin:** ve las de todos los estudiantes.

**Filtros opcionales** (en la URL):

| Parámetro | Qué filtra |
|---|---|
| `estado` | `activa` o `anulada` |
| `empresa` | ID de una empresa. **Solo tiene efecto para el admin** |

Ejemplo: `GET /api/practicas/?estado=activa`

**Respuesta `200` (estudiante):**

```json
{
  "practicas": [
    {
      "id": 4,
      "empresa": { "id": 12, "razon_social": "Tecnologías Andinas S.A.S.", "estado": "visible" },
      "fecha_inicio": "2026-02-01",
      "fecha_fin": "2026-07-31",
      "cargo": "Desarrollador Jr. (Backend)",
      "estado": "activa",
      "puede_evaluar": true,
      "evaluacion_id": null,
      "fecha_creacion": "2026-08-02T14:10:00Z"
    }
  ],
  "cupos": { "usadas": 1, "maximo": 3 }
}
```

**Respuesta `200` (admin):** el mismo formato, sin `cupos` y con `estudiante_alias` y `fecha_anulacion` en cada práctica.

**Errores:** `400` si `estado` no es un valor válido o `empresa` no es un número.

---

### `POST /api/practicas/`

**Quién:** solo estudiante. Un admin recibe `403`.

Declara una práctica. Hay que enviar **una de dos opciones** para la empresa, nunca las dos ni ninguna:

**Opción A: empresa que ya existe en la plataforma**

```json
{
  "empresa_id": 12,
  "fecha_inicio": "2026-02-01",
  "fecha_fin": "2026-07-31",
  "cargo": "Desarrollador Jr. (Backend)"
}
```

**Opción B: empresa nueva** (queda `por_revision` hasta que el admin la revise)

```json
{
  "empresa_nueva": {
    "razon_social": "Tecnologías Andinas S.A.S.",
    "nit": "900123456-7",
    "sector": "tecnologia",
    "ciudad": "Bogotá",
    "descripcion": "Desarrollo de software a la medida"
  },
  "fecha_inicio": "2026-02-01",
  "fecha_fin": "2026-07-31"
}
```

`cargo` es opcional en ambos casos, y `descripcion` es opcional dentro de `empresa_nueva`.

**Opcional: evaluar en el mismo paso.** Si la práctica ya terminó o lleva al menos 2 meses, se puede agregar `evaluacion` con el mismo formato que `POST /api/evaluaciones/` (sin `practica_id`):

```json
{
  "empresa_id": 12,
  "fecha_inicio": "2026-02-01",
  "fecha_fin": "2026-07-31",
  "evaluacion": {
    "puntajes": [{"criterio_id": 1, "puntaje": 5}, {"criterio_id": 2, "puntaje": 4}],
    "comentario": "Opcional"
  }
}
```

Es todo o nada: si la evaluación no procede, tampoco se guarda la práctica (ni la empresa nueva). La respuesta trae `evaluacion_id` con el id de la evaluación creada.

**Respuesta `201`:** la práctica creada.

**Errores:**
- `400` `"Envía empresa_id o empresa_nueva, pero no ambos"` (también si no se envía ninguno).
- `400` si alguna fecha, el cargo o los datos de la empresa nueva no son válidos.
- `400` `"La fecha de fin no puede ser anterior a la de inicio"`.
- `400` `"No puedes declarar una práctica que todavía no ha empezado"`.
- `400` `"Ya tienes 3 prácticas activas; anula una para declarar otra"`.
- `400` `"Las fechas se cruzan con otra de tus prácticas activas"`.
- `400` `"Esa empresa no está disponible"`, si la empresa está oculta.
- `400` `"Ya existe una empresa con ese NIT"`, si la empresa nueva ya estaba registrada. En ese caso hay que buscarla y usar la opción A.
- `400` si se envía `evaluacion` y no procede: `"Todavía no puedes evaluar esta práctica: ..."`, `"Falta puntuar: ..."`, etc. (ver el módulo `evaluaciones`). En ese caso **no se guarda ni la práctica**.
- `404` `"La empresa no existe"`, si el `empresa_id` no existe.

---

### `GET /api/practicas/<id>/`

**Quién:** el estudiante dueño de la práctica y el admin.

Muestra una práctica con los campos que corresponden al rol.

**Errores:** `404` `"La práctica no existe"`. Es la misma respuesta cuando un estudiante pide una práctica de otro, para no revelar que existe.

---

### `PATCH /api/practicas/<id>/`

**Quién:** solo el estudiante dueño. El admin recibe `403`: no puede editar prácticas ajenas, solo anularlas.

Corrige las fechas o el cargo. Se envían solo los campos que se quieren cambiar. La empresa no se puede cambiar.

```json
{ "fecha_fin": "2026-08-15", "cargo": "Analista de datos" }
```

Las fechas nuevas pasan por las mismas reglas que al declarar (orden, inicio no futuro y sin cruces con las demás prácticas activas).

**Respuesta `200`:** la práctica actualizada.

**Errores:**
- `400` si las fechas o el cargo no son válidos.
- `400` `"La práctica está anulada"`.
- `400` `"La práctica ya tiene una evaluación: solo puedes cambiar el cargo"`.
- `400` `"La fecha de fin no puede ser anterior a la de inicio"`.
- `400` `"No puedes declarar una práctica que todavía no ha empezado"`.
- `400` `"Las fechas se cruzan con otra de tus prácticas activas"`.
- `404` `"La práctica no existe"`.

---

### `POST /api/practicas/<id>/anular/`

**Quién:** el estudiante dueño (sus propias prácticas) y el admin (cualquiera).

Anula la práctica: pasa de `activa` a `anulada` y guarda la fecha de anulación. Libera un cupo del estudiante. No se puede deshacer.

No lleva cuerpo.

**Respuesta `200`:** la práctica con `"estado": "anulada"`.

**Errores:**
- `400` `"La práctica está anulada"`, si ya lo estaba.
- `404` `"La práctica no existe"`.

> Si la práctica tenía evaluación, deja de contar: los promedios solo cuentan prácticas activas, y el estudiante ya no puede editarla ni volver a publicarla.

---

## Relación con otros módulos

- **`empresas`:** al declarar con `empresa_nueva`, este módulo usa `EmpresaService.crear`. Cuando el admin redirige una empresa duplicada, todas sus prácticas pasan automáticamente a la empresa real.
- **`usuarios`:** usa el permiso `EsEstudiante` y el rol del usuario para decidir qué mostrar.
- **`evaluaciones`:** usa `puede_evaluar` (ver abajo) para aceptar o rechazar una evaluación nueva. Cada práctica trae `evaluacion_id`: el id de su evaluación, o `null` si todavía no está evaluada.

### Cuándo `puede_evaluar` es `true`

Se cumplen todas las condiciones:

1. La práctica está `activa`.
2. Todavía no tiene una evaluación (una evaluación por práctica).
3. La empresa no está `oculta`.
4. La práctica **ya terminó** o el estudiante **lleva al menos 2 meses** en ella (`MESES_MINIMOS_PARA_EVALUAR`, contados desde `fecha_inicio`).

La condición 4 no se exige al declarar: una práctica en curso se declara con `puede_evaluar: false` y pasa a `true` sola cuando cumple el tiempo. Deja de serlo cuando se evalúa, se anula o la empresa se oculta.

Ejemplos (hoy es 19 nov 2026):

| Práctica | ¿Se puede evaluar hoy? | Por qué |
|---|---|---|
| 19 oct 2026 – 31 mar 2027 | No, desde el 19 dic 2026 | En curso y lleva solo 1 mes |
| 19 sep 2026 – 31 mar 2027 | Sí | En curso, pero ya lleva justo 2 meses |
| 1 feb – 15 mar 2026 | Sí | Duró 6 semanas, pero ya terminó |
| 1 nov – 19 nov 2026 | Sí | Termina hoy |
| 31 dic 2025 – … | Desde el 28 feb 2026 | Si el día no existe en el mes, se usa el último |

---

## Códigos de error comunes

| Código | Cuándo |
|---|---|
| `400` | Datos inválidos o una regla de negocio no se cumple. Los errores de negocio llegan como `{"detail": "mensaje"}`; los de validación, como `{"campo": ["mensaje"]}` |
| `401` | No se envió token o el token expiró |
| `403` | El rol no permite la acción (por ejemplo, un admin intentando declarar o editar) |
| `404` | La práctica no existe o es de otro estudiante |

---

## Estructura del código

```
practicas/
├── models.py          Modelo Practica y sus estados
├── urls.py            Rutas del módulo
├── views.py           Vistas: reciben la petición y aplican los permisos por rol
├── serializers/       Validan la entrada y deciden qué campos ve cada rol
├── services/          Reglas de negocio y utilidad para sumar meses a una fecha
├── repositories/      Acceso a la base de datos (incluye el bloqueo para el límite de 3)
└── validators/        Regla del cargo
```

El flujo de una petición es: **vista → serializer (valida) → service (reglas) → repository (base de datos)**.

Para que dos declaraciones simultáneas del mismo estudiante no superen el límite de 3, el service bloquea al estudiante en la base de datos (`SELECT ... FOR UPDATE`) mientras hace las comprobaciones y crea la práctica.
