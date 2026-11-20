# Módulo `evaluaciones`

Gestiona cómo los estudiantes puntúan la empresa donde hicieron su práctica. Incluye tres piezas:

- los **criterios** con los que se puntúa,
- las **evaluaciones**,
- el **comentario** opcional de cada evaluación, con su moderación.

Rutas base: **`/api/evaluaciones/`**

---

## Qué hace el módulo

- **Una evaluación por práctica.** El estudiante evalúa la empresa de una práctica suya. La práctica tiene que estar lista para evaluar (`puede_evaluar` en el módulo `practicas`): ya terminó o lleva al menos 2 meses. Hay dos caminos:
  - declarar la práctica y evaluarla después, cuando cumpla el tiempo, con `POST /api/evaluaciones/`;
  - si ya cumple el tiempo, declarar y evaluar en la misma petición, con el campo `evaluacion` de `POST /api/practicas/`.
- **Se puntúan todos los criterios activos**, cada uno de 1 a 5.
- **El servidor calcula el puntaje total** como promedio ponderado por el peso de cada criterio, con 2 decimales. El frontend solo lo muestra.
- **Retirar y volver a publicar.** El estudiante puede retirar su evaluación y luego volver a publicarla. Es la misma evaluación, no se crea otra.
- **Comentario moderado.** El comentario es opcional y nace `pendiente`. Solo los `aprobados` serán visibles para los demás. Si el estudiante lo edita, vuelve a `pendiente`.
- **Anónima hacia afuera.** Ninguna respuesta de este módulo incluye al autor, ni siquiera para el admin. Consultar al autor con un motivo es un flujo aparte (EP05) que todavía no existe.
- **La empresa sale de la práctica.** La evaluación no guarda la empresa. Si el admin redirige una empresa duplicada, sus prácticas se mueven y las evaluaciones van con ellas.
- **Práctica anulada.** Si se anula la práctica, su evaluación deja de contar y ya no se puede editar ni volver a publicar.

### Modelos

**`Criterio`**

| Campo | Descripción |
|---|---|
| `nombre` | Único, sin importar mayúsculas |
| `descripcion` | Qué significa puntuar bajo o alto |
| `peso` | Porcentaje, de 1 a 100 |
| `activo` | Si se puntúa en evaluaciones nuevas |

La migración `0002_criterios_iniciales` crea los 5 criterios de ejemplo del proyecto, con 20% cada uno:

- carga horaria,
- aprendizaje,
- acompañamiento del tutor,
- trato,
- condiciones del puesto.

**`Evaluacion`**

| Campo | Descripción |
|---|---|
| `practica` | Práctica evaluada (uno a uno). De ahí salen la empresa y el autor |
| `puntaje_total` | Promedio ponderado, de 1.00 a 5.00 |
| `estado` | `activa`, `retirada` u `oculta` |
| `comentario` | Texto del comentario |
| `estado_comentario` | Vacío si no tiene comentario. Si tiene: `pendiente`, `aprobado`, `rechazado`, `retirado` u `oculto` |
| `motivo_rechazo` | Motivo que dio el admin al rechazar el comentario |

**`PuntajeCriterio`**: un puntaje de 1 a 5 por criterio, con una **copia del peso** que tenía el criterio al evaluar.

### Reglas de negocio

| Regla | Detalle |
|---|---|
| Pesos completos | Los pesos de los criterios activos deben sumar 100. Mientras no sumen 100 (el admin los está ajustando), no se aceptan evaluaciones nuevas ni cambios de puntajes |
| Todos los criterios | Hay que enviar un puntaje para cada criterio activo, ni uno más ni uno menos, y cada criterio una sola vez |
| Sin recálculo | Si el admin cambia un peso o desactiva un criterio, las evaluaciones ya hechas conservan sus puntajes, pesos y total. Solo se recalcula si el estudiante vuelve a enviar sus puntajes |
| Comentario | Máximo 1000 caracteres (`MAX_CARACTERES_COMENTARIO`, provisional). Se guarda sin espacios al inicio ni al final |
| Comentario editado | Si cambia el texto, vuelve a `pendiente` y se borra el motivo de rechazo. Si el texto es igual, no cambia nada |
| Quitar el comentario | Se retira con su ruta, no enviando texto vacío. Uno aprobado no se puede retirar (pendiente de definir en el proyecto), pero sí editar |
| Oculta | Una evaluación oculta por el admin ya no se puede editar, retirar ni publicar. Tampoco se puede editar un comentario oculto |

### Estados

**Evaluación**

| Desde | Hacia | Quién |
|---|---|---|
| `activa` | `retirada` | El estudiante |
| `retirada` | `activa` | El estudiante, si la práctica sigue activa |
| `activa` o `retirada` | `oculta` | El admin |

**Comentario**

| Desde | Hacia | Quién |
|---|---|---|
| (sin comentario) o `retirado` | `pendiente` | El estudiante, al escribirlo |
| `pendiente` | `aprobado` | El admin |
| `pendiente` | `rechazado` | El admin, con motivo |
| `pendiente` o `rechazado` | `retirado` | El estudiante |
| `aprobado` o `rechazado` | `pendiente` | Automática, si el estudiante edita el texto |
| `aprobado` | `oculto` | El admin |

