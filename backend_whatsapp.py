import os
import json
import hmac
import hashlib
from fastapi import FastAPI, Request, Response, status
from dotenv import load_dotenv
import psycopg

load_dotenv()

app = FastAPI(title="WhatsApp Business API - Supabase Persistence")

TOKEN_VERIFICACION = os.getenv("TOKEN_VERIFICACION", "MiTokenSeguro123_XYZ")
APP_SECRET = os.getenv("APP_SECRET")          
DATABASE_URL = os.getenv("DATABASE_URL")

# ── Helpers ──────────────────────────────────────────────────────────────────

def obtener_conexion_db():
    return psycopg.connect(DATABASE_URL)


def verificar_firma(body_bytes: bytes, firma_recibida: str | None) -> bool:
    """
    Calcula HMAC-SHA256 del body crudo con APP_SECRET y lo compara
    de forma segura (timing-safe) contra el header X-Hub-Signature-256.
    """
    if not firma_recibida:
        return False

    firma_esperada = "sha256=" + hmac.new(
        APP_SECRET.encode("utf-8"),
        body_bytes,
        hashlib.sha256,
    ).hexdigest()

    # hmac.compare_digest evita ataques de timing
    return hmac.compare_digest(firma_esperada, firma_recibida)


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/webhook")
async def verificar_webhook(request: Request):
    params = request.query_params
    mode      = params.get("hub.mode")
    token     = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    if mode == "subscribe" and token == TOKEN_VERIFICACION:
        return Response(content=challenge, media_type="text/plain")
    return Response(content="Forbidden", status_code=status.HTTP_403_FORBIDDEN)


@app.post("/webhook")
async def recibir_y_guardar_conversacion(request: Request):
    # ── 1. Leer el body RAW (antes de parsear JSON) ───────────────────────
    body_bytes = await request.body()
    firma      = request.headers.get("x-hub-signature-256")

    # ── 2. Validar firma criptográfica ────────────────────────────────────
    if not verificar_firma(body_bytes, firma):
        print("❌ SEGURIDAD: Firma X-Hub-Signature-256 inválida o ausente.")
        return Response(
            content="Forbidden: invalid signature",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    print("✅ Firma verificada correctamente.")

    # ── 3. Parsear JSON (ahora que la firma es válida) ────────────────────
    try:
        payload = json.loads(body_bytes)
    except json.JSONDecodeError:
        return Response(content="Bad Request", status_code=status.HTTP_400_BAD_REQUEST)

    # ── 4. Procesar el payload ────────────────────────────────────────────
    try:
        if "object" in payload and payload["object"] == "whatsapp_business_account":
            for entry in payload.get("entry", []):
                for change in entry.get("changes", []):
                    value = change.get("value", {})

                    if "messages" in value:
                        contacto       = value.get("contacts", [{}])[0]
                        nombre_usuario = contacto.get("profile", {}).get("name", "Desconocido")
                        telefono       = contacto.get("wa_id")

                        mensaje_data = value.get("messages", [{}])[0]
                        id_meta      = mensaje_data.get("id")
                        texto        = mensaje_data.get("text", {}).get("body", "")
                        timestamp    = mensaje_data.get("timestamp")

                        with obtener_conexion_db() as conexion:
                            with conexion.cursor() as cursor:
                                sql_cliente = """
                                    INSERT INTO clientes (telefono, nombre_whatsapp)
                                    VALUES (%s, %s)
                                    ON CONFLICT (telefono)
                                    DO UPDATE SET nombre_whatsapp = EXCLUDED.nombre_whatsapp;
                                """
                                cursor.execute(sql_cliente, (telefono, nombre_usuario))

                                sql_mensaje = """
                                    INSERT INTO mensajes_analizados
                                        (id_meta_msg, telefono_remitente, texto_original,
                                         timestamp_unix, payload_raw)
                                    VALUES (%s, %s, %s, %s, %s)
                                    ON CONFLICT (id_meta_msg) DO NOTHING;
                                """
                                cursor.execute(sql_mensaje, (
                                    id_meta, telefono, texto,
                                    timestamp, json.dumps(payload),
                                ))

                                print(f"☁️  [SUPABASE] Datos de {nombre_usuario} persistidos.")

                        return Response(content="EVENT_RECEIVED", status_code=status.HTTP_200_OK)

            return Response(content="NO_MESSAGES_FORMAT", status_code=status.HTTP_200_OK)

        print("❌ ERROR 404: Payload de origen no identificado.")
        return Response(content="Not Found", status_code=status.HTTP_404_NOT_FOUND)

    except psycopg.Error as db_err:
        print(f"❌ ERROR 500: Fallo Supabase - {db_err}")
        return Response(content="Supabase Database Error", status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)
    except Exception as e:
        print(f"💥 ERROR 500: Error crítico - {e}")
        return Response(content="Internal Server Error", status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)