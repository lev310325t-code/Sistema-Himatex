# Alcance de la revisión visual v0.3

El HTML representa el frontend real de esta versión mediante un adaptador de solo lectura que devuelve colecciones vacías. No sustituye a una sesión autenticada del backend. La vista previa no hace peticiones de red y bloquea las escrituras y descargas.

## Correspondencia de pantallas

| Clave anterior | Rótulo nuevo |
|---|---|
| Dashboard | Panel de control |
| Productos | Catálogo de productos |
| Lana | Materia prima |
| Fichas técnicas | Fichas técnicas |
| Inventario | Inventarios |
| Producción | Órdenes de producción |
| Ventas | Ventas |
| Clientes | Clientes |
| Proveedores | Proveedores |
| Parámetros | Catálogos auxiliares |
| Reportes | Reportes |
| Planificación | Planificación de producción |
| Usuarios y permisos | Administración de accesos |

Los procesos y las rutas API mantienen su identificación interna. El informe académico no se modificó. En una revisión posterior deberán actualizarse las capturas y los rótulos de los diagramas correspondientes.

## Pendiente para la siguiente etapa con datos reales

Transcribir y verificar los registros; comprobar continuidad y códigos; establecer la granularidad temporal; evaluar modelos con separación temporal y referencia básica; integrar resultados y métricas con la pantalla. No se anticipan fechas, cantidades, errores ni precisión.

Se conservan las limitaciones operativas de v0.2: una entrega de lana por orden, sin reversión de documentos confirmados, sin costeo completo de prendas y sin lotes físicos. La vista de validación no representa una evaluación ya realizada.

La política de 8 a 12 caracteres y Gmail se valida en la creación de cuentas. El sistema no inicia sesión con Google. Las cuentas existentes no se modifican automáticamente. El acceso actual se limita al administrador y supervisor, conservando los demás registros.
