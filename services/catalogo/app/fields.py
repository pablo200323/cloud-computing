from typing import Annotated

from pydantic import StringConstraints

# PostgreSQL can't store the null character
Text = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, pattern=r"^[^\x00]*$"
    ),
]
