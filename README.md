# Sistema-Himatex

Sistema web para el registro comercial, el control de almacenes de lana y producto terminado y el apoyo a la planificación de la producción textil.

**Autor:** Ricardo Levid Castro Espinoza. Ingeniería de Sistemas, Universidad Salesiana de Bolivia, La Paz.

## Problema, objetivo y beneficiarios
Los registros manuales necesitan relacionar ventas, prendas, disponibilidad de lana y consumos por producto. El objetivo es organizar esas operaciones y apoyar la planificación con información verificable. Los beneficiarios directos son el administrador, el supervisor y el personal operativo; los compradores se benefician indirectamente de una consulta más clara de disponibilidad.

## Qué incluye
- Menú organizado según el esquema del docente: Vista general, Administración, Registros, Operaciones, Almacenes de insumos, Almacenes de producto terminado, Ventas y Reportes.
- Usuarios (alta, activación, desactivación y asignación entre administrador y supervisor). Roles visibles y permisos aplicados en el servidor. No se crean perfiles arbitrarios ni permisos personalizados en esta entrega.
- Parámetros: categorías, modelos, colores, fabricantes, motivos de salida y unidades de referencia. Las conversiones operativas incluyen kilogramos, bolsas según el peso configurado por fabricante, unidades y docenas (12 unidades). Añadir un nombre de unidad no introduce automáticamente una conversión nueva. = 12 unidades; añadir un nombre de unidad no introduce una conversión nueva.
- Insumos, productos y proveedores; clientes dentro de Ventas.
- Almacenes de insumos: existencias iniciales, compras, entrega a producción y devolución de sobrantes; reportes generales de ingreso y salida por fecha, exportables a CSV.
- Producto terminado: existencias iniciales y recepciones de producción; salidas por baja, donación u otros motivos, separadas de ventas; reportes generales por fecha, exportables a CSV.
- Kardex físico de insumos y producto terminado con entrada, salida y saldo, consulta y PDF. Orden de registro para el kardex; fecha de operación para reportes generales. Valoración PEPS de lana disponible cuando cada ingreso tiene un costo válido.
- Fichas técnicas, órdenes, entregas de lana, recepción parcial y conciliación. Documentos con borrador y confirmación; los borradores no afectan existencias y los confirmados no se borran.
- Ventas por unidad o docena. El precio del detalle corresponde a la presentación seleccionada: 1 docena a Bs 1.560 equivale a 12 prendas a Bs 130. Para docenas combinadas, registrar las líneas por producto en unidades al precio acordado; la interfaz no tiene un agrupador comercial automático de docenas combinadas.
- Panel con indicadores y gráficos basados en operaciones guardadas, navegación plegable, buscador de módulos y diseño adaptable con identidad verde.

## Estado del componente predictivo
No se cargaron cuadernos reales ni se entrenó un modelo. La predicción continúa señalada como pendiente. La planificación de referencia existente no se presentará como Machine Learning validado. Los consumos utilizados en las pruebas, incluidos los 0,5 kg por ruana clásica, corresponden a datos ficticios y no constituyen mediciones aprobadas por la empresa. Las mejoras de tiempos y exactitud deberán medirse posteriormente.

## Tecnologías
Frontend: React y Vite. Backend: Python y FastAPI. Base operativa: PostgreSQL mediante SQLAlchemy y Alembic. Autenticación: hash Argon2 y token de sesión. Reportes: ReportLab y CSV. pandas y scikit-learn pertenecen a la fase predictiva separada, todavía pendiente.

## Instalación detallada en Windows

### 1. Descargar e instalar el sistema

Descarga el código fuente desde GitHub mediante
Code → Download ZIP o clona el repositorio
utilizando su dirección.

Para una instalación nueva, coloca los archivos
en una carpeta independiente, como
`C:\Proyectos\Sistema-Himatex`.

No reemplaces ni borres instalaciones anteriores.
Si utilizas otra carpeta, adapta las rutas de
los comandos.

Comprueba que Python 3.13 (`py -3.13 --version`),
Node.js (`node --version`) y npm
(`npm.cmd --version`) estén instalados correctamente.

### 2. PostgreSQL
Comprueba que el servicio de PostgreSQL esté iniciado. Para una instalación independiente, crea desde pgAdmin una base **himatex_db** (clic derecho en Databases → Create → Database). El script `database/create_database.sql` se proporciona como referencia, no contiene datos de la empresa.

