from fastapi import FastAPI
from app.api.webhook import router

app = FastAPI(title="WhatsApp CRM + Sentiment")
app.include_router(router)