import os
import json
from fastapi import FastAPI, Request, Response, status
from dotenv import load_dotenv
import psycopg

load_dotenv()

app = FastAPI(title="WhatsApp Business API - Supabase Persistence")

TOKEN_VERIFICACION = os.getenv("TOKEN_VERIFICACION", "MiTokenSeguro123_XYZ")
DATABASE_URL = os.getenv("DATABASE_URL")

# Función para establecer la conexión con Supabase (PostgreSQL)
def obtener_conexion_db():
    return psycopg.connect(DATABASE_URL)

@app.get("/webhook")
async def verificar_webhook(request: Request):
    params = request.query_params
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")
    
    if mode == "subscribe" and token == TOKEN_VERIFICACION:
        return Response(content=challenge, media_type="text/plain")
    return Response(content="Forbidden", status_code=status.HTTP_403_FORBIDDEN)


@app.post("/webhook")
async def recibir_y_guardar_conversacion(request: Request):
    try:
        payload = await request.json()
        
        if "object" in payload and payload["object"] == "whatsapp_business_account":
            for entry in payload.get("entry", []):
                for change in entry.get("changes", []):
                    value = change.get("value", {})
                    
                    if "messages" in value:
                        # 1. Extracción de datos del Payload de Meta
                        contacto = value.get("contacts", [{}])[0]
                        nombre_usuario = contacto.get("profile", {}).get("name", "Desconocido")
                        telefono = contacto.get("wa_id")
                        
                        mensaje_data = value.get("messages", [{}])[0]
                        id_meta = mensaje_data.get("id")
                        texto = mensaje_data.get("text", {}).get("body", "")
                        timestamp = mensaje_data.get("timestamp")
                        
                        # 2. Persistencia en Supabase
                        with obtener_conexion_db() as conexion:
                            with conexion.cursor() as cursor:
                                
                                # Paso A: Upsert del Cliente (Sintaxis PostgreSQL 'ON CONFLICT')
                                sql_cliente = """
                                    INSERT INTO clientes (telefono, nombre_whatsapp) 
                                    VALUES (%s, %s)
                                    ON CONFLICT (telefono) 
                                    DO UPDATE SET nombre_whatsapp = EXCLUDED.nombre_whatsapp;
                                """
                                cursor.execute(sql_cliente, (telefono, nombre_usuario))
                                
                                # Paso B: Inserción del Mensaje + Payload Raw (JSONB nativo)
                                sql_mensaje = """
                                    INSERT INTO mensajes_analizados (id_meta_msg, telefono_remitente, texto_original, timestamp_unix, payload_raw)
                                    VALUES (%s, %s, %s, %s, %s)
                                    ON CONFLICT (id_meta_msg) DO NOTHING;
                                """
                                # Pasamos el payload original serializado como string (psycopg lo mapea a JSONB automáticamente)
                                cursor.execute(sql_mensaje, (id_meta, telefono, texto, timestamp, json.dumps(payload)))
                                
                                # Nota: Al usar bloques 'with', el commit y cierre se manejan automáticamente de forma segura.
                                print(f"☁️ [SUPABASE] Datos e historial de {nombre_usuario} persistidos en la nube.")
                        
                        return Response(content="EVENT_RECEIVED", status_code=status.HTTP_200_OK)
                        
            return Response(content="NO_MESSAGES_FORMAT", status_code=status.HTTP_200_OK)
        else:
            print("❌ ERROR 404: Payload de origen no identificado.")
            return Response(content="Not Found", status_code=status.HTTP_404_NOT_FOUND)

    except psycopg.Error as db_err:
        # Captura y manejo de excepciones específicas de la conexión a la nube de Supabase
        print(f"❌ ERROR 500: Fallo Operación Supabase - {str(db_err)}")
        return Response(content="Supabase Database Error", status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)
    except Exception as e:
        print(f"💥 ERROR 500: Error crítico en procesamiento - {str(e)}")
        return Response(content="Internal Server Error", status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)