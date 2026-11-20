# Módulo `empresas`

Gestiona las empresas donde los estudiantes hacen sus prácticas. Los estudiantes las registran al declarar una práctica y el admin las revisa antes de publicarlas.

Rutas base: **`/api/empresas/`**

---

## Qué hace el módulo

- **Las empresas no son usuarios.** En el MVP no existe un rol de empresa: una empresa es solo un registro. Lo crea un estudiante cuando declara dónde hizo su práctica, si esa empresa todavía no existe en la plataforma. **Este módulo no tiene endpoint para crear empresas:** se crean con `POST /api/practicas/` enviando `empresa_nueva` (ver el README de `practicas`).
- **Todo pasa por revisión.** Toda empresa nueva entra en estado `por_revision`, aunque el cliente intente mandar otro estado. El admin decide si se publica, se rechaza o es un duplicado de otra.
- **Privacidad del estudiante.** El modelo guarda quién registró cada empresa (`creada_por`), pero ese dato **nunca se expone en la API**: revelaría dónde hizo la práctica ese estudiante.
- **Duplicados.** Si un estudiante registra una empresa que ya existía, el admin la "redirige" a la empresa real. La copia queda oculta, apunta a la original y sus prácticas pasan a la empresa real.
- **Puntaje, perfil y ranking.** Cada empresa visible muestra su puntaje promedio, su puntaje por criterio y sus comentarios aprobados, y hay un ranking por puntaje. El puntaje se calcula al consultar, a partir de las evaluaciones del módulo `evaluaciones`: no se guarda ni se edita.

### Puntaje de una empresa

| Regla | Detalle |
|---|---|
| Qué cuenta | Evaluaciones `activa` de prácticas `activa`. No cuentan las retiradas ni las ocultas, ni las de prácticas anuladas |
| Puntaje general | Promedio del `puntaje_total` de esas evaluaciones, con 2 decimales |
| Puntaje por criterio | Promedio de cada criterio **activo** en esas evaluaciones. Un criterio desactivado deja de mostrarse |
| Mínimo | Con menos de 3 evaluaciones (`MIN_EVALUACIONES_PARA_PUNTAJE`, provisional) el puntaje es `null` y no hay puntaje por criterio. `total_evaluaciones` sí se muestra, para el mensaje "faltan N evaluaciones" |
| Comentarios | Solo los `aprobado` de las evaluaciones que cuentan. Se muestran aunque no se alcance el mínimo |
| Anonimato | Cada comentario trae solo `id`, `texto`, `puntaje_total` y `fecha`: nada del autor, ni las fechas de la práctica ni el cargo |
| Por revisión | Solo muestra el nombre: sin puntaje ni comentarios |
| Duplicados | Al redirigir una empresa, sus prácticas y evaluaciones pasan a la empresa real y suman a su puntaje |

### Modelo `Empresa`

| Campo | Descripción |
|---|---|
| `razon_social` | Nombre legal de la empresa (mínimo 2 caracteres, máximo 150) |
| `nit` | NIT colombiano, único. Formato `900123456-7` |
| `sector` | Uno de los sectores fijos (ver abajo) |
| `ciudad` | Ciudad donde está la empresa |
| `descripcion` | Texto libre, opcional |
| `estado` | `por_revision`, `visible` u `oculta` |
| `creada_por` | Estudiante que la registró. **Privado**, no sale en la API |
| `redirigida_a` | Si era un duplicado, la empresa real. Solo lo ve el admin |
| `motivo_rechazo` | Por qué se rechazó. Solo lo ve el admin |
| `fecha_creacion` | Fecha de registro. Solo la ve el admin |

**Sectores disponibles** (se envía el valor de la izquierda):

`tecnologia`, `finanzas`, `salud`, `educacion`, `comercio`, `manufactura`, `construccion`, `logistica`, `consultoria`, `turismo`, `publico`, `otro`.

### Reglas de validación

