# src/ebcom/domain/exceptions.py


class InsufficientFundsError(Exception):
    pass


class IdempotencyConflictError(Exception):
    pass


class NotFound(Exception):
    pass


class AuthorizationError(Exception):
    pass


class IncorrectValueError(Exception):
    pass
