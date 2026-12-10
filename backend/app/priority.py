MATRIX: dict[tuple[str, str], str] = {
    ("alto", "baja"): "media",
    ("alto", "media"): "alta",
    ("alto", "alta"): "critica",
    ("medio", "baja"): "baja",
    ("medio", "media"): "media",
    ("medio", "alta"): "alta",
    ("bajo", "baja"): "baja",
    ("bajo", "media"): "baja",
    ("bajo", "alta"): "media",
}


def calculate_priority(impact: str, urgency: str) -> str:
    if impact == "desconocido" or urgency == "desconocido":
        return "pendiente_informacion"
    return MATRIX.get((impact.lower(), urgency.lower()), "pendiente_informacion")