| Dato | Regla |
|---|---|
| NIT | 9 dígitos, un guion y el dígito de verificación (`900123456-7`). Solo se valida el formato, no se calcula el dígito |
| Ciudad | Letras (con tildes y ñ), espacios y los signos `.` `'` `-`. Entre 2 y 60 caracteres |
| Razón social | Se recortan los espacios de los extremos; mínimo 2 caracteres |

---

## Estados de una empresa

```
              aprobar
 por_revision ────────► visible
      │                  │   ▲
      │ rechazar         │   │ mostrar
      │ redirigir        │   │ (no si fue redirigida)
      ▼        ocultar   ▼   │
    oculta ◄─────────────────┘
```

| Estado | Significado |
|---|---|
| `por_revision` | Recién creada por un estudiante, pendiente de que el admin la revise |
| `visible` | Aprobada y publicada |
| `oculta` | Rechazada, redirigida a otra empresa u ocultada por el admin |

---

## Quién ve qué

| Situación | Estudiante | Admin |
|---|---|---|
| Listado | Empresas `visible` y `por_revision` | Todas, y puede filtrar por estado |
| Empresa `oculta` | Para él no existe (`404`) | La ve completa |
| Empresa `por_revision` | Solo `id`, `razon_social` y `estado` | La ve completa |
| Empresa `visible` | Datos públicos | Datos públicos más los campos de administración |

**Datos públicos:** `id`, `razon_social`, `nit`, `sector`, `sector_nombre` (el nombre legible, como "Tecnología"), `ciudad`, `descripcion`, `estado`, `puntaje` y `total_evaluaciones`. El detalle agrega el perfil (ver `GET /api/empresas/<id>/`).

Las respuestas de las acciones del admin (aprobar, rechazar, redirigir, ocultar, mostrar y editar) no traen `puntaje` ni `total_evaluaciones`.

**Campos de administración:** `redirigida_a`, `motivo_rechazo` y `fecha_creacion`.

---

## Resumen de endpoints

Todos los endpoints exigen sesión (`Authorization: Bearer <access>`).

| Método | Ruta | Quién puede usarlo | Qué hace |
|---|---|---|---|
| GET | `` (raíz) | Estudiante y admin | Lista empresas, con filtros y su puntaje |
| GET | `ranking/` | Estudiante y admin | Empresas visibles con al menos 3 evaluaciones, de mayor a menor puntaje |
| GET | `<id>/` | Estudiante y admin | Perfil de una empresa: datos, puntaje, puntaje por criterio y comentarios aprobados |
| PATCH | `<id>/` | Admin | Edita los datos de una empresa |
| POST | `<id>/aprobar/` | Admin | Publica una empresa por revisión |
| POST | `<id>/rechazar/` | Admin | Rechaza una empresa por revisión |
| POST | `<id>/redirigir/` | Admin | Marca una empresa por revisión como duplicado de otra |
| POST | `<id>/ocultar/` | Admin | Oculta una empresa visible |
| POST | `<id>/mostrar/` | Admin | Vuelve a publicar una empresa oculta |

---

## Detalle de cada endpoint

### `GET /api/empresas/`

**Quién:** estudiante y admin.

Lista las empresas ordenadas por razón social. Lo que aparece depende del rol (ver "Quién ve qué").

**Filtros opcionales** (en la URL):

| Parámetro | Qué filtra |
|---|---|
| `q` | Texto contenido en la razón social, sin distinguir mayúsculas |
| `sector` | Un sector exacto, por ejemplo `tecnologia` |
| `ciudad` | Ciudad exacta, sin distinguir mayúsculas |
| `estado` | Un estado. **Solo tiene efecto para el admin** |

Ejemplo: `GET /api/empresas/?q=banco&sector=finanzas&ciudad=bogotá`

**Respuesta `200`:** una lista de empresas, cada una con los campos que corresponden al rol. Las visibles traen `puntaje` (`null` si tienen menos de 3 evaluaciones) y `total_evaluaciones`.

