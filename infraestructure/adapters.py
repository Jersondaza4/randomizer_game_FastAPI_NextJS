import sqlite3
import json
import bcrypt
import jwt
from datetime import datetime, timedelta
from typing import Optional, List

from domain.models import (
    User,
    Throw,
    Result,
    Option,
    Dice,
    DicesConfiguration,
)
from domain.ports import (
    UsersRepository,
    ThrowsRepository,
    HashService,
    TokensService,
)


# ============================================================
# ADAPTADOR: Hash con bcrypt
# ============================================================
# Implementa el puerto ServicioHash.
# El caso de uso llama servicio_hash.hashear("1234")
# y este adaptador usa bcrypt por debajo.

class HashBcryptService(HashService):

    def hashear(self, password: str) -> str:
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode(), salt).decode()

    def verify(self, password: str, hash: str) -> bool:
        return bcrypt.checkpw(password.encode(), hash.encode())


# ============================================================
# ADAPTADOR: Tokens con JWT
# ============================================================
# Implementa el puerto ServicioTokens.

class TokensJWTService(TokensService):

    def __init__(self, secret: str, expiration_hours: int = 24):
        self.secret = secret
        self.expiration_hours = expiration_hours

    def generate(self, user_id: str) -> str:
        payload = {
            "user_id": user_id,
            "exp": datetime.utcnow() + timedelta(hours=self.expiration_hours),
        }
        return jwt.encode(payload, self.secret, algorithm="HS256")

    def validate(self, token: str) -> Optional[str]:
        try:
            payload = jwt.decode(token, self.secret, algorithms=["HS256"])
            return payload["user_id"]
        except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
            return None


# ============================================================
# ADAPTADOR: Repositorio de Usuarios con SQLite
# ============================================================
# Implementa el puerto RepositorioUsuarios.
# Traduce: fila SQL ↔ objeto Usuario del dominio.
#
# La configuración de dados se guarda como JSON en una columna.
# Eso es un detalle de ESTE adaptador. Si usaras MongoDB,
# lo guardarías como documento anidado. El dominio no se entera.

class UsersSQLiteRepository(UsersRepository):

    def __init__(self, conection: sqlite3.Connection):
        self.conection = conection
        self._create_table()

    def _create_table(self):
        self.conection.execute("""
            CREATE TABLE IF NOT EXISTS user (
                id TEXT PRIMARY KEY,
                name TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                configuration TEXT NOT NULL,
                register_date TEXT NOT NULL
            )
        """)
        self.conection.commit()

    def _config_a_json(self, config: DicesConfiguration) -> str:
        """Convierte la configuración de dados a JSON para guardarlo."""
        return json.dumps({
            "activities": [
                {"emoji": o.emoji, "label": o.label}
                for o in config.dice_activity.options
            ],
            "places": [
                {"emoji": o.emoji, "label": o.label}
                for o in config.dice_place.options
            ],
        })

    def _json_a_config(self, text: str) -> DicesConfiguration:
        """Convierte el JSON guardado de vuelta a objetos de dominio."""
        data = json.loads(text)
        return DicesConfiguration(
            dice_activity=Dice(
                "Activity",
                [Option(a["emoji"], a["label"]) for a in data["activities"]],
            ),
            dice_place=Dice(
                "Place",
                [Option(l["emoji"], l["label"]) for l in data["places"]],
            ),
        )

    def save(self, user: User) -> None:
        self.conection.execute("""
            INSERT INTO user (id, name, password_hash, configuration, register_date)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name = excluded.name,
                password_hash = excluded.password_hash,
                configuration = excluded.configuration
        """, (
            user.id,
            user.name,
            user.password_hash,
            self._config_a_json(user.configuration),
            user.register_date.isoformat(),
        ))
        self.conection.commit()

    def search_by_id(self, user_id: str) -> Optional[User]:
        cursor = self.conection.execute(
            "SELECT id, name, password_hash, configuration, register_date FROM user WHERE id = ?",
            (user_id,)
        )
        row = cursor.fetchone()
        if not row:
            return None

        return User(
            id=row[0],
            name=row[1],
            password_hash=row[2],
            configuration=self._json_a_config(row[3]),
            register_date=datetime.fromisoformat(row[4]),
        )

    def search_by_name(self, name: str) -> Optional[User]:
        cursor = self.conection.execute(
            "SELECT id, name, password_hash, configuration, register_date FROM user WHERE name = ?",
            (name,)
        )
        row = cursor.fetchone()
        if not row:
            return None

        return User(
            id=row[0],
            name=row[1],
            password_hash=row[2],
            configuration=self._json_a_config(row[3]),
            register_date=datetime.fromisoformat(row[4]),
        )


