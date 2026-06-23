import os
from dotenv import load_dotenv

load_dotenv()

APP_SECRET          = os.getenv("APP_SECRET", "")
TOKEN_VERIFICACION  = os.getenv("TOKEN_VERIFICACION", "")
DATABASE_URL        = os.getenv("DATABASE_URL", "")

if not all([APP_SECRET, TOKEN_VERIFICACION, DATABASE_URL]):
    raise RuntimeError("Faltan variables de entorno requeridas.")