**Errores:** `400` si `sector` o `estado` no son valores válidos.

---

### `GET /api/empresas/ranking/`

**Quién:** estudiante y admin.

Empresas `visible` con al menos 3 evaluaciones, ordenadas por puntaje (2 decimales) de mayor a menor. **Desempate:** primero la que tiene más evaluaciones y, si siguen iguales, por razón social. El desempate estaba pendiente en el contexto del proyecto; esta es una propuesta.

**Filtros opcionales:**

| Parámetro | Qué hace |
|---|---|
| `sector` | Solo un sector, por ejemplo `tecnologia` |
| `ciudad` | Solo una ciudad, sin importar mayúsculas ni tildes |
| `limite` | Cuántas empresas devolver, de 1 a 100. Por defecto 20 |

Ejemplo, para un ranking corto en el inicio: `GET /api/empresas/ranking/?limite=5`

**Respuesta `200`:**

```json
{
  "ranking": [
    {"posicion": 1, "id": 4, "razon_social": "...", "sector": "tecnologia", "sector_nombre": "Tecnología", "ciudad": "Bogotá", "estado": "visible", "puntaje": 4.25, "total_evaluaciones": 8, "...": "..."}
  ],
  "minimo_evaluaciones": 3
}
```

**Errores:** `400` si `sector` o `limite` no son válidos.

---

### `GET /api/empresas/<id>/`

**Quién:** estudiante y admin.

Perfil de la empresa: sus datos, según el rol y el estado, más:

| Campo | Descripción |
|---|---|
| `puntaje` | Promedio general, o `null` si no alcanza el mínimo |
| `total_evaluaciones` | Cuántas evaluaciones cuentan |
| `minimo_evaluaciones` | El mínimo para mostrar el puntaje (3) |
| `puntajes_por_criterio` | `[{"criterio_id", "nombre", "puntaje"}]`. Vacío si no alcanza el mínimo |
| `comentarios` | `[{"id", "texto", "puntaje_total", "fecha"}]`, los más recientes primero |

Una empresa `por_revision` le muestra al estudiante solo `id`, `razon_social` y `estado`, sin perfil. El admin siempre ve el perfil completo.

```json
{
  "id": 4, "razon_social": "...", "estado": "visible", "puntaje": 4.25, "total_evaluaciones": 8,
  "minimo_evaluaciones": 3,
  "puntajes_por_criterio": [{"criterio_id": 1, "nombre": "Carga horaria", "puntaje": 3.88}],
  "comentarios": [{"id": 12, "texto": "...", "puntaje_total": 4.6, "fecha": "2026-11-20T15:27:05Z"}]
}
```

**Errores:** `404` `"La empresa no existe"`. Es la misma respuesta cuando un estudiante pide una empresa oculta.

---

### `PATCH /api/empresas/<id>/`

**Quién:** solo admin.

Corrige los datos de una empresa. Se envían solo los campos que se quieren cambiar, con las mismas reglas que al crear. No sirve para cambiar el estado: para eso están las acciones de abajo.

```json
{ "ciudad": "Medellín" }
```

**Respuesta `200`:** la empresa actualizada.

**Errores:**
- `400` si algún campo no cumple las reglas.
- `400` `"Ya existe una empresa con ese NIT"`, si el NIT nuevo pertenece a otra empresa.
- `404` `"La empresa no existe"`.

---

### `POST /api/empresas/<id>/aprobar/`

**Quién:** solo admin.

Publica la empresa: pasa de `por_revision` a `visible`.

No lleva cuerpo.

**Respuesta `200`:** la empresa con `"estado": "visible"`.

**Errores:**
- `400` `"Solo se puede aprobar una empresa por revisión"`.
- `404` `"La empresa no existe"`.

---

### `POST /api/empresas/<id>/rechazar/`

**Quién:** solo admin.

