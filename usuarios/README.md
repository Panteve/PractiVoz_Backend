# Módulo `usuarios`

Gestiona las cuentas de la plataforma: registro de estudiantes, inicio y cierre de sesión con JWT, perfil propio y administración de cuentas (suspender y reactivar).

Rutas base: **`/api/usuarios/`**

---

## Qué hace el módulo

- **Registro solo para estudiantes.** Cualquiera con un correo `@uniempresarial.edu.co` puede crear una cuenta. Solo se valida el formato del correo, no que la persona sea su dueña.
- **Alias automático.** El estudiante no elige su alias: el sistema le asigna uno aleatorio y único (por ejemplo `ZorroVeloz_482`). El alias es lo que se muestra públicamente, así el correo nunca queda expuesto. No se puede editar.
- **Inicio de sesión con correo.** El modelo `Usuario` usa el correo como identificador (no hay `username`). El login devuelve un par de tokens JWT.
- **Roles.** Hay dos: `estudiante` y `admin`. Los admin no se registran por la API; se crean con `python manage.py createsuperuser`.
- **Suspensión (borrado lógico).** El admin puede suspender una cuenta. Una cuenta suspendida no puede iniciar sesión, pero sus datos se conservan y se puede reactivar.

### Modelo `Usuario`

| Campo | Descripción |
|---|---|
| `email` | Correo institucional, único. Se guarda en minúsculas |
| `alias` | Nombre público, único sin distinguir mayúsculas (`Ana_01` = `ana_01`). Lo genera el sistema |
| `rol` | `estudiante` (por defecto) o `admin` |
| `is_active` | `True` si la cuenta está activa. En la API se expone como `estado`: `activo` o `suspendido` |
| `date_joined` | Fecha de registro |

### Reglas de validación

| Dato | Regla |
|---|---|
| Correo | Debe terminar en `@uniempresarial.edu.co` |
| Contraseña | Entre 8 y 64 caracteres, con al menos una mayúscula, una minúscula, un número y un carácter especial |
| Alias | Entre 3 y 20 caracteres, empieza con letra, solo letras, números y `_` (lo cumple siempre el alias generado) |

---

## Resumen de endpoints

| Método | Ruta | Quién puede usarlo | Qué hace |
|---|---|---|---|
| POST | `registro/` | Público | Crea una cuenta de estudiante |
| POST | `login/` | Público | Inicia sesión y devuelve `access` y `refresh` |
| POST | `login/refresh/` | Público (con un `refresh` válido) | Renueva el token `access` |
| POST | `logout/` | Cualquier usuario con sesión | Invalida el `refresh` |
| GET | `yo/` | Cualquier usuario con sesión | Muestra mi perfil |
| PATCH | `yo/` | Cualquier usuario con sesión | Cambia mi contraseña |
| GET | `` (raíz) | Admin | Lista todos los usuarios |
| POST | `<id>/suspender/` | Admin | Suspende una cuenta |
| POST | `<id>/reactivar/` | Admin | Reactiva una cuenta suspendida |

"Con sesión" significa enviar el encabezado `Authorization: Bearer <access>`.

---

## Detalle de cada endpoint

### `POST /api/usuarios/registro/`

**Quién:** público, no requiere token.

Crea una cuenta con rol `estudiante` y le asigna un alias aleatorio.

```json
{
  "email": "ana@uniempresarial.edu.co",
  "password": "Clave#1234"
}
```

**Respuesta `201`:**

```json
{
  "id": 7,
  "email": "ana@uniempresarial.edu.co",
  "alias": "ZorroVeloz_482",
  "rol": "estudiante",
  "estado": "activo",
  "date_joined": "2026-11-18T15:20:00Z"
}
```

**Errores:**
- `400` si el correo no es institucional o la contraseña no cumple las reglas.
- `400` `"Ese correo ya está registrado"`.

---

### `POST /api/usuarios/login/`

**Quién:** público.

Comprueba correo y contraseña y devuelve los tokens. El token `access` incluye además el `rol` y el `alias` del usuario, para que el frontend sepa qué mostrar sin otra petición.

```json
{
  "email": "ana@uniempresarial.edu.co",
  "password": "Clave#1234"
}
```

**Respuesta `200`:**

```json
{
  "access": "<token de acceso>",
  "refresh": "<token de renovación>"
}
```

