from abc import ABC, abstractmethod
from backend.app.domain.exceptions import NegativeWalletBalanceException

class User(ABC):
    def __init__(self, user_id: str, name: str, email: str, role: str):
        self._user_id = user_id
        self._name = name
        self._email = email
        self._role = role

    @property
    def user_id(self) -> str:
        return self._user_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def email(self) -> str:
        return self._email

    @property
    def role(self) -> str:
        return self._role


class Admin(User):
    def __init__(self, user_id: str, name: str, email: str):
        super().__init__(user_id, name, email, "admin")


class Customer(User, ABC):
    def __init__(self, user_id: str, name: str, email: str, wallet_balance: float = 0.0):
        super().__init__(user_id, name, email, "customer")
        self._wallet_balance = wallet_balance

    @property
    def wallet_balance(self) -> float:
        return self._wallet_balance

    def deposit_wallet(self, amount: float) -> None:
        if amount < 0:
            raise ValueError("Deposit amount must be positive.")
        self._wallet_balance += amount

    def deduct_wallet(self, amount: float) -> None:
        if amount < 0:
            raise ValueError("Deduction amount must be positive.")
        if self._wallet_balance < amount:
            raise NegativeWalletBalanceException(self._wallet_balance, amount)
        self._wallet_balance -= amount

    @property
    @abstractmethod
    def membership_level(self) -> str:
        pass

    @abstractmethod
    def get_discount_rate(self) -> float:
        """Returns the customer-specific discount percentage (e.g. 0.10 for 10%)."""
        pass

    @abstractmethod
    def has_free_shipping(self, subtotal: float) -> bool:
        """Determines if this customer qualifies for free shipping based on order subtotal."""
        pass


class RegularCustomer(Customer):
    @property
    def membership_level(self) -> str:
        return "Regular"

    def get_discount_rate(self) -> float:
        return 0.0

    def has_free_shipping(self, subtotal: float) -> bool:
        return False


class PremiumCustomer(Customer):
    @property
    def membership_level(self) -> str:
        return "Premium"

    def get_discount_rate(self) -> float:
        return 0.10  # 10% discount

    def has_free_shipping(self, subtotal: float) -> bool:
        return True


class BusinessCustomer(Customer):
    @property
    def membership_level(self) -> str:
        return "Business"

    def get_discount_rate(self) -> float:
        return 0.15  # 15% discount

    def has_free_shipping(self, subtotal: float) -> bool:
        # Free shipping depends on order subtotal (e.g., free if subtotal >= $100)
        return subtotal >= 100.0
