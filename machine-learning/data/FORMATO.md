# Formato de entrenamiento

CSV UTF-8 con columnas fecha (AAAA-MM-DD), sku y cantidad (unidades). Puede utilizarse la exportación de ventas, que incluye campos adicionales.

Verifica primero que los registros representen un historial completo, que una ausencia corresponda a cero ventas y que los códigos se hayan normalizado. No importes automáticamente los cuadernos como ventas actuales: afectarían existencias sin conciliar el saldo inicial.

Instala requirements.txt en un entorno separado. Desde machine-learning ejecuta:

```powershell
python src/train.py --csv data/ventas.csv --start AAAA-MM --end AAAA-MM --complete-history
```

Reemplaza ambos periodos por meses completos comprobados. No declares completo febrero de 2025 si el registro comienza el día 6, ni octubre si termina el día 1. El flag no verifica el cuaderno: declara que ya se realizó esa revisión. Se exigen al menos 18 meses cerrados por variante después del primer mes. No hay un modelo real distribuido ni integración automática del archivo entrenado con la API.
