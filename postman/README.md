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

## Reportes actuales

- `reportes/reporte_contrato_usuarios_auditoria.html`: endpoints 1 a 9 y 39 a 41 (Andrés, 12/12/2026). 83 peticiones, 275 verificaciones, 0 fallas.