### 3. Backend
Abre PowerShell y ejecuta cada comando por separado:

```powershell
cd C:\Proyectos\Sistema-Himatex\backend
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe configure.py
```

En el asistente ingresa servidor `localhost`, puerto `5432`, base `himatex_db`, tu usuario PostgreSQL y su contraseña. El asistente genera una clave de sesión aleatoria y conserva cualquier `.env` existente.

```powershell
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe -m app.create_admin
```

Introduce el Gmail autorizado y una contraseña propia de 8 a 12 caracteres, con mayúscula, minúscula, número y símbolo. No publiques la contraseña ni `.env`.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Mantén abierta esta terminal. `http://127.0.0.1:8000/api/health` comprueba conexión y disponibilidad. La raíz `/` no es la interfaz.

### 4. Frontend
En otra terminal:

```powershell
cd C:\Proyectos\Sistema-Himatex\frontend
npm.cmd ci
npm.cmd run dev
```

Abre `http://localhost:5173`. Mantén ambas terminales abiertas. Para detener, presiona Ctrl+C en cada una. Los archivos `INICIAR_BACKEND.bat` e `INICIAR_FRONTEND.bat` permiten volver a encender después de instalar.

### Conservar los datos y el acceso de la versión anterior
El esquema de la base de datos incorpora campos para configurar el peso y precio referencial de las bolsas de lana por fabricante. Las actualizaciones se administran mediante migraciones de Alembic. Si deseas continuar con la base anterior, realiza primero un respaldo en pgAdmin. Copia **localmente** `backend/.env` desde tu instalación anterior a la nueva, instala dependencias y ejecuta `alembic upgrade head`. No ejecutes `configure.py` ni vuelvas a crear el administrador si ya existen. Esto reutiliza los registros y las credenciales anteriores; no los envíes al repositorio. Si eliges una base nueva, los registros de la versión anterior no se importan automáticamente.

## Demostración recomendada
Seguir `docs/DEMOSTRACION.md`: registrar parámetros, producto y lana, ingresar 20 kg, fabricar 24 prendas, recibir en dos partes, devolver sobrante, vender y registrar una salida no comercial. Consultar kardex y reportes. Los resultados se comprobarán en pantalla después de confirmar y tras recargar.

## Pruebas y limitaciones verificadas
Se incluyen pruebas de backend y frontend. El archivo `docs/VALIDACION_HIMATEX.md` distingue pruebas ejecutadas y pendientes. Las pruebas automatizadas de almacenamiento usan SQLite aislado, no sustituyen la comprobación de instalación y concurrencia sobre PostgreSQL en tu equipo. No se incluyen datos reales, una base cargada ni credenciales preconfiguradas.

## Repositorio GitHub
El código está organizado en `frontend`, `backend`, `database`, `machine-learning` y `docs`. `.gitignore` excluye entornos, dependencias, datos, claves y resultados. Antes de publicar, confirma que `.env`, cuadernos, capturas con datos personales, respaldos y contraseñas no estén dentro del repositorio.

Desde la carpeta raíz:

```powershell
git init
git add .
git commit -m "Sistema-Himatex: almacenes, parámetros y reportes"
git branch -M main
```

Crea un repositorio **Sistema-Himatex** en tu cuenta de GitHub. Usa la dirección que GitHub te muestre:

```powershell
git remote add origin URL_REAL_DE_TU_REPOSITORIO
git push -u origin main
```

Si es privado, habilita acceso a los docentes desde GitHub. No se ha creado ni publicado automáticamente un repositorio. GitHub Pages puede mostrar el HTML de vista previa, pero no ejecuta FastAPI ni PostgreSQL. El README contiene las instrucciones para ejecutar el sistema completo.

## Entrega académica
En los anexos del PDF del informe, añade «Prototipo o demostración de la propuesta de solución», identifica la opción 1 y coloca el enlace real del repositorio y estas instrucciones de ejecución o un enlace de demostración accesible. Comprobar los permisos de acceso. El prototipo complementa el apartado 1.5, no acredita entrenamiento predictivo ni evaluación definitiva.

## Vista previa
`Sistema-Himatex_Vista-previa.html` permite revisar el diseño sin instalar. Es de solo lectura y no requiere credenciales. Los botones de acceso como administrador/supervisor son exclusivos de esta vista local; no existen en el sistema conectado. Guardar documentos, confirmar movimientos y obtener reportes con datos requieren el backend y la base operativa.
