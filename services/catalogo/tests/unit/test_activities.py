from datetime import UTC, datetime

import pytest

from app.logic.activities import can_be_published, find_date_problems

VALID_DATES = {
    "start": datetime(2027, 2, 10, 18, tzinfo=UTC),
    "end": datetime(2027, 2, 10, 20, tzinfo=UTC),
    "registration_opens": datetime(2027, 2, 1, 10, tzinfo=UTC),
    "registration_closes": datetime(2027, 2, 9, 23, tzinfo=UTC),
    "now": datetime(2027, 1, 15, tzinfo=UTC),
}


def test_accepts_coherent_dates():
    assert find_date_problems(**VALID_DATES) == []


def test_registration_can_close_when_the_activity_starts():
    dates = VALID_DATES | {"registration_closes": VALID_DATES["start"]}

    assert find_date_problems(**dates) == []


@pytest.mark.parametrize(
    "changes, problem",
    [
        (
            {"now": VALID_DATES["start"]},
            "inicio: debe estar en el futuro",
        ),
        (
            {"end": VALID_DATES["start"]},
            "fin: debe ser posterior a inicio",
        ),
        (
            {"registration_opens": VALID_DATES["registration_closes"]},
            "cierre_inscripcion: debe ser posterior a apertura_inscripcion",
        ),
        (
            {"registration_closes": VALID_DATES["end"]},
            "cierre_inscripcion: no puede ser posterior a inicio",
        ),
    ],
)
def test_explains_each_problem(changes, problem):
    assert find_date_problems(**VALID_DATES | changes) == [problem]


@pytest.mark.parametrize(
    "status, now, expected",
    [
        ("BORRADOR", VALID_DATES["now"], True),
        ("PUBLICADA", VALID_DATES["now"], False),
        ("CANCELADA", VALID_DATES["now"], False),
        ("BORRADOR", VALID_DATES["start"], False),
    ],
)
def test_only_future_drafts_can_be_published(status, now, expected):
    assert can_be_published(status, VALID_DATES["start"], now) is expected
