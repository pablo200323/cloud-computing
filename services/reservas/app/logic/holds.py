from datetime import datetime, timedelta

HOLD_DURATION = timedelta(minutes=10)


def find_closed_reason(
    opens: datetime, closes: datetime, now: datetime
) -> str | None:
    if now < opens:
        return "Las inscripciones todavía no se han abierto"
    if now >= closes:
        return "Las inscripciones ya se han cerrado"
    return None
