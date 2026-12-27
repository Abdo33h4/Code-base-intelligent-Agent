"""Domain errors."""


class ShopError(Exception):
    """Base class for all shop errors."""


class ValidationError(ShopError):
    pass


class AuthenticationError(ShopError):
    pass


class NotFoundError(ShopError):
    pass


class OutOfStockError(ShopError):
    pass


class PaymentError(ShopError):
    pass
