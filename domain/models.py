import random
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


# ============================================================
# MODELO: Opcion
# ============================================================
# Una cara del dado. Tiene un emoji y una etiqueta.

@dataclass
class Option:
    emoji: str
    label: str

    def __str__(self):
        return f"{self.emoji} {self.label}"


# ============================================================
# OPCIONES POR DEFECTO
# ============================================================
# Esto es configuración de dominio, no de infraestructura.
# Son las reglas del juego: "estos son los dados iniciales".

DEFAULT_ACTIVITIES = [
    Option("🍕", "Comer"),
    Option("🎬", "Película"),
    Option("🎮", "Videojuegos"),
    Option("🎵", "Música"),
    Option("📚", "Leer"),
    Option("🏃", "Ejercicio"),
]

DEFAULT_PLACES = [
    Option("🏠", "En casa"),
    Option("🌳", "Al aire libre"),
    Option("👫", "Con amigos"),
    Option("☕", "En un café"),
    Option("🛋️", "En el sofá"),
    Option("🌃", "En la ciudad"),
]


# ============================================================
# MODELO: Dado
# ============================================================
# Un dado tiene 6 opciones y sabe lanzarse.
# No son números, son opciones con emoji.

@dataclass
class Dice:
    name: str
    options: List[Option]

    def __post_init__(self):
        if len(self.options) != 6:
            raise ValueError(f"Un dado debe tener exactamente 6 opciones, tiene {len(self.options)}")

    def throw(self) -> Option:
        """Elige una opción al azar. Eso es todo lo que sabe hacer."""
        return random.choice(self.options)


# ============================================================
# MODELO: Resultado
# ============================================================
# La combinación de ambos dados. Esto es lo que el juego
# "decide" por ti: una actividad + un lugar.

@dataclass
class Result:
    activity: Option
    place: Option

    @property
    def decision(self) -> str:
        """La frase que describe la combinación."""
        return f"{self.activity} + {self.place}"


# ============================================================
# MODELO: Tirada
# ============================================================
# Una tirada guardada con su fecha e ID. Es el "historial".

@dataclass
class Throw:
    id: str
    user_id: str
    result: Result
    date: datetime = field(default_factory=datetime.now)


# ============================================================
# MODELO: ConfiguracionDados
# ============================================================
# Los dos dados de un usuario. Puede personalizarlos.

@dataclass
class DicesConfiguration:
    dice_activity: Dice
    dice_place: Dice

    def throw(self) -> Result:
        """Lanza ambos dados y devuelve la combinación."""
        return Result(
            activity=self.dice_activity.throw(),
            place=self.dice_place.throw(),
        )

    @staticmethod
    def by_default() -> "DicesConfiguration":
        """Crea la configuración con los dados por defecto."""
        return DicesConfiguration(
            dice_activity=Dice("Activity", list(DEFAULT_ACTIVITIES)),
            dice_place=Dice("Place", list(DEFAULT_PLACES)),
        )


# ============================================================
# MODELO: Usuario
# ============================================================
# El usuario tiene nombre, password hash, y su config de dados.
# IMPORTANTE: aquí se guarda el HASH, no la contraseña real.
# Pero el modelo NO sabe cómo hacer hash. Eso es infraestructura.

@dataclass
class User:
    id: str
    name: str
    password_hash: str
    configuration: DicesConfiguration = field(default_factory=DicesConfiguration.by_default)
    register_date: datetime = field(default_factory=datetime.now)