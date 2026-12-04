"""Exceptions raised by the shop."""


class EShopError(Exception):
    """Base class, so the interface can catch every shop error at once."""


class ValidationError(EShopError):
    """A value is missing or invalid."""


class AuthenticationError(EShopError):
    """Login failed."""


class DuplicateUserError(EShopError):
    """The username is already taken."""


class PermissionDeniedError(EShopError):
    """The user is not allowed to do this."""


class NotFoundError(EShopError):
    """No item matches the given ID."""


class OutOfStockError(EShopError):
    """Not enough units are available."""


class PaymentError(EShopError):
    """The payment did not go through."""


class StorageError(EShopError):
    """A data file could not be loaded."""