---

## Endpoints

Todos exigen sesión (`Authorization: Bearer <access>`). Los errores de negocio responden `{"detail": "..."}`.

### Criterios

| Método | Ruta | Quién | Qué hace |
|---|---|---|---|
| GET | `criterios/` | Cualquiera con sesión | Lista los criterios y `suma_pesos_activos`. El estudiante solo ve los activos; el admin, todos |
| POST | `criterios/` | Admin | Crea un criterio: `nombre`, `peso` y, opcionales, `descripcion` y `activo` |
| PATCH | `criterios/<id>/` | Admin | Edita cualquiera de esos campos. Para desactivar: `{"activo": false}` |

Respuesta de `GET criterios/`:

```json
{
  "criterios": [
    {"id": 1, "nombre": "Carga horaria", "descripcion": "1: ... 5: ...", "peso": 20, "activo": true}
  ],
  "suma_pesos_activos": 100
}
```

### Evaluaciones

| Método | Ruta | Quién | Qué hace |
|---|---|---|---|
| GET | `` | Estudiante o admin | El estudiante ve las suyas; el admin, todas. Filtros: `?estado=` y, solo el admin, `?empresa=<id>` |
| POST | `` | Estudiante | Crea la evaluación de una práctica suya |
| GET | `<id>/` | Autor o admin | Detalle. A otro estudiante le responde 404 |
| PATCH | `<id>/` | Autor | Cambia `puntajes` y/o `comentario`. Puede hacerlo aunque esté retirada |
| POST | `<id>/retirar/` | Autor | `activa` → `retirada` |
| POST | `<id>/publicar/` | Autor | `retirada` → `activa` |
| POST | `<id>/ocultar/` | Admin | Oculta una evaluación inapropiada o sospechosa |

Cuerpo de `POST` (en el `PATCH`, `puntajes` y `comentario` son opcionales):

```json
{
  "practica_id": 7,
  "puntajes": [
    {"criterio_id": 1, "puntaje": 5},
    {"criterio_id": 2, "puntaje": 4}
  ],
  "comentario": "Opcional"
}
```

Respuesta (igual en todas las rutas de evaluación):

```json
{
  "id": 3,
  "practica": {"id": 7, "empresa_id": 2, "empresa_razon_social": "...", "fecha_inicio": "2026-05-04", "fecha_fin": "2026-08-28", "estado": "activa"},
  "estado": "activa",
  "puntaje_total": 3.6,
  "puntajes": [{"criterio_id": 1, "criterio_nombre": "Carga horaria", "puntaje": 5, "peso": 20}],
  "comentario": {"texto": "...", "estado": "pendiente", "motivo_rechazo": null},
  "fecha_creacion": "...",
  "fecha_actualizacion": "..."
}
```

`comentario` es `null` si la evaluación nunca tuvo comentario. `puntaje_total` llega como número.

### Comentarios

| Método | Ruta | Quién | Qué hace |
|---|---|---|---|
| POST | `<id>/comentario/retirar/` | Autor | Retira un comentario `pendiente` o `rechazado` |
| GET | `comentarios/` | Admin | Cola de moderación, los más antiguos primero. Por defecto los `pendientes`; otro estado con `?estado=` |
| POST | `<id>/comentario/aprobar/` | Admin | `pendiente` → `aprobado` |
| POST | `<id>/comentario/rechazar/` | Admin | `pendiente` → `rechazado`. Cuerpo: `{"motivo": "..."}` (obligatorio, máx. 500) |
| POST | `<id>/comentario/ocultar/` | Admin | `aprobado` → `oculto` |

### Errores frecuentes (400)

- "Esta práctica ya tiene una evaluación; puedes editarla"
- "Todavía no puedes evaluar esta práctica: debe haber terminado o llevar al menos 2 meses. Podrás evaluarla cuando cumpla el tiempo"
- "La práctica está anulada" / "Esa empresa no está disponible para evaluar"
- "Falta puntuar: Trato, ..."
- "Hay puntajes para criterios que no existen o no están activos"
- "Cada criterio se puntúa una sola vez"
- "Los criterios de evaluación se están ajustando; inténtalo de nuevo más tarde"
- "Para quitar el comentario, retíralo"
- "Un comentario aprobado no se puede retirar; puedes editarlo y volverá a revisión"
- "La evaluación fue ocultada por moderación y no se puede editar"
- "No puedes volver a publicar la evaluación de una práctica anulada"

---

## Relación con otros módulos

- **`practicas`**:
  - `puede_evaluar` decide si se puede crear la evaluación.
  - La respuesta de cada práctica trae ahora `evaluacion_id`, que es `null` si no está evaluada.
  - Una práctica evaluada solo deja cambiar el cargo, no las fechas.
- **Pendiente, perfil y ranking de empresas (EP06):** el puntaje de cada empresa debe calcularse con las evaluaciones `activa` de prácticas `activa`, y mostrarse solo con un mínimo de 3. Los comentarios visibles serán solo los `aprobado` de evaluaciones `activa`.
