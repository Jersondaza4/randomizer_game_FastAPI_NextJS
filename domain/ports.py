from abc import ABC, abstractmethod
from typing import Optional, List
from domain.models import User, Throw


# ============================================================
# PUERTO: Repositorio de Usuarios
# ============================================================
# "Necesito guardar y buscar usuarios"
# ¿En SQLite? ¿PostgreSQL? ¿Un archivo? No me importa.

class UsersRepository(ABC):

    @abstractmethod
    def save(self, user: User) -> None:
        pass

    @abstractmethod
    def search_by_id(self, user_id: str) -> Optional[User]:
        pass

    @abstractmethod
    def search_by_name(self, name: str) -> Optional[User]:
        """Necesario para el login: buscar por nombre de usuario."""
        pass


# ============================================================
# PUERTO: Repositorio de Tiradas
# ============================================================
# "Necesito guardar tiradas y consultar el historial"

class ThrowsRepository(ABC):

    @abstractmethod
    def save(self, throw: Throw) -> None:
        pass

    @abstractmethod
    def list_by_user(self, user_id: str, limit: int = 20) -> List[Throw]:
        pass


# ============================================================
# PUERTO: Servicio de Hash de Passwords
# ============================================================
# El dominio sabe que necesita hashear y verificar contraseñas,
# pero NO sabe si es bcrypt, argon2, scrypt, o lo que sea.
# Ese detalle lo decide la infraestructura.

class HashService(ABC):

    @abstractmethod
    def hashear(self, password: str) -> str:
        """Convierte "mi_password" en "$2b$12$xYz..." """
        pass

    @abstractmethod
    def verify(self, password: str, hash: str) -> bool:
        """Compara una contraseña con su hash. True si coinciden."""
        pass


# ============================================================
# PUERTO: Servicio de Tokens (JWT)
# ============================================================
# "Necesito generar y validar tokens de sesión"
# ¿JWT? ¿Otro sistema? Al dominio le da igual.

class TokensService(ABC):

    @abstractmethod
    def generate(self, user_id: str) -> str:
        """Crea un token para el usuario."""
        pass

    @abstractmethod
    def validate(self, token: str) -> Optional[str]:
        """Valida un token y devuelve el usuario_id. None si es inválido."""
        pass