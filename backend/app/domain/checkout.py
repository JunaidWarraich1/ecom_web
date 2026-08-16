from abc import ABC, abstractmethod
from backend.app.domain.exceptions import PaymentFailedException, InvalidDiscountException

class PaymentMethod(ABC):
    @abstractmethod
    def pay(self, amount: float) -> dict:
        """Processes payment and returns transaction metadata."""
        pass

    @abstractmethod
    def refund(self, amount: float) -> dict:
        """Processes refund and returns transaction metadata."""
        pass


class CreditCard(PaymentMethod):
    def __init__(self, card_number: str, card_holder: str):
        self._card_number = card_number
        self._card_holder = card_holder

    @property
    def method_name(self) -> str:
        return "Credit Card"

    def pay(self, amount: float) -> dict:
        if amount <= 0:
            raise PaymentFailedException("Amount must be greater than zero.")
        # Simulate credit card processing logic
        return {
            "status": "success",
            "transaction_id": f"CC-TXN-{hash(self._card_number) % 1000000}",
            "method": "Credit Card",
            "amount": amount,
            "details": f"Charged card ending in {self._card_number[-4:]}"
        }

    def refund(self, amount: float) -> dict:
        # Simulate credit card refund logic
        return {
            "status": "success",
            "transaction_id": f"CC-REF-{hash(self._card_number) % 1000000}",
            "method": "Credit Card",
            "amount": amount,
            "details": f"Refunded to card ending in {self._card_number[-4:]}"
        }


class BankTransfer(PaymentMethod):
    def __init__(self, bank_name: str, account_number: str):
        self._bank_name = bank_name
        self._account_number = account_number

    @property
    def method_name(self) -> str:
        return "Bank Transfer"

    def pay(self, amount: float) -> dict:
        if amount <= 0:
            raise PaymentFailedException("Amount must be greater than zero.")
        # Simulate bank transfer logic
        return {
            "status": "success",
            "transaction_id": f"BT-TXN-{hash(self._account_number) % 1000000}",
            "method": "Bank Transfer",
            "amount": amount,
            "details": f"Transferred from {self._bank_name} account *{self._account_number[-4:]}"
        }

    def refund(self, amount: float) -> dict:
        return {
            "status": "success",
            "transaction_id": f"BT-REF-{hash(self._account_number) % 1000000}",
            "method": "Bank Transfer",
            "amount": amount,
            "details": f"Refunded to bank account *{self._account_number[-4:]}"
        }


class DigitalWallet(PaymentMethod):
    def __init__(self, provider: str, wallet_id: str):
        self._provider = provider
        self._wallet_id = wallet_id

    @property
    def method_name(self) -> str:
        return f"Digital Wallet ({self._provider})"

    def pay(self, amount: float) -> dict:
        if amount <= 0:
            raise PaymentFailedException("Amount must be greater than zero.")
        # Simulate digital wallet checkout
        return {
            "status": "success",
            "transaction_id": f"DW-TXN-{hash(self._wallet_id) % 1000000}",
            "method": f"Digital Wallet ({self._provider})",
            "amount": amount,
            "details": f"Charged wallet {self._wallet_id}"
        }

    def refund(self, amount: float) -> dict:
        return {
            "status": "success",
            "transaction_id": f"DW-REF-{hash(self._wallet_id) % 1000000}",
            "method": f"Digital Wallet ({self._provider})",
            "amount": amount,
            "details": f"Refunded to wallet {self._wallet_id}"
        }


class DeliveryMethod(ABC):
    @abstractmethod
    def calculate_shipping_cost(self, order_subtotal: float, has_free_shipping: bool) -> float:
        """Polymorphic shipping cost calculation."""
        pass

    @abstractmethod
    def estimate_delivery_time(self) -> str:
        """Polymorphic delivery time estimation."""
        pass


class StandardDelivery(DeliveryMethod):
    @property
    def name(self) -> str:
        return "Standard Delivery"

    def calculate_shipping_cost(self, order_subtotal: float, has_free_shipping: bool) -> float:
        return 0.0 if has_free_shipping else 5.0

    def estimate_delivery_time(self) -> str:
        return "5 days"


class ExpressDelivery(DeliveryMethod):
    @property
    def name(self) -> str:
        return "Express Delivery"

    def calculate_shipping_cost(self, order_subtotal: float, has_free_shipping: bool) -> float:
        return 0.0 if has_free_shipping else 15.0

    def estimate_delivery_time(self) -> str:
        return "2 days"


class SameDayDelivery(DeliveryMethod):
    @property
    def name(self) -> str:
        return "Same Day Delivery"

    def calculate_shipping_cost(self, order_subtotal: float, has_free_shipping: bool) -> float:
        return 0.0 if has_free_shipping else 30.0

    def estimate_delivery_time(self) -> str:
        return "Same Day"


class Discount(ABC):
    def __init__(self, code: str):
        self._code = code

    @property
    def code(self) -> str:
        return self._code

    @abstractmethod
    def apply_discount(self, subtotal: float, items: list) -> float:
        """Polymorphically calculates discount amount."""
        pass


class PercentageDiscount(Discount):
    def __init__(self, code: str, percentage: float):
        super().__init__(code)
        if not (0 <= percentage <= 1):
            raise InvalidDiscountException("Percentage must be between 0 and 1.")
        self._percentage = percentage

    @property
    def percentage(self) -> float:
        return self._percentage

    def apply_discount(self, subtotal: float, items: list) -> float:
        return subtotal * self._percentage


class FixedAmountDiscount(Discount):
    def __init__(self, code: str, amount: float):
        super().__init__(code)
        if amount < 0:
            raise InvalidDiscountException("Discount amount must be non-negative.")
        self._amount = amount

    @property
    def amount(self) -> float:
        return self._amount

    def apply_discount(self, subtotal: float, items: list) -> float:
        return min(self._amount, subtotal)


class BuyOneGetOneDiscount(Discount):
    def __init__(self, code: str, target_product_id: str):
        super().__init__(code)
        self._target_product_id = target_product_id

    @property
    def target_product_id(self) -> str:
        return self._target_product_id

    def apply_discount(self, subtotal: float, items: list) -> float:
        discount_amount = 0.0
        # items is a list of dicts/tuples: {"product": Product, "quantity": int, "price": float}
        for item in items:
            product = item["product"]
            qty = item["quantity"]
            price = item["price"]
            if product.product_id == self._target_product_id:
                # Buy 1 Get 1 Free: For every 2 items, we discount the price of 1 item.
                free_items = qty // 2
                discount_amount += free_items * price
        return discount_amount


class SeasonalDiscount(Discount):
    def __init__(self, code: str, discount_amount: float, min_subtotal: float):
        super().__init__(code)
        self._discount_amount = discount_amount
        self._min_subtotal = min_subtotal

    @property
    def discount_amount(self) -> float:
        return self._discount_amount

    @property
    def min_subtotal(self) -> float:
        return self._min_subtotal

    def apply_discount(self, subtotal: float, items: list) -> float:
        if subtotal >= self._min_subtotal:
            return min(self._discount_amount, subtotal)
        return 0.0
