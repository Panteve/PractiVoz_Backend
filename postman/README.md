# Pruebas de contrato (Postman y Newman)

Esta carpeta tiene **una sola colección oficial** con los endpoints de la API:

| Archivo | Qué es |
|---|---|
| `practivoz.postman_collection.json` | Colección completa: preparación (login), usuarios, empresas, prácticas, criterios, evaluaciones, comentarios y auditoría |
| `reportes/` | Reportes HTML de Newman que van al informe |

Si alguien agrega o cambia pruebas, lo hace en esta colección (exportada desde Postman, sobrescribiendo el archivo), no en una copia aparte.

## Cómo correrla

Siempre contra la base de **pruebas** (`TEST=true` en el `.env`), con el backend encendido (`python manage.py runserver`).

1. Cargar los datos semilla y generar el environment con los ids:

   ```powershell
   python manage.py seed --postman-env postman/pruebas.postman_environment.json
   ```

   El environment queda fuera del repo (`*.postman_environment.json` está en el `.gitignore`) porque lleva la contraseña de pruebas.

2. Correr la colección completa y generar el reporte:

   ```powershell
   npm i -g newman newman-reporter-htmlextra
   newman run postman/practivoz.postman_collection.json -e postman/pruebas.postman_environment.json -r cli,htmlextra --reporter-htmlextra-skipSensitiveData --reporter-htmlextra-export postman/reportes/reporte_contrato.html
   ```

`--reporter-htmlextra-skipSensitiveData` deja fuera del reporte los encabezados y cuerpos de cada petición y respuesta (contraseñas de prueba y tokens JWT), y conserva las pruebas y sus resultados. Así el reporte se puede subir al repo.

Varias peticiones cambian datos (suspender, aprobar, redirigir, consultar autor…), así que antes de cada corrida hay que volver a correr el paso 1.

## Ejecutar solo evaluaciones y comentarios

Con el servidor de pruebas encendido y la semilla recién cargada, ejecuta desde la raíz del backend:

```powershell
newman run postman/practivoz.postman_collection.json -e postman/pruebas.postman_environment.json --folder "00 Preparación (login)" --folder "Evaluaciones" --folder "Comentarios"
```

En Postman importa la colección y el entorno generados arriba. En el Runner selecciona esas tres carpetas en el mismo orden. Las peticiones de preparación guardan los datos necesarios para las siguientes.

- **CP-039** crea una práctica de hace una semana, comprueba que es muy pronto para evaluarla y la anula para liberar el cupo. Luego crea una práctica terminada que empieza el 1 de julio, después de la que Laura ya tiene en la semilla.
- **CP-043 y CP-049** usan las sesiones de los dueños de las prácticas y los comentarios. Así se comprueba la regla de negocio sin confundirla con un error por usar otra cuenta.
- **CP-052** intenta ocultar el comentario rechazado en CP-051. La API debe responder 400 y explicar el motivo.

El entorno incluye credenciales de prueba. Antes de compartir un reporte, comprueba que no incluya cuerpos de inicio de sesión, contraseñas ni tokens.

## Reportes actuales

- `reportes/reporte_contrato_usuarios_auditoria.html`: endpoints 1 a 9 y 39 a 41 (Andrés, 12/12/2026). 83 peticiones, 275 verificaciones, 0 fallas.
- [Evaluaciones y comentarios](reportes/reporte_contrato_evaluaciones_comentarios.html) · Endpoints 27 a 38 (Brian, 12/12/2026). 12 casos, 40 peticiones incluidas las de preparación, 136 verificaciones y 0 fallas.
