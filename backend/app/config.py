from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Lee el .env de la raíz del repo (corriendo desde backend/) o uno local.
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")

    database_url: str = "postgresql+psycopg://nulldial:nulldial@localhost:5432/nulldial"

    # Token del panel (Bearer). Cámbialo: es la llave de tu centro de mando.
    admin_token: str = "change-me"

    # Tu número real: nunca se expone, solo se usa como destino del reenvío.
    real_phone_number: str = ""

    # Zona horaria para las ventanas de tiempo (ej. 9:00 a 18:00).
    timezone: str = "America/Monterrey"

    # Twilio. Sin credenciales el sistema corre en modo simulado (dry-run).
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    validate_twilio_signature: bool = True
    # URL pública con la que Twilio llama a tus webhooks (ngrok, dominio, etc.).
    public_base_url: str = "http://localhost:8000"

    # Número de control (un número Twilio tuyo, distinto de los alias). NullDial te
    # manda desde aquí las alertas por SMS y recibe tus respuestas "1/2/3 CÓDIGO".
    # Funciona en cualquier teléfono, incluso sin internet ni smartphone.
    control_number: str = ""
    sms_alerts: bool = True

    # Web Push (iPhone con iOS 16.4+ instalado en inicio, Android, computadoras).
    # Genera las llaves con: python scripts/gen_vapid.py
    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_subject: str = "mailto:admin@nulldial.local"

    # Minutos que dura un "permitir una vez" para que el llamante vuelva a marcar.
    one_time_pass_minutes: int = 15

    cors_origins: str = "http://localhost:5173,http://localhost:8080"


@lru_cache
def get_settings() -> Settings:
    return Settings()
