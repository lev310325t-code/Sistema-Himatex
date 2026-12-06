# Correspondencia con el audio

| Solicitud | Implementación v0.2 | Condición o límite |
|---|---|---|
| Correo y contraseña protegida | Acceso, máscara, política y hash Argon2 | Sin recuperación de contraseña |
| Dashboard | Totales del mes, existencias, alertas y ranking | Ranking sobre últimas 200 ventas |
| Productos detallados | Código, categoría, modelo, color, talla institucional y precio | Existencias por movimientos |
| Parámetros y botón + | Categorías, modelos y colores administrables | Nombres referenciados se conservan |
| Clientes y proveedores | Catálogos con identificadores y activación | Sin datos históricos inventados |
| Lana con código y unidad | Catálogo en kg con mínimo | Sin conversiones no medidas |
| Ficha de varios materiales | Grilla por prenda y validación de consumo | Copia del estándar en cada orden |
| Carrito de ingresos | Varias filas, borrador y confirmación | PDF de comprobante |
| Entrega contra orden | Detalle calculado, revisión de stock y confirmación | Una entrega por orden; cambio requiere autorización y motivo |
| Recepción de producción | Cantidad real y recepciones parciales | Cierre separado para conciliar |
| Devolución y consumo | Devolución limitada a la entrega y detalle neto | Merma en motivo de cierre, sin pesaje estructurado |
| Ventas por unidad/docena | Precio por presentación y descuento base en unidades | Docena mixta desglosada por variante |
| Kardex físico | Lana y prendas con PDF | Orden de registro, no reconstrucción retroactiva por fecha de compra |
| Kardex valorado | PEPS de lana con PDF | Prendas pendientes de costos completos; convención de devoluciones explicada |
| Permisos e historial | Cuatro cargos, autorización API y auditoría | Consultas generales compartidas; no permisos personalizados por campo |
| Planificación | Referencia condicionada a cobertura verificada | ML separado y pendiente de datos suficientes |

Reglas que no estaban cerradas en el audio se adoptaron como decisiones iniciales para revisión, no como prácticas confirmadas de la empresa. No se habilitan lotes físicos, reversión de confirmados ni importación automática de la base anterior en esta entrega.

## Actualización visual v0.3

Los nombres visibles se detallan en NOVEDADES_V03.md. Se limita el acceso a administrador y supervisor y la contraseña nueva a 8-12 caracteres con composición obligatoria y Gmail autorizado. La pantalla de planificación muestra el diseño de las tres etapas, con resultados pendientes; el modelo no se entrenó. No se incorporaron registros reales ni conjuntos simulados.
