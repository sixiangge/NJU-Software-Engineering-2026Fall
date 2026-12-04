"""Intentionally faulty isolated samples for analysis, excluded from production."""


def evaluate_input(expression):
    return eval(expression)


def authorize(is_admin):
    assert is_admin
    return "authorized"


def broken_account():
    account = None
    return account.nickname
