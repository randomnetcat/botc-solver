from collections.abc import Iterable

from z3 import ExprRef, If


def single_present_value_from(candidates: Iterable[ExprRef], absent: ExprRef) -> ExprRef:
    value = absent

    for candidate in candidates:
        value = If(candidate != absent, candidate, value)

    return value
