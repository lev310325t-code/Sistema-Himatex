import re


def check_credentials(email, password):
    if not re.fullmatch(r'[a-zA-Z0-9._%+\-]+@gmail\.com', email):
        raise ValueError('El usuario debe ser un Gmail autorizado.')
    if not 8 <= len(password) <= 12:
        raise ValueError('La contraseña debe tener entre 8 y 12 caracteres.')
    if not (any(c.isupper() for c in password) and any(c.islower() for c in password) and any(c.isdigit() for c in password) and any(not c.isalnum() and not c.isspace() for c in password)):
        raise ValueError('Incluye mayúscula, minúscula, número y símbolo.')
    if any(c.isspace() for c in password):
        raise ValueError('La contraseña no puede contener espacios.')
