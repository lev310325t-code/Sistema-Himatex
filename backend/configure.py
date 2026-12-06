"""Asistente local: crea .env sin mostrar ni distribuir contraseñas."""
from pathlib import Path
from getpass import getpass
from urllib.parse import quote
import secrets

path = Path(__file__).resolve().parent / '.env'
if path.exists():
    raise SystemExit('Ya existe backend/.env. Conservado. Edita ese archivo si necesitas cambiar la conexión.')
host = input('Servidor PostgreSQL [localhost]: ').strip() or 'localhost'
port = input('Puerto [5432]: ').strip() or '5432'
name = input('Base NUEVA [himatex_db]: ').strip() or 'himatex_db'
user = input('Usuario PostgreSQL [postgres]: ').strip() or 'postgres'
password = getpass('Contraseña de PostgreSQL: ')
if not password:
    raise SystemExit('La contraseña no puede quedar vacía.')
url = f'postgresql+psycopg://{quote(user, safe="")}:{quote(password, safe="")}@{host}:{port}/{quote(name, safe="")}'
path.write_text(f'DATABASE_URL={url}\nSECRET_KEY={secrets.token_urlsafe(48)}\nCORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173\nHISTORY_COMPLETE_START=\nHISTORY_COMPLETE_END=\n', encoding='utf-8')
print('Configuración creada. Siguiente: alembic upgrade head y python -m app.create_admin.')
