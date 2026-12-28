from datetime import UTC, datetime

import pytest

from app.logic.holds import find_closed_reason

OPENS = datetime(2027, 2, 1, 10, tzinfo=UTC)
CLOSES = datetime(2027, 2, 9, 10, tzinfo=UTC)


@pytest.mark.parametrize(
    "now, reason",
    [
        (
            datetime(2027, 2, 1, 9, 59, tzinfo=UTC),
            "Las inscripciones todavía no se han abierto",
        ),
        (OPENS, None),
        (datetime(2027, 2, 9, 9, 59, tzinfo=UTC), None),
        (CLOSES, "Las inscripciones ya se han cerrado"),
    ],
)
def test_registration_is_open_from_opening_until_closing(now, reason):
    assert find_closed_reason(OPENS, CLOSES, now) == reason
