from domain.models import Dice, Option, DicesConfiguration, DEFAULT_ACTIVITIES, DEFAULT_PLACES
from infraestructure.adapters import (
    UsersRepositoryInMemory,
    ThrowsRepositoryInMemory,
    HashFakeService,
    TokensFakeService,
)
from aplication.use_cases import (
    UserRegister,
    Login,
    ThrowDices,
    ObtainHistory,
    CustomizeDices,
    NameAlreadyExist,
    InvalidCredentials,
    InvalidDices,
)


# ============================================================
# Tests del DOMINIO
# ============================================================

def test_dice_have_6_options():
    dice = Dice("Test", list(DEFAULT_ACTIVITIES))
    assert len(dice.options) == 6
    print("  ✓ El dado tiene exactamente 6 opciones")


def test_dice_does_not_accept_more_or_less_than_6():
    try:
        Dice("Roto", [Option("😀", "Uno"), Option("😎", "Dos")])
        assert False, "Debería haber fallado"
    except ValueError:
        print("  ✓ Rechaza dado con cantidad incorrecta de opciones")


def test_throw_return_valid_option():
    dice = Dice("Test", list(DEFAULT_ACTIVITIES))
    for _ in range(50):
        option = dice.throw()
        assert option in DEFAULT_ACTIVITIES
    print("  ✓ Lanzar siempre devuelve una opción válida")


def test_configuration_throw_combination():
    config = DicesConfiguration.by_default()
    result = config.throw()
    assert result.activity in DEFAULT_ACTIVITIES
    assert result.place in DEFAULT_PLACES
    assert len(result.decision) > 0
    print(f"  ✓ Combinación: {result.decision}")


# ============================================================
# Tests de CASOS DE USO (adaptadores fake)
# ============================================================

def create_services():
    """Helper: crea todos los adaptadores fake."""
    return {
        "users_repo": UsersRepositoryInMemory(),
        "throws_repo": ThrowsRepositoryInMemory(),
        "hash": HashFakeService(),
        "tokens": TokensFakeService(),
    }


def test_complete_register():
    s = create_services()
    case = UserRegister(s["users_repo"], s["hash"], s["tokens"])

    result = case.create("Camila", "1234")

    assert result["name"] == "Camila"
    assert result["token"].startswith("fake_token_")
    assert s["users_repo"].search_by_name("Camila") is not None
    print("  ✓ Registro funciona sin base de datos ni bcrypt")


def test_name_duplicate():
    s = create_services()
    case = UserRegister(s["users_repo"], s["hash"], s["tokens"])
    case.create("Camila", "1234")

    try:
        case.create("Camila", "5678")
        assert False, "Debería haber fallado"
    except NameAlreadyExist:
        print("  ✓ Rechaza nombre duplicado correctamente")


def test_login_successfull():
    s = create_services()
    UserRegister(s["users_repo"], s["hash"], s["tokens"]).create("Carlos", "secreto")

    case = Login(s["users_repo"], s["hash"], s["tokens"])
    result = case.login("Carlos", "secreto")

    assert result["name"] == "Carlos"
    assert "token" in result
    print("  ✓ Login exitoso devuelve token")


def test_login_password_incorrect():
    s = create_services()
    UserRegister(s["users_repo"], s["hash"], s["tokens"]).create("Carlos", "secreto")

    case = Login(s["users_repo"], s["hash"], s["tokens"])
    try:
        case.login("Carlos", "incorrecta")
        assert False
    except InvalidCredentials:
        print("  ✓ Rechaza contraseña incorrecta")


def test_throw_dices():
    s = create_services()
    reg = UserRegister(s["users_repo"], s["hash"], s["tokens"]).create("Ana", "1234")

    case = ThrowDices(s["users_repo"], s["throws_repo"])
    result = case.throw(reg["user_id"])

    assert "activity" in result
    assert "place" in result
    assert "decision" in result
    print(f"  ✓ Throw: {result['decision']}")


def test_history_save_throws():
    s = create_services()
    reg = UserRegister(s["users_repo"], s["hash"], s["tokens"]).create("Luis", "1234")
    uid = reg["user_id"]

    throw = ThrowDices(s["users_repo"], s["throws_repo"])
    for _ in range(5):
        throw.throw(uid)

    historial = ObtainHistory(s["users_repo"], s["throws_repo"])
    resultado = historial.history(uid)

    assert len(resultado["history"]) == 5
    print(f"  ✓ Historial muestra {len(resultado['history'])} tiradas")


def test_customize_dices():
    s = create_services()
    reg = UserRegister(s["users_repo"], s["hash"], s["tokens"]).create("Pepe", "1234")
    uid = reg["user_id"]

    case = CustomizeDices(s["users_repo"])
    new_activities = [
        {"emoji": "🏊", "label": "Nadar"},
        {"emoji": "🧘", "label": "Yoga"},
        {"emoji": "🎨", "label": "Pintar"},
        {"emoji": "🍳", "label": "Cocinar"},
        {"emoji": "🎤", "label": "Karaoke"},
        {"emoji": "🧩", "label": "Puzzle"},
    ]
    new_places = [
        {"emoji": "🏖️", "label": "En la playa"},
        {"emoji": "🏔️", "label": "En la montaña"},
        {"emoji": "🏠", "label": "En casa"},
        {"emoji": "🎪", "label": "En un parque"},
        {"emoji": "🏛️", "label": "En un museo"},
        {"emoji": "🚗", "label": "En el carro"},
    ]
    case.customize(uid, new_activities, new_places)

    # Verificar que se guardaron
    user = s["users_repo"].search_by_id(uid)
    assert user.configuration.dice_activity.options[0].emoji == "🏊"
    print("  ✓ Dados personalizados correctamente")


def test_customize_with_incorrect_quantity():
    s = create_services()
    reg = UserRegister(s["users_repo"], s["hash"], s["tokens"]).create("Test", "1234")

    case = CustomizeDices(s["users_repo"])
    try:
        case.customize(reg["user_id"], [{"emoji": "😀", "label": "Solo uno"}], [])
        assert False
    except InvalidDices:
        print("  ✓ Rechaza dados con cantidad incorrecta")


# ============================================================
# Ejecutar
# ============================================================
if __name__ == "__main__":
    print("\n🎲 Tests del DOMINIO")
    print("=" * 40)
    test_dice_have_6_options()
    test_dice_does_not_accept_more_or_less_than_6()
    test_throw_return_valid_option()
    test_configuration_throw_combination()

    print("\n🔌 Tests de CASOS DE USO")
    print("=" * 40)
    test_complete_register()
    test_name_duplicate()
    test_login_successfull()
    test_login_password_incorrect()
    test_throw_dices()
    test_history_save_throws()
    test_customize_dices()
    test_customize_with_incorrect_quantity()

    print("\n✅ ¡Todo pasó! Sin FastAPI. Sin SQLite. Sin bcrypt.\n")
