import getpass
from sqlalchemy import select
from .auth import hasher
from .database import SessionLocal
from .models import User
from .security import check_credentials


def main():
    username = input('Correo del administrador: ').strip().lower()
    password = getpass.getpass('Contraseña (8 a 12 caracteres, mayúscula, minúscula, número y símbolo): ')
    repeat = getpass.getpass('Repetir contraseña: ')
    try:
        check_credentials(username, password)
    except ValueError as e:
        raise SystemExit(str(e))
    if password != repeat:
        raise SystemExit('Las contraseñas no coinciden.')
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.username == username)):
            raise SystemExit('Ese usuario ya existe.')
        db.add(User(username=username, password_hash=hasher.hash(password)))
        db.commit()
    print('Administrador creado. Ya puedes iniciar sesión.')


if __name__ == '__main__':
    main()
