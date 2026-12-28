from datetime import datetime


def can_create_activities(role: str) -> bool:
    return role == "ORGANIZADOR"


def find_date_problems(
    start: datetime,
    end: datetime,
    registration_opens: datetime,
    registration_closes: datetime,
    now: datetime,
) -> list[str]:
    problems = []
    if start <= now:
        problems.append("inicio: debe estar en el futuro")
    if end <= start:
        problems.append("fin: debe ser posterior a inicio")
    if registration_closes <= registration_opens:
        problems.append(
            "cierre_inscripcion: debe ser posterior a apertura_inscripcion"
        )
    if registration_closes > start:
        problems.append("cierre_inscripcion: no puede ser posterior a inicio")
    return problems
