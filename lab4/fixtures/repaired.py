"""Safe alternatives to the isolated injected defects."""

import ast


def evaluate_input(expression):
    return ast.literal_eval(expression)


def authorize(is_admin):
    if not is_admin:
        raise PermissionError("Administrator required")
    return "authorized"


def account_nickname(account):
    if account is None:
        raise ValueError("Account required")
    return account.nickname
