import pytest
from app.priority import calculate_priority


@pytest.mark.parametrize("impact,urgency,expected", [
    ("alto", "baja", "media"),
    ("alto", "media", "alta"),
    ("alto", "alta", "critica"),
    ("medio", "baja", "baja"),
    ("medio", "media", "media"),
    ("medio", "alta", "alta"),
    ("bajo", "baja", "baja"),
    ("bajo", "media", "baja"),
    ("bajo", "alta", "media"),
    ("desconocido", "alta", "pendiente_informacion"),
    ("alto", "desconocido", "pendiente_informacion"),
    ("desconocido", "desconocido", "pendiente_informacion"),
])
def test_matrix(impact, urgency, expected):
    assert calculate_priority(impact, urgency) == expected


def test_invalid_combination_returns_pendiente():
    assert calculate_priority("invalido", "alta") == "pendiente_informacion"


def test_case_insensitive():
    assert calculate_priority("ALTO", "BAJA") == "media"
