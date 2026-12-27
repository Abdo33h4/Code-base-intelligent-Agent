class LibraryError(Exception):
    pass


class LoanError(LibraryError):
    pass


class NotificationError(LibraryError):
    pass


class NotFoundError(LibraryError):
    pass