# ============================================================
# ADAPTADOR: Repositorio de Tiradas con SQLite
# ============================================================

class ThrowsSQLiteRepository(ThrowsRepository):

    def __init__(self, conection: sqlite3.Connection):
        self.conection = conection
        self._create_table()

    def _create_table(self):
        self.conection.execute("""
            CREATE TABLE IF NOT EXISTS throw (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                activity_emoji TEXT NOT NULL,
                activity_label TEXT NOT NULL,
                place_emoji TEXT NOT NULL,
                place_label TEXT NOT NULL,
                date TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES user(id)
            )
        """)
        self.conection.commit()

    def save(self, throw: Throw) -> None:
        self.conection.execute("""
            INSERT INTO throw (id, user_id, activity_emoji, activity_label,
                                 place_emoji, place_label, date)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            throw.id,
            throw.user_id,
            throw.result.activity.emoji,
            throw.result.activity.label,
            throw.result.place.emoji,
            throw.result.place.label,
            throw.date.isoformat(),
        ))
        self.conection.commit()

    def list_by_user(self, user_id: str, limit: int = 20) -> List[Throw]:
        cursor = self.conection.execute("""
            SELECT id, user_id, activity_emoji, activity_label,
                   place_emoji, place_label, date
            FROM throw
            WHERE user_id = ?
            ORDER BY date DESC
            LIMIT ?
        """, (user_id, limit))

        throws = []
        for row in cursor.fetchall():
            throw = Throw(
                id=row[0],
                user_id=row[1],
                result=Result(
                    activity=Option(row[2], row[3]),
                    place=Option(row[4], row[5]),
                ),
                date=datetime.fromisoformat(row[6]),
            )
            throws.append(throw)

        return throws


# ============================================================
# ADAPTADORES EN MEMORIA (para tests)
# ============================================================
# Mismos puertos, cero dependencias. Solo dicts de Python.

class UsersRepositoryInMemory(UsersRepository):

    def __init__(self):
        self.users: dict[str, User] = {}

    def save(self, user: User) -> None:
        self.users[user.id] = user

    def search_by_id(self, user_id: str) -> Optional[User]:
        return self.users.get(user_id)

    def search_by_name(self, name: str) -> Optional[User]:
        for u in self.users.values():
            if u.name == name:
                return u
        return None


class ThrowsRepositoryInMemory(ThrowsRepository):

    def __init__(self):
        self.throws: list[Throw] = []

    def save(self, throw: Throw) -> None:
        self.throws.append(throw)

    def list_by_user(self, user_id: str, limit: int = 20) -> List[Throw]:
        del_user = [t for t in self.throws if t.user_id == user_id]
        return sorted(del_user, key=lambda t: t.date, reverse=True)[:limit]


class HashFakeService(HashService):
    """Para tests: no hashea nada, guarda el password tal cual."""

    def hashear(self, password: str) -> str:
        return f"fake_hash_{password}"

    def verify(self, password: str, hash: str) -> bool:
        return hash == f"fake_hash_{password}"


class TokensFakeService(TokensService):
    """Para tests: el token es simplemente el usuario_id."""

    def generate(self, user_id: str) -> str:
        return f"fake_token_{user_id}"

    def validate(self, token: str) -> Optional[str]:
        if token.startswith("fake_token_"):
            return token.replace("fake_token_", "")
        return None
