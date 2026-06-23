import json
from fastapi import APIRouter, Request, Response, status
from app.config import TOKEN_VERIFICACION
from app.services.signature import verificar_firma
from app.services.crm import procesar_mensaje

router = APIRouter()

@router.get("/webhook")
async def verificar(request: Request):
    p = request.query_params
    if p.get("hub.mode") == "subscribe" and p.get("hub.verify_token") == TOKEN_VERIFICACION:
        return Response(content=p.get("hub.challenge"), media_type="text/plain")
    return Response(content="Forbidden", status_code=status.HTTP_403_FORBIDDEN)


@router.post("/webhook")
async def recibir(request: Request):
    body_bytes = await request.body()

    if not verificar_firma(body_bytes, request.headers.get("x-hub-signature-256")):
        return Response(content="Forbidden", status_code=status.HTTP_403_FORBIDDEN)

    try:
        payload = json.loads(body_bytes)
    except json.JSONDecodeError:
        return Response(content="Bad Request", status_code=status.HTTP_400_BAD_REQUEST)

    if payload.get("object") != "whatsapp_business_account":
        return Response(content="Not Found", status_code=status.HTTP_404_NOT_FOUND)

    try:
        procesar_mensaje(payload)
        return Response(content="EVENT_RECEIVED", status_code=status.HTTP_200_OK)
    except Exception as e:
        print(f"💥 Error: {e}")
        return Response(content="Internal Server Error", status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)