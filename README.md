# WhatsApp Lead Insight

Una aplicación backend desarrollada con **FastAPI** que integra la API de WhatsApp Business con **Supabase (PostgreSQL)** para recibir, procesar y almacenar conversaciones de leads de forma segura en la nube.

---

## 📋 Características Principales

- ✅ **Webhook de WhatsApp Business API**: Recibe mensajes en tiempo real desde WhatsApp
- 💾 **Persistencia en Supabase**: Almacena clientes y conversaciones en PostgreSQL
- 🔐 **Autenticación segura**: Verificación de token para webhooks
- 📊 **Gestión de Leads**: Registro automático de clientes y su historial de mensajes
- 🔄 **Upsert inteligente**: Actualiza información del cliente si ya existe
- 📦 **Payload Raw**: Almacena el payload completo de Meta en JSONB para análisis futuro
- ⚡ **Manejo de errores robusto**: Captura y registra excepciones de base de datos

---

## 🛠️ Requisitos Previos

Antes de comenzar, asegúrate de tener:

- **Python 3.8+** instalado
- **Cuenta de WhatsApp Business** configurada
- **Base de datos Supabase** creada y activa
- **Credenciales de Meta** (token de acceso y webhook)
- **Ngrok** o similar para exponer el servidor localmente (desarrollo)

---

## 📦 Instalación

### 1. Clonar el repositorio
```bash
git clone https://github.com/EfrainBritiz/Message-Lead-Insight.git
cd "WhatsApp Lead Insight"
```

### 2. Crear un entorno virtual
```bash
python -m venv venv
```

### 3. Activar el entorno virtual

**En Windows:**
```bash
venv\Scripts\activate
```

**En macOS/Linux:**
```bash
source venv/bin/activate
```

### 4. Instalar dependencias
```bash
pip install -r requirements.txt
```

Las dependencias principales son:
- `fastapi` - Framework web
- `uvicorn` - Servidor ASGI
- `python-dotenv` - Gestión de variables de entorno
- `psycopg` - Driver PostgreSQL

---

## ⚙️ Configuración

### 1. Crear archivo `.env`

En la raíz del proyecto, crea un archivo `.env` con las siguientes variables:

```env
# Autenticación del Webhook
TOKEN_VERIFICACION=MiTokenSeguroXYZ123_Cambiar

# Conexión a Supabase
DATABASE_URL=postgresql://usuario:contraseña@host.supabase.co:5432/nombre_bd?sslmode=require
```

