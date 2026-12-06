# Demostración manual de Sistema-Himatex

Todos los registros siguientes son datos ficticios de demostración. La base operativa se entrega vacía. No ejecutar repetidamente las entradas de stock: comprueba los documentos ya confirmados antes de volver a registrar.

## 1. Administración y registros
1. Ingresa con el administrador creado durante la instalación.
2. Administración → Parámetros: registra categoría `Ruanas DEMO`, modelo `Doble cara DEMO`, color `Negro DEMO` y motivo de salida `Donación autorizada DEMO`. No requieren contacto.
3. Registros → Productos: código `DEMO-RUA-001`, nombre `Ruana doble cara DEMO`, categoría, modelo y color anteriores, talla vacía y precio de referencia por unidad Bs 140. Guardar. La existencia inicial del catálogo es cero.
4. Registros → Insumos: código `DEMO-LAN-001`, nombre `Lana para demostración`, color anterior, mínimo 2 kg. Guardar. No confundir mínimo con existencia.
5. Administración → Usuarios: crear supervisor con Gmail y contraseña propios. En Roles, comprobar la matriz. El supervisor no administra cuentas. No uses credenciales de personas reales en capturas públicas.

## 2. Almacenes de insumos: ingreso
1. Ingresos → Existencias iniciales de lana.
2. Fecha actual, referencia `DEMO-INICIAL-001`, nota `Saldo de prueba`.
3. Selecciona la lana, cantidad 20 kg, precio por kg 20 (costo ficticio).
4. Agregar al detalle → Guardar borrador. Verifica que aún no hay entrada de stock.
5. Confirmar y registrar movimiento. Comprueba saldo 20 kg.
6. Reportes → Kardex insumos: selecciona la lana y consulta. Debe aparecer entrada 20 y saldo 20.

## 3. Ficha y orden de producción
1. Operaciones → Fichas técnicas: selecciona la prenda y añade lana con 0,6 kg por prenda. Solo para esta demostración, confirma la ficha para habilitar el circuito. No incorporar esta cantidad al informe como consumo medido.
2. Órdenes de producción: crea 24 prendas con responsable de prueba. La receta de la orden requerirá 14,4 kg.
3. Almacenes de insumos → Salidas → selecciona la orden. Verifica los 14,4 kg del detalle; guarda y confirma.
4. Saldo esperado de lana: 20 − 14,4 = 5,6 kg. La orden pasa a producción.

## 4. Recepción y devolución
1. Almacenes de producto terminado → Ingresos → Recepción de prendas. Selecciona la orden y recibe 12 unidades. Confirma. El saldo terminado será 12.
2. Registra una segunda recepción de 12 unidades para la misma orden. Saldo terminado: 24; recibidas: 24.
3. Almacenes de insumos → Ingresos → Devolución de lana: misma orden, 0,4 kg. Confirma. Saldo de lana: 6 kg.
4. Operaciones → Órdenes de producción: cierra y concilia con un motivo. La ficha de prueba estimaba 14,4 kg; la entrega neta después de devolución es 14 kg. No presentar esa diferencia como medición real de la empresa.

## 5. Venta
1. Ventas → Ventas. Selecciona la prenda; cantidad 1; unidad `docena`; precio de esa docena Bs 1.560. Añade, guarda y confirma.
2. Verifica que se vendieron 12 prendas y quedan 12. El precio por prenda es Bs 130.
3. Registra otra venta: cantidad 1, unidad `unidad`, precio Bs 140. Confirma. Quedan 11 prendas y el total de ventas es Bs 1.700.
4. Una docena equivale a 12 prendas: nunca introduzcas cantidad 12 y unidad docena si solo vendiste doce prendas.

## 6. Salida diferente de venta
1. Almacenes de producto terminado → Salidas.
2. Referencia `DEMO-DON-001`, motivo `Donación autorizada DEMO`.
3. Selecciona 2 unidades de la prenda, precio 0. Guarda y confirma.
4. Saldo final: 9 prendas. Las ventas deben permanecer en 13 prendas y Bs 1.700; la donación no es ingreso comercial.

## 7. Evidencia de funcionamiento
- Kardex insumos: +20 −14,4 +0,4 = 6 kg.
- Kardex producto terminado: +12 +12 −12 −1 −2 = 9 prendas.
- Reportes generales de entradas/salidas: consultar un rango que incluya la fecha de las operaciones y exportar CSV.
- Reportes de ventas: confirmar Bs 1.700; la donación aparece en salidas de almacén, no como venta.
- Recarga el navegador y comprueba persistencia.
- Intenta una salida de 10 prendas cuando solo quedan 9: debe rechazarse sin modificar el saldo.
- No confirmes dos veces: los documentos procesados no deben duplicar movimientos.
- La predicción sigue pendiente; no inventar métricas, porcentajes de exactitud ni resultados de entrenamiento.