Rechaza la empresa: pasa de `por_revision` a `oculta` y guarda el motivo.

```json
{ "motivo": "El NIT no corresponde a ninguna empresa registrada" }
```

El motivo debe tener entre 5 y 500 caracteres.

**Respuesta `200`:** la empresa con `"estado": "oculta"` y el `motivo_rechazo`.

**Errores:**
- `400` si el motivo es muy corto o muy largo.
- `400` `"Solo se puede rechazar una empresa por revisión"`.
- `404` `"La empresa no existe"`.

---

### `POST /api/empresas/<id>/redirigir/`

**Quién:** solo admin.

Se usa cuando un estudiante registró una empresa que ya existía con otro nombre o con un error. La empresa duplicada pasa a `oculta`, queda apuntando a la real (`redirigida_a`) y **todas sus prácticas se mueven a la empresa real**. Las dos cosas ocurren juntas: si una falla, no se aplica ninguna.

```json
{ "destino_id": 3 }
```

**Condiciones:**
- La empresa a redirigir debe estar `por_revision`.
- La empresa destino debe existir y estar `visible`.
- No se puede redirigir una empresa hacia sí misma.

**Respuesta `200`:** la empresa con `"estado": "oculta"` y `"redirigida_a": 3`.

**Errores:**
- `400` `"Solo se puede redirigir una empresa por revisión"`.
- `400` `"No se puede redirigir una empresa hacia sí misma"`.
- `400` `"Solo se puede redirigir hacia una empresa visible"`.
- `404` `"La empresa no existe"` o `"La empresa destino no existe"`.

> **Pendiente:** cuando exista el módulo de evaluaciones, también se moverán las evaluaciones de la empresa duplicada.

---

### `POST /api/empresas/<id>/ocultar/`

**Quién:** solo admin.

Retira de la plataforma una empresa que estaba publicada: pasa de `visible` a `oculta`.

No lleva cuerpo.

**Respuesta `200`:** la empresa con `"estado": "oculta"`.

**Errores:**
- `400` `"Solo se puede ocultar una empresa visible"`.
- `404` `"La empresa no existe"`.

---

### `POST /api/empresas/<id>/mostrar/`

**Quién:** solo admin.

Vuelve a publicar una empresa oculta: pasa de `oculta` a `visible` y borra el motivo de rechazo, si tenía. Sirve tanto para empresas ocultadas como para empresas rechazadas por error.

No lleva cuerpo.

**Respuesta `200`:** la empresa con `"estado": "visible"`.

**Errores:**
- `400` `"La empresa no está oculta"`.
- `400` `"Una empresa redirigida a otra no se puede volver a mostrar"`.
- `404` `"La empresa no existe"`.

---

## Códigos de error comunes

| Código | Cuándo |
|---|---|
| `400` | Datos inválidos o una regla de negocio no se cumple. Los errores de negocio llegan como `{"detail": "mensaje"}`; los de validación, como `{"campo": ["mensaje"]}` |
| `401` | No se envió token o el token expiró |
| `403` | El rol no permite la acción (por ejemplo, un estudiante intentando aprobar o editar) |
| `404` | La empresa no existe, o es una empresa oculta y quien pregunta es estudiante |

---

## Estructura del código

```
empresas/
├── models.py          Modelo Empresa, estados y sectores
├── urls.py            Rutas del módulo
├── views.py           Vistas: reciben la petición y aplican los permisos por rol
├── serializers/       Validan la entrada y deciden qué campos ve cada rol
├── services/          Reglas de negocio y cambios de estado
├── repositories/      Acceso a la base de datos
└── validators/        Reglas de NIT y ciudad
```

El flujo de una petición es: **vista → serializer (valida) → service (reglas) → repository (base de datos)**. La función `serializar_empresa` decide qué campos se devuelven según el rol de quien pregunta y el estado de la empresa. Los permisos `EsAdmin` y `EsEstudiante` vienen del módulo `usuarios`.