**Errores:**
- `401` `"No active account found with the given credentials"` si el correo no existe o la contraseña es incorrecta.
- `403` `"Tu cuenta está suspendida. Si crees que es un error, contacta al equipo de moderación."` si la cuenta está suspendida **y la contraseña es correcta**. Con una contraseña incorrecta, una cuenta suspendida responde `401` como cualquier otra: así nadie puede averiguar qué correos están suspendidos sin conocer la contraseña.

---

### `POST /api/usuarios/login/refresh/`

**Quién:** público, pero exige un `refresh` válido.

Entrega un `access` nuevo cuando el anterior expira.

```json
{ "refresh": "<token de renovación>" }
```

**Respuesta `200`:** `{ "access": "<nuevo token de acceso>" }`

**Errores:** `401` si el `refresh` expiró, es inválido o ya se cerró sesión con él.

---

### `POST /api/usuarios/logout/`

**Quién:** cualquier usuario con sesión.

Cierra la sesión: el `refresh` enviado queda en la lista negra y ya no sirve para renovar. El `access` actual sigue siendo válido hasta que expire, por eso el frontend debe borrarlo.

```json
{ "refresh": "<token de renovación>" }
```

**Respuesta `204`:** sin contenido.

**Errores:** `400` `"Token inválido o ya utilizado"`.

---

### `GET /api/usuarios/yo/`

**Quién:** cualquier usuario con sesión (estudiante o admin).

Devuelve el perfil del usuario dueño del token, con el mismo formato que la respuesta del registro.

---

### `PATCH /api/usuarios/yo/`

**Quién:** cualquier usuario con sesión.

Cambia la contraseña propia. Por seguridad exige la contraseña actual. El alias no se puede cambiar.

```json
{
  "password_actual": "Clave#1234",
  "password": "NuevaClave#5678"
}
```

**Respuesta `200`:** el perfil actualizado.

**Errores:**
- `400` si la nueva contraseña no cumple las reglas.
- `400` `"La contraseña actual no es correcta"`.

---

### `GET /api/usuarios/`

**Quién:** solo admin.

Lista todos los usuarios, del más reciente al más antiguo. Incluye las cuentas suspendidas para que el admin pueda reactivarlas.

**Respuesta `200`:** una lista de perfiles.

**Errores:** `403` si quien pregunta no es admin.

---

### `POST /api/usuarios/<id>/suspender/`

**Quién:** solo admin.

Suspende la cuenta indicada. No se borra nada: el usuario simplemente deja de poder iniciar sesión.

No lleva cuerpo.

**Respuesta `200`:** el perfil con `"estado": "suspendido"`.

**Errores:**
- `400` `"No puedes suspender tu propia cuenta"`.
- `400` `"La cuenta ya está suspendida"`.
- `404` `"El usuario no existe"`.

---

### `POST /api/usuarios/<id>/reactivar/`

**Quién:** solo admin.

Vuelve a activar una cuenta suspendida.

No lleva cuerpo.

**Respuesta `200`:** el perfil con `"estado": "activo"`.

**Errores:**
- `400` `"La cuenta ya está activa"`.
- `404` `"El usuario no existe"`.

---

## Códigos de error comunes

| Código | Cuándo |
|---|---|
| `400` | Datos inválidos o una regla de negocio no se cumple. Los errores de negocio llegan como `{"detail": "mensaje"}`; los de validación, como `{"campo": ["mensaje"]}` |
| `401` | Credenciales incorrectas, no se envió token, el token expiró o el token es de una cuenta que ya fue suspendida |
| `403` | El usuario tiene sesión pero su rol no le permite esa acción, o intentó iniciar sesión con una cuenta suspendida |
| `404` | El recurso no existe |

---

## Estructura del código

```
usuarios/
├── models.py          Modelo Usuario, roles y manager (login con correo)
├── permissions.py     Permisos EsAdmin y EsEstudiante (los usan otros módulos)
├── urls.py            Rutas del módulo
├── views.py           Vistas: reciben la petición y devuelven la respuesta
├── serializers/       Validan la entrada y dan forma a la salida
├── services/          Reglas de negocio y generador de alias
├── repositories/      Acceso a la base de datos
└── validators/        Reglas de correo, alias y contraseña
```

El flujo de una petición es: **vista → serializer (valida) → service (reglas) → repository (base de datos)**. Los errores de negocio se lanzan desde el service con las excepciones de `common/exceptions.py` y el manejador de `common/handlers.py` los convierte en la respuesta HTTP correspondiente.
