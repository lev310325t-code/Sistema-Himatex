# Herramientas de la versión 0.2

- React y Vite: interfaz y servidor de desarrollo.
- FastAPI y Pydantic: API y validación de solicitudes.
- SQLAlchemy, psycopg y Alembic: persistencia PostgreSQL y esquema versionado.
- pwdlib/Argon2 y PyJWT: contraseñas y sesiones.
- ReportLab: comprobantes y kardex PDF.
- pytest y TestClient: pruebas del circuito en base SQLite aislada.
- Vitest, jsdom y Testing Library: pruebas de interacción de la interfaz.
- pandas/scikit-learn/joblib: entrenamiento separado, todavía sin modelo empresarial validado ni conexión al módulo de planificación.

Las dependencias comprobadas de Python están en backend/requirements-lock.txt; las de Node, en frontend/package-lock.json.
