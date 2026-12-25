from decimal import Decimal


class BaseException(Exception):
    '''base exception'''

class WalletNotFoundException(BaseException):
    def __init__(self, wallet: str | int):
        super().__init__(f"Wallet '{wallet}' not found")

class WalletAlreadyExistsException(BaseException):
    def __init__(self, name: str):
        super().__init__(f"Wallet '{name}' already exists")

class InsufficientFundsException(BaseException):
    def __init__(self, available_balance: Decimal):
        super().__init__(f"Insufficient funds. Available: {available_balance}")

class UserAlreadyExistsException(BaseException):
    def __init__(self, login: str):
        super().__init__(f"User '{login}' already exists")

class ExchangeRateUnavailableException(BaseException):
    def __init__(self):
        super().__init__("Exchange rate is unavailable")

class InvalidTransferException(BaseException):
    def __init__(self, message: str = "Invalid transfer"):
        super().__init__(message)

class InvalidDateRangeException(BaseException):
    def __init__(self):
        super().__init__("date_from must be earlier than or equal to date_to")