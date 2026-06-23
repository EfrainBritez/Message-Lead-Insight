from psycopg_pool import ConnectionPool
from app.config import DATABASE_URL

# Pool: evita abrir/cerrar conexión en cada request
pool = ConnectionPool(DATABASE_URL, min_size=1, max_size=5)