# Módulo `auditoria`

Permite que el admin consulte **quién escribió una evaluación** (o su comentario) y deja un registro de cada consulta. Es la parte de auditoría de EP05: la plataforma es anónima hacia afuera, pero el equipo de moderación puede identificar al autor en casos justificados, y cada vez que lo hace queda constancia.

Rutas base: **`/api/auditoria/`**. **Todo el módulo es solo para el admin**; un estudiante recibe `403`.

---

## Qué hace el módulo

- **Consultar al autor exige un motivo.** No hay forma de ver al autor sin dar una razón, de entre 10 y 500 caracteres.
- **Primero se registra y después se revela.** La consulta y su registro van en la misma operación: si el registro no se pudiera guardar, la respuesta no entrega al autor.
- **Registro de solo lectura.** No hay rutas para editar ni borrar (`PATCH` y `DELETE` responden `405`). El modelo también lo impide: guardar un registro existente, borrarlo o hacer `update()`/`delete()` en lote lanza `RegistroSoloLecturaError`.
- **El registro no revela al autor.** Cada entrada muestra quién consultó, cuándo, por qué y qué evaluación, pero **no** quién la escribió. Si mostrara al autor, cualquiera podría verlo leyendo el registro sin dejar un registro propio.
- **Evaluación o comentario.** El comentario va dentro de la evaluación (ver el módulo `evaluaciones`), así que consultar el autor de un comentario es consultar el de su evaluación.
- **Se protege el historial.** Mientras exista un registro, ni el admin que consultó ni la evaluación se pueden borrar de la base (`on_delete=PROTECT`).

### Modelo `ConsultaAutor`

| Campo | Descripción |
|---|---|
| `admin` | Quién hizo la consulta |
| `evaluacion` | Qué evaluación se consultó |
| `motivo` | Por qué, obligatorio (10 a 500 caracteres) |
| `fecha` | Cuándo; la pone el servidor |

---

## Endpoints

| Método | Ruta | Qué hace |
|---|---|---|
| POST | `consultas-autor/` | Consulta al autor de una evaluación y deja el registro |
| GET | `consultas-autor/` | Lista el registro, de la consulta más reciente a la más antigua |
| GET | `consultas-autor/<id>/` | Una entrada del registro |

### `POST /api/auditoria/consultas-autor/`

```json
{"evaluacion_id": 12, "motivo": "Reporte de comentario con datos personales de un tercero"}
```

**Respuesta `201`:**

```json
{
  "consulta": {
    "id": 3,
    "fecha": "2026-11-25T14:02:11Z",
    "motivo": "Reporte de comentario con datos personales de un tercero",
    "admin": {"id": 1, "alias": "admin"},
    "evaluacion": {"id": 12, "empresa_id": 4, "empresa_razon_social": "..."}
  },
  "autor": {"id": 7, "alias": "OsoAudaz_269", "email": "...@uniempresarial.edu.co", "estado": "activo"}
}
```

**Errores:**
- `400` si falta el motivo o tiene menos de 10 caracteres (los espacios de los extremos no cuentan).
- `404` `"La evaluación no existe"`. En ese caso no se registra nada.

### `GET /api/auditoria/consultas-autor/`

**Filtros opcionales:**

| Parámetro | Qué filtra |
|---|---|
| `admin` | Id del admin que consultó |
| `evaluacion` | Id de la evaluación |
| `desde` / `hasta` | Rango de fechas (`AAAA-MM-DD`), ambos incluidos |

**Respuesta `200`:** `{"consultas": [...]}`, cada una con el formato de `consulta` de arriba (sin el autor).

**Errores:** `400` si una fecha no es válida o `hasta` es anterior a `desde`.

### `GET /api/auditoria/consultas-autor/<id>/`

**Respuesta `200`:** una entrada, con el mismo formato. **Errores:** `404` `"La consulta no existe"`.

---

## Relación con otros módulos

- **`evaluaciones`:** cada registro apunta a una evaluación. Ocultar evaluaciones inapropiadas, la otra parte de EP05, está en `POST /api/evaluaciones/<id>/ocultar/`.
- **`usuarios`:** el autor se obtiene de la práctica de la evaluación (`evaluacion.practica.estudiante`).
