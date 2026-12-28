import pytest

from app.logic.notices import write_message


@pytest.mark.parametrize(
    "event_type, message",
    [
        (
            "inscripcion.confirmada",
            "Tu inscripción en «Vela» está confirmada",
        ),
        (
            "retencion.caducada",
            "Tu reserva en «Vela» ha caducado y la plaza ha quedado libre",
        ),
    ],
)
def test_each_event_has_its_own_message(event_type, message):
    assert write_message(event_type, "Vela") == message
