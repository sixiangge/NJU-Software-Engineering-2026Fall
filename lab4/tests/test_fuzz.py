"""Reproducible generative fuzzing of textual money inputs."""

from decimal import Decimal

from hypothesis import given, settings, strategies as st

from secondhand.domain import BusinessError, cents


@settings(max_examples=1000, derandomize=True, deadline=None, database=None)
@given(st.text(max_size=100))
def test_price_parser_has_no_unhandled_exception(value):
    try:
        result = cents(value)
    except BusinessError:
        return
    numerator, denominator = Decimal(value).as_integer_ratio()
    assert result > 0
    assert result * denominator == numerator * 100


@settings(max_examples=300, derandomize=True, deadline=None, database=None)
@given(st.integers(min_value=1, max_value=99999))
def test_long_fraction_is_never_rounded(tail):
    value = "1." + "0" * 28 + str(tail)
    try:
        result = cents(value)
    except BusinessError:
        return
    numerator, denominator = Decimal(value).as_integer_ratio()
    assert result * denominator == numerator * 100
