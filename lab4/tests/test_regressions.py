"""Boundary regressions discovered during lab 4 analysis."""

import io
from contextlib import redirect_stdout
from unittest.mock import patch

import pytest

from secondhand.application import Application
from secondhand.cli import Client, shell
from secondhand.database import Database
from secondhand.domain import (
    BusinessError,
    cents,
    date_range,
    page_offset,
    password,
    username,
)


@pytest.mark.parametrize(
    "value", ["1e-999999999999999999", "1.00000000000000000000000000001"]
)
def test_price_must_never_round_or_underflow(value):
    with pytest.raises(BusinessError):
        cents(value)


@pytest.mark.parametrize("value", [True, 2**63, 0, -1, "1", None])
def test_invalid_page_is_business_error(value):
    with pytest.raises(BusinessError):
        page_offset(value)


def test_malformed_shell_quote_keeps_session_alive(tmp_path):
    app = Application(Database(tmp_path / "test.db"))
    with (
        patch(
            "secondhand.cli.input", side_effect=['browse --keyword "', "help", "exit"]
        ),
        patch("secondhand.cli.MaintenanceWorker"),
        redirect_stdout(io.StringIO()) as output,
    ):
        shell(Client(app), app.db.path)
    assert "命令格式错误" in output.getvalue()


@pytest.mark.parametrize(
    "value,expected", [("0.01", 1), ("99.50", 9950), ("1e2", 10000)]
)
def test_valid_prices(value, expected):
    assert cents(value) == expected


@pytest.mark.parametrize("value", ["0", "-1", "NaN", "Infinity", "1.001", "bad"])
def test_invalid_prices(value):
    with pytest.raises(BusinessError):
        cents(value)


def test_account_and_date_boundaries():
    assert username(" AbC ") == "abc"
    assert password("Valid123") == "Valid123"
    with pytest.raises(BusinessError):
        password("short")
    first, last = date_range("2026-12-04", "2026-12-04")
    assert last - first == 86400
