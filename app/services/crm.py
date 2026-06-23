from app.db.connection import pool
from app.services.sentiment import analizar
import json

def procesar_mensaje(payload: dict) -> None:
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            if "messages" not in value:
                continue

            contacto       = value.get("contacts", [{}])[0]
            nombre_usuario = contacto.get("profile", {}).get("name", "Desconocido")
            telefono       = contacto.get("wa_id")

            msg       = value.get("messages", [{}])[0]
            id_meta   = msg.get("id")
            texto     = msg.get("text", {}).get("body", "")
            timestamp = msg.get("timestamp")

            # Análisis de sentimiento
            sentimiento = analizar(texto)

            with pool.connection() as conn:
                with conn.cursor() as cur:

                    cur.execute("""
                        INSERT INTO clientes (telefono, nombre_whatsapp)
                        VALUES (%s, %s)
                        ON CONFLICT (telefono)
                        DO UPDATE SET
                            nombre_whatsapp = EXCLUDED.nombre_whatsapp,
                            updated_at = NOW();
                    """, (telefono, nombre_usuario))

                    cur.execute("""
                        INSERT INTO mensajes_analizados (
                            id_meta_msg, telefono_remitente, texto_original,
                            timestamp_unix,
                            idioma_detectado, sentimiento_label,
                            score_positivo, score_neutro,
                            score_negativo, score_compound,
                            payload_raw
                        ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                        ON CONFLICT (id_meta_msg) DO NOTHING;
                    """, (
                        id_meta, telefono, texto, timestamp,
                        sentimiento["idioma_detectado"],
                        sentimiento["sentimiento_label"],
                        sentimiento["score_positivo"],
                        sentimiento["score_neutro"],
                        sentimiento["score_negativo"],
                        sentimiento["score_compound"],
                        json.dumps(payload),
                    ))

            print(f"✅ [{sentimiento['sentimiento_label'].upper()}] "
                  f"{nombre_usuario} ({idioma}): {texto[:60]}")