# Verificación de v0.3

La entrega se centra en navegación visual sin registros reales. Las pruebas operativas utilizan bases temporales y valores de prueba que no se incorporan al paquete ni se presentan como información de la empresa.

El esquema no cambia respecto de v0.2. La evaluación de Machine Learning permanece pendiente. La interfaz no presenta resultados calculados, datos ficticios ni una precisión no demostrada.

La vista HTML debe permitir abrir los trece módulos como administrador y doce como supervisor; abrir las tres pestañas predictivas; mostrar la contraseña de acceso; salir y cambiar de perfil de vista previa. Las acciones de escritura muestran un aviso de solo lectura.

No se ha ejecutado la instalación en el PostgreSQL del usuario ni los archivos BAT en Windows. No se prometen mejoras de tiempos o costos antes de medirlas.

Comprobación automatizada: 13 pruebas de backend y 4 pruebas de interfaz. La construcción del frontend se completó con Vite. Las pruebas de seguridad cubren los límites de 8 y 12 caracteres, composición de contraseña, Gmail y exclusión de cargos no autorizados.
