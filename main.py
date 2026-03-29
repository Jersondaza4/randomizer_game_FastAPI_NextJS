import sqlite3
from pathlib import Path
import uvicorn

from api.routes import app, repos, services
from infraestructure.adapters import (
    UsersSQLiteRepository,
    ThrowsSQLiteRepository,
    HashBcryptService,
    TokensJWTService,
)
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse


# ============================================================
# 1. Conexión a SQLite
# ============================================================
conection = sqlite3.Connection("the_game.db", check_same_thread=False)

# ============================================================
# 2. Conectar adaptadores a puertos
# ============================================================
# Aquí decides qué implementación usar.
# Si quisieras PostgreSQL, cambias estas líneas y ya.

repos["users"] = UsersSQLiteRepository(conection)
repos["throws"] = ThrowsSQLiteRepository(conection)
services["hash"] = HashBcryptService()
services["tokens"] = TokensJWTService(secret="tu_clave_secreta_cambiar_en_produccion")

# ============================================================
# 3. Servir el frontend
# ============================================================
frontend_dir = Path(__file__).parent / "frontend"

app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

@app.get("/")
def index():
    return FileResponse(frontend_dir / "index.html")

@app.get("/manifest.json")
def manifest():
    return FileResponse(frontend_dir / "manifest.json")

@app.get("/sw.js")
def service_worker():
    return FileResponse(frontend_dir / "sw.js")

# ============================================================
# 4. Arrancar
# ============================================================
if __name__ == "__main__":
    print("🎲 The Game - http://localhost:8000")
    print("📄 Docs - http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000)