**Obtener `DATABASE_URL`:**
1. Ve a tu proyecto en [Supabase](https://supabase.com)
2. Dirígete a **Settings > Database**
3. Copia la URI de conexión bajo "Connection String"

### 2. Crear tablas en Supabase

Ejecuta estas queries en el SQL Editor de Supabase:

```sql
-- Tabla de clientes
CREATE TABLE IF NOT EXISTS clientes (
    id BIGSERIAL PRIMARY KEY,
    telefono VARCHAR(20) UNIQUE NOT NULL,
    nombre_whatsapp VARCHAR(255),
    fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de mensajes analizados
CREATE TABLE IF NOT EXISTS mensajes_analizados (
    id BIGSERIAL PRIMARY KEY,
    id_meta_msg VARCHAR(255) UNIQUE NOT NULL,
    telefono_remitente VARCHAR(20) NOT NULL,
    texto_original TEXT,
    timestamp_unix BIGINT,
    payload_raw JSONB,
    fecha_recepcion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (telefono_remitente) REFERENCES clientes(telefono) ON DELETE CASCADE
);

-- Crear índices para mejor rendimiento
CREATE INDEX idx_clientes_telefono ON clientes(telefono);
CREATE INDEX idx_mensajes_telefono ON mensajes_analizados(telefono_remitente);
CREATE INDEX idx_mensajes_timestamp ON mensajes_analizados(timestamp_unix);
```

---

## 🚀 Ejecución

### 1. Iniciar el servidor FastAPI

```bash
uvicorn backend_whatsapp:app --reload --host 0.0.0.0 --port 8000
```

El servidor estará disponible en: `http://localhost:8000`

### 2. Exponer el servidor (para desarrollo)

En otra terminal, usa **ngrok** para exponer tu servidor:

```bash
ngrok http 8000
```

Copiarás la URL generada (ej: `https://abc123.ngrok.io`)

### 3. Configurar Webhook en Meta

1. Ve a [Meta Business Platform](https://developers.facebook.com/)
2. En tu aplicación, ve a **Configuración > Webhooks**
3. Establece:
   - **URL de callback**: `https://tuurl.ngrok.io/webhook`
   - **Token de verificación**: El valor de `TOKEN_VERIFICACION` en tu `.env`
4. Suscribete a eventos de **mensajes**

---

## 📡 Endpoints Disponibles

### GET `/webhook`
Endpoint de verificación de webhook (usado por Meta durante la configuración)

**Parámetros Query:**
- `hub.mode=subscribe`
- `hub.verify_token=TOKEN_VERIFICACION`
- `hub.challenge=CHALLENGE_CODE`

**Respuesta exitosa:** Retorna el challenge (código 200)

---

### POST `/webhook`
Endpoint para recibir mensajes de WhatsApp

**Body esperado:** Payload JSON de Meta con estructura:
```json
{
  "object": "whatsapp_business_account",
  "entry": [{
    "changes": [{
      "value": {
        "contacts": [{"profile": {"name": "Cliente"}, "wa_id": "549123456789"}],
        "messages": [{
          "id": "msg_id",
          "text": {"body": "Mensaje del cliente"},
          "timestamp": 1234567890
        }]
      }
    }]
  }]
}
```

**Respuestas:**
- `200 EVENT_RECEIVED` - Mensaje procesado exitosamente
- `200 NO_MESSAGES_FORMAT` - Payload sin formato de mensajes
- `404 Not Found` - Payload de origen no identificado
- `500 Supabase Database Error` - Error en la base de datos
- `500 Internal Server Error` - Error crítico

---

## 📊 Estructura de Datos

### Tabla `clientes`
Almacena información de los clientes de WhatsApp

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | BIGSERIAL | ID único |
| `telefono` | VARCHAR(20) | Número de WhatsApp (único) |
| `nombre_whatsapp` | VARCHAR(255) | Nombre del perfil de WhatsApp |
| `fecha_creacion` | TIMESTAMP | Fecha de primer contacto |
| `fecha_actualizacion` | TIMESTAMP | Última actualización |

### Tabla `mensajes_analizados`
Almacena los mensajes recibidos

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | BIGSERIAL | ID único |
| `id_meta_msg` | VARCHAR(255) | ID del mensaje de Meta |
| `telefono_remitente` | VARCHAR(20) | Teléfono del remitente |
| `texto_original` | TEXT | Contenido del mensaje |
| `timestamp_unix` | BIGINT | Timestamp del mensaje |
| `payload_raw` | JSONB | Payload completo de Meta |
| `fecha_recepcion` | TIMESTAMP | Fecha de recepción |

---

## 🔍 Monitoreo y Logs

La aplicación imprime mensajes en la consola para seguimiento:

- ✅ `☁️ [SUPABASE]` - Datos persistidos exitosamente
- ❌ `❌ ERROR 404:` - Payload no identificado
- ❌ `❌ ERROR 500:` - Error de base de datos
- 💥 `💥 ERROR 500:` - Error crítico

---

## 🛡️ Seguridad

- 🔐 **Verificación de Token**: Todo webhook debe validar `TOKEN_VERIFICACION`
- 🔒 **Variables de Entorno**: Nunca commits las credenciales a Git
- 📡 **HTTPS en Producción**: Usa certificados SSL válidos
- 🚨 **Rate Limiting**: Considera agregar límites de velocidad en producción

---

## 🔧 Troubleshooting

### Error: "Can't connect to database"
- Verifica que `DATABASE_URL` sea correcto
- Confirma que Supabase está activo
- Revisa las reglas de firewall

### Error: "Webhook verification failed"
- Asegúrate de que `TOKEN_VERIFICACION` coincide en `.env` y Meta
- Verifica que la URL sea accesible desde internet

### Mensajes no se guardan
- Revisa que las tablas existan en Supabase
- Consulta los logs en la consola del servidor
- Verifica la estructura del payload de Meta

---

## 📝 Ejemplo de Uso Completo

1. **Usuario envía mensaje por WhatsApp**
2. **Meta envía webhook a tu servidor**
3. **FastAPI valida el token**
4. **Extrae datos: nombre, teléfono, mensaje**
5. **Inserta/actualiza cliente en Supabase**
6. **Guarda el mensaje en histórico**
7. **Retorna confirmación a Meta**

---

## 🚀 Próximas Mejoras

- [ ] Análisis de sentimiento en mensajes
- [ ] Dashboard de analytics
- [ ] Respuestas automáticas
- [ ] Integración con CRM
- [ ] Sistema de notificaciones
- [ ] Exportación de reportes

---

## 📄 Licencia

Este proyecto está bajo licencia MIT. Consulta `LICENSE` para más detalles.

---

## 👨‍💻 Autor

**Efraín Britez**
- GitHub: [@EfrainBritiz](https://github.com/EfrainBritiz)
- Repositorio: [Message-Lead-Insight](https://github.com/EfrainBritiz/Message-Lead-Insight)

---

## 📞 Soporte

Para reportar bugs o sugerencias, abre un **Issue** en el repositorio o contacta directamente.

**Happy coding! 🎉**
