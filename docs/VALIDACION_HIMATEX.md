# Validación de Sistema-Himatex

## Comprobaciones ejecutadas

- Compilación de producción de React/Vite: completada.
- Backend: 16 pruebas aprobadas con FastAPI TestClient y SQLite aislado.
- Frontend: 4 pruebas aprobadas en entorno DOM (Vitest y Testing Library).
- Navegación por los 24 destinos, formularios separados por almacén y dirección, formulario de categoría sin contacto, motivo obligatorio en salida no comercial y consulta al endpoint correcto de reportes.
- Circuito HTTP en entorno aislado: ingreso de 20 kg, orden de 24 prendas a 0,6 kg/prenda de prueba, entrega de 14,4 kg, dos recepciones de 12 prendas, devolución de 0,4 kg, conciliación, venta de una docena por Bs 1.560 y una unidad por Bs 140, y salida no comercial de 2 unidades. Saldos comprobados: 6 kg de lana y 9 prendas; ventas Bs 1.700.
- Pruebas de documento duplicado, intento de saldo negativo, separación de donación y venta, reportes sin borradores, filtros de fecha y rechazo de acceso sin autenticación.
- Pruebas previas conservadas de recepción parcial, recetas, unidades, costos y permisos.

## Pendiente de comprobar en tu equipo

- Instalación y migración de la conexión PostgreSQL real; recuperación de respaldo y concurrencia de operaciones sobre PostgreSQL. No se ejecutó un servidor PostgreSQL en este entorno de pruebas.
- Revisión visual final en tu navegador y móvil. Las pruebas de interfaz fueron de DOM; no se completó una captura automatizada de navegador en este entorno.
- Prueba guiada por administrador y supervisor con sus cuentas autorizadas.
- Verificación de los códigos y modelos reales, precios aplicables y medición de consumo por producto.
- Preparación de registros históricos y entrenamiento predictivo; no realizados.

## Resultados esperados para la demostración

| Comprobación | Resultado |
|---|---|
| Catálogo sin movimiento | Existencia cero hasta confirmar ingreso o recepción |
| Documento en borrador | No modifica stock ni reportes de movimientos confirmados |
| Ingreso inicial de lana | Entrada y saldo de 20 kg |
| Entrega a producción | Salida de 14,4 kg; saldo 5,6 kg |
| Devolución recuperable | Entrada de 0,4 kg; saldo 6 kg |
| Recepciones de prendas | Dos entradas de 12; total 24 |
| Venta docena y unidad | Salida de 13 prendas; importe Bs 1.700 |
| Donación de 2 prendas | Saldo terminado 9; no aumenta ventas |
| Intento de salida superior al saldo | Rechazo sin cambiar existencias |
| Repetición de confirmación | Rechazo sin duplicar movimientos |

Los valores anteriores son datos de prueba. El sistema se entrega sin esos registros y sin credenciales de demostración activas.
