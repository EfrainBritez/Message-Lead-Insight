import hmac
import hashlib
from app.config import APP_SECRET

def verificar_firma(body_bytes: bytes, firma_recibida: str | None) -> bool:
    if not firma_recibida:
        return False
    esperada = "sha256=" + hmac.new(
        APP_SECRET.encode(), body_bytes, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(esperada, firma_recibida)