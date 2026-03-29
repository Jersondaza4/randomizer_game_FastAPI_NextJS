import uuid
from typing import List
from domain.models import (
    User,
    Throw,
    DicesConfiguration,
    Dice,
    Option,
)
from domain.ports import (
    UsersRepository,
    ThrowsRepository,
    HashService,
    TokensService,
)


# ============================================================
# Excepciones de aplicación
# ============================================================

class NameAlreadyExist(Exception):
    pass

class InvalidCredentials(Exception):
    pass

class UserNotFound(Exception):
    pass

class InvalidDices(Exception):
    pass


# ============================================================
# CASO DE USO: Registrar Usuario
# ============================================================

class UserRegister:

    def __init__(
        self,
        user_repo: UsersRepository,
        hash_service: HashService,
        tokens_service: TokensService,
    ):
        self.user_repo = user_repo
        self.hash_service = hash_service
        self.tokens_service = tokens_service

    def create(self, name: str, password: str) -> dict:
        # 1. Verificar que el nombre no esté tomado
        exist = self.user_repo.search_by_name(name)
        if exist:
            raise NameAlreadyExist(f"El nombre '{name}' ya está en uso")

        # 2. Hashear la contraseña (a través del puerto, no sabemos si es bcrypt)
        password_hash = self.hash_service.hashear(password)

        # 3. Crear el usuario con dados por defecto
        user = User(
            id=str(uuid.uuid4()),
            name=name,
            password_hash=password_hash,
        )

        # 4. Guardar (a través del puerto, no sabemos si es SQLite)
        self.user_repo.save(user)

        # 5. Generar token de sesión
        token = self.tokens_service.generate(user.id)

        return {
            "user_id": user.id,
            "name": user.name,
            "token": token,
        }


# ============================================================
# CASO DE USO: Iniciar Sesión
# ============================================================

class Login:

    def __init__(
        self,
        users_repo: UsersRepository,
        hash_service: HashService,
        tokens_service: TokensService,
    ):
        self.users_repo = users_repo
        self.hash_service = hash_service
        self.tokens_service = tokens_service

    def login(self, name: str, password: str) -> dict:
        # 1. Buscar usuario
        user = self.users_repo.search_by_name(name)
        if not user:
            raise InvalidCredentials("Nombre o contraseña incorrectos")

        # 2. Verificar contraseña (a través del puerto)
        if not self.hash_service.verify(password, user.password_hash):
            raise InvalidCredentials("Nombre o contraseña incorrectos")

        # 3. Generar token
        token = self.tokens_service.generate(user.id)

        return {
            "user_id": user.id,
            "name": user.name,
            "token": token,
        }


# ============================================================
# CASO DE USO: Lanzar Dados
# ============================================================

class ThrowDices:

    def __init__(
        self,
        users_repo: UsersRepository,
        throw_repo: ThrowsRepository,
    ):
        self.users_repo = users_repo
        self.throw_repo = throw_repo

    def throw(self, user_id: str) -> dict:
        # 1. Buscar usuario
        user = self.users_repo.search_by_id(user_id)
        if not user:
            raise UserNotFound(f"Usuario {user_id} no existe")

        # 2. Lanzar dados (lógica de DOMINIO)
        result = user.configuration.throw()

        # 3. Crear tirada
        throw = Throw(
            id=str(uuid.uuid4()),
            user_id=user_id,
            result=result,
        )

        # 4. Guardar (a través del puerto)
        self.throw_repo.save(throw)

        return {
            "throw_id": throw.id,
            "activity": {"emoji": result.activity.emoji, "label": result.activity.label},
            "place": {"emoji": result.place.emoji, "label": result.place.label},
            "decision": result.decision,
        }


# ============================================================
# CASO DE USO: Obtener Historial
# ============================================================

class ObtainHistory:

    def __init__(
        self,
        users_repo: UsersRepository,
        throws_repo: ThrowsRepository,
    ):
        self.users_repo = users_repo
        self.throws_repo = throws_repo

    def history(self, user_id: str) -> dict:
        user = self.users_repo.search_by_id(user_id)
        if not user:
            raise UserNotFound(f"Usuario {user_id} no existe")

        throws = self.throws_repo.list_by_user(user_id)

        return {
            "user": user.name,
            "history": [
                {
                    "id": t.id,
                    "activity": {"emoji": t.result.activity.emoji, "label": t.result.activity.label},
                    "place": {"emoji": t.result.place.emoji, "label": t.result.place.label},
                    "decision": t.result.decision,
                    "date": t.date.isoformat(),
                }
                for t in throws
            ],
        }


# ============================================================
# CASO DE USO: Personalizar Dados
# ============================================================

class CustomizeDices:

    def __init__(self, users_repo: UsersRepository):
        self.users_repo = users_repo

    def customize(
        self,
        user_id: str,
        activities: List[dict],
        places: List[dict],
    ) -> dict:
        user = self.users_repo.search_by_id(user_id)
        if not user:
            raise UserNotFound(f"Usuario {user_id} no existe")

        # Validar que sean exactamente 6 cada uno
        if len(activities) != 6 or len(places) != 6:
            raise InvalidDices("Cada dado debe tener exactamente 6 opciones")

        # Crear nueva configuración (lógica de dominio)
        new_config = DicesConfiguration(
            dice_activity=Dice(
                "Activity",
                [Option(a["emoji"], a["label"]) for a in activities],
            ),
            dice_place=Dice(
                "Place",
                [Option(l["emoji"], l["label"]) for l in places],
            ),
        )

        user.configuration = new_config
        self.users_repo.save(user)

        return {"mensaje": "Dados actualizados correctamente"}
    