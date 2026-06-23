#!/bin/bash
# start.sh

echo "🚀 Levantando uvicorn..."
uvicorn app.main:app --reload --port 8000 &
UVICORN_PID=$!

echo "🌐 Levantando ngrok..."
ngrok http 8000 &
NGROK_PID=$!

echo "✅ Ambos corriendo. Ctrl+C para detener todo."

# Al presionar Ctrl+C, mata ambos procesos
trap "kill $UVICORN_PID $NGROK_PID; echo '🛑 Detenidos.'" SIGINT
wait