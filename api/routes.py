from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import List, Optional

from aplication.use_cases import (
    UserRegister,
    Login,
    ThrowDices,
    ObtainHistory,
    CustomizeDices,
    NameAlreadyExist,
    InvalidCredentials,
    UserNotFound,
    InvalidDices,
)


# ============================================================
# Schemas Pydantic (específicos de FastAPI, NO del dominio)
# ============================================================
# Validan el JSON que llega por HTTP.
# El dominio no los conoce.

class RegisterRequest(BaseModel):
    name: str
    password: str

class LoginRequest(BaseModel):
    name: str
    password: str

class OptionSchema(BaseModel):
    emoji: str
    label: str

class CustomizeRequest(BaseModel):
    activities: List[OptionSchema]
    places: List[OptionSchema]


# ============================================================
# App FastAPI
# ============================================================

app = FastAPI(
    title="The Game",
    description="Lanza los dados y decide tu próxima actividad",
)

# Para leer el token del header Authorization: Bearer <token>
security = HTTPBearer()

# Los repositorios se inyectan desde main.py
repos = {}
services = {}


def get_user_id(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    """
    Dependencia de FastAPI que extrae el usuario_id del token.
    Se ejecuta ANTES de cada ruta protegida.
    """
    token = credentials.credentials
    user_id = services["tokens"].validate(token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Token inválido o expirado")
    return user_id


# ============================================================
# RUTA: Registro
# ============================================================
# POST /api/registro
# Body: { "nombre": "María", "password": "1234" }

@app.post("/api/register")
def register(req: RegisterRequest):
    case = UserRegister(
        user_repo=repos["users"],
        hash_service=services["hash"],
        tokens_service=services["tokens"],
    )
    try:
        return case.create(name=req.name, password=req.password)
    except NameAlreadyExist as e:
        raise HTTPException(status_code=409, detail=str(e))


# ============================================================
# RUTA: Login
# ============================================================
# POST /api/login
# Body: { "nombre": "María", "password": "1234" }

@app.post("/api/login")
def login(req: LoginRequest):
    case = Login(
        users_repo=repos["users"],
        hash_service=services["hash"],
        tokens_service=services["tokens"],
    )
    try:
        return case.login(name=req.name, password=req.password)
    except InvalidCredentials as e:
        raise HTTPException(status_code=401, detail=str(e))


# ============================================================
# RUTA: Lanzar dados (requiere token)
# ============================================================
# POST /api/lanzar
# Header: Authorization: Bearer <token>

@app.post("/api/throw")
def throw(user_id: str = Depends(get_user_id)):
    case = ThrowDices(
        users_repo=repos["users"],
        throw_repo=repos["throws"],
    )
    try:
        return case.throw(user_id=user_id)
    except UserNotFound as e:
        raise HTTPException(status_code=404, detail=str(e))


# ============================================================
# RUTA: Historial (requiere token)
# ============================================================
# GET /api/historial
# Header: Authorization: Bearer <token>

@app.get("/api/history")
def history(user_id: str = Depends(get_user_id)):
    case = ObtainHistory(
        users_repo=repos["users"],
        throws_repo=repos["throws"],
    )
    try:
        return case.history(user_id=user_id)
    except UserNotFound as e:
        raise HTTPException(status_code=404, detail=str(e))


# ============================================================
# RUTA: Personalizar dados (requiere token)
# ============================================================
# GET /api/dices
# Header: Authorization: Bearer <token>

@app.get("/api/dices")
def get_dices(user_id: str = Depends(get_user_id)):
    user = repos["users"].search_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    cfg = user.configuration
    return {
        "activities": [{"emoji": o.emoji, "label": o.label} for o in cfg.dice_activity.options],
        "places":     [{"emoji": o.emoji, "label": o.label} for o in cfg.dice_place.options],
    }


# PUT /api/dices
# Header: Authorization: Bearer <token>
# Body: { "actividades": [...], "lugares": [...] }

@app.put("/api/dices")
def customize_dices(
    req: CustomizeRequest,
    user_id: str = Depends(get_user_id),
):
    case = CustomizeDices(users_repo=repos["users"])
    try:
        return case.customize(
            user_id=user_id,
            activities=[a.model_dump() for a in req.activities],
            places=[l.model_dump() for l in req.places],
        )
    except UserNotFound as e:
        raise HTTPException(status_code=404, detail=str(e))
    except InvalidDices as e:
        raise HTTPException(status_code=400, detail=str(e))
