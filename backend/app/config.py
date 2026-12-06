from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = 'postgresql+psycopg://textil:CAMBIAR@localhost:5432/textil_db'
    history_complete_start: str = ''
    history_complete_end: str = ''
    secret_key: str
    cors_origins: str = 'http://localhost:5173,http://127.0.0.1:5173'
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')


settings = Settings()
if len(settings.secret_key) < 32 or settings.secret_key.startswith('CAMBIAR'):
    raise ValueError('SECRET_KEY debe reemplazarse por al menos 32 caracteres aleatorios.')
