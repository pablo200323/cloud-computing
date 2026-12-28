MESSAGES = {
    "inscripcion.confirmada": "Tu inscripción en «{title}» está confirmada",
    "retencion.caducada": (
        "Tu reserva en «{title}» ha caducado y la plaza ha quedado libre"
    ),
}


def write_message(event_type: str, title: str) -> str:
    return MESSAGES[event_type].format(title=title)
