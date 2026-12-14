class FinancialException(Exception):
    """Base exception for Financial domain."""
    pass


class CashError(FinancialException):
    """Base error for the Cash domain."""
    pass


class CashValidationError(CashError):
    """Validation error for a Cash record."""
    pass


class NewReleaseError(FinancialException):
    """Base error for the NewRelease domain."""
    pass


class NewReleaseValidationError(NewReleaseError):
    """Validation error for a NewRelease record."""
    pass


class NewReleaseTransitionError(NewReleaseError):
    """Invalid status transition for a NewRelease record."""
    pass


class CollectionError(FinancialException):
    """Base error for the Collection domain."""
    pass


class CollectionValidationError(CollectionError):
    """Validation error for a Collection record or its operations."""
    pass


class CollectionTransitionError(CollectionError):
    """Invalid status transition for a Collection record."""
    pass


class AccountsPayableError(FinancialException):
    """Base error for the AccountsPayable domain."""
    pass


class AccountsPayableValidationError(AccountsPayableError):
    """Validation error for an AccountsPayable record or its operations."""
    pass


class AccountsPayableTransitionError(AccountsPayableError):
    """Invalid status transition for an AccountsPayable record."""
    pass


class AccountsReceivableError(FinancialException):
    """Base error for the AccountsReceivable domain."""
    pass


class AccountsReceivableValidationError(AccountsReceivableError):
    """Validation error for an AccountsReceivable record or its operations."""
    pass


class AccountsReceivableTransitionError(AccountsReceivableError):
    """Invalid status transition for an AccountsReceivable record."""
    pass
