from abc import ABC, abstractmethod
from backend.app.domain.exceptions import InsufficientStockException

class Product(ABC):
    def __init__(self, product_id: str, name: str, description: str, base_price: float):
        self._product_id = product_id
        self._name = name
        self._description = description
        self._base_price = base_price

    @property
    def product_id(self) -> str:
        return self._product_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return self._description

    @property
    def base_price(self) -> float:
        return self._base_price

    @abstractmethod
    def calculate_price(self) -> float:
        """Polymorphic price calculation, which may vary by product type."""
        pass

    @abstractmethod
    def is_shipping_required(self) -> bool:
        """Polymorphic determination of whether shipping is required."""
        pass


class PhysicalProduct(Product):
    def __init__(self, product_id: str, name: str, description: str, base_price: float, stock: int, weight: float, dimensions: dict):
        super().__init__(product_id, name, description, base_price)
        self._stock = stock
        self._weight = weight
        self._dimensions = dimensions  # e.g. {"width": 10, "height": 10, "depth": 10}

    @property
    def stock(self) -> int:
        return self._stock

    @property
    def weight(self) -> float:
        return self._weight

    @property
    def dimensions(self) -> dict:
        return self._dimensions

    def deduct_stock(self, quantity: int) -> None:
        if quantity < 0:
            raise ValueError("Deduction quantity must be positive.")
        if self._stock < quantity:
            raise InsufficientStockException(self._name, self._stock, quantity)
        self._stock -= quantity

    def restock(self, quantity: int) -> None:
        if quantity < 0:
            raise ValueError("Restock quantity must be positive.")
        self._stock += quantity

    def calculate_price(self) -> float:
        # For physical products, it returns the base price. (Could add physical surcharge)
        return self._base_price

    def is_shipping_required(self) -> bool:
        return True


class DigitalProduct(Product):
    def __init__(self, product_id: str, name: str, description: str, base_price: float, download_url: str, file_size_mb: float):
        super().__init__(product_id, name, description, base_price)
        self._download_url = download_url
        self._file_size_mb = file_size_mb

    @property
    def download_url(self) -> str:
        return self._download_url

    @property
    def file_size_mb(self) -> float:
        return self._file_size_mb

    def calculate_price(self) -> float:
        # Digital products might have a direct pricing rule, here returning base price
        return self._base_price

    def is_shipping_required(self) -> bool:
        return False


class SubscriptionProduct(Product):
    def __init__(self, product_id: str, name: str, description: str, base_price: float, billing_period_months: int, auto_renew: bool = True):
        super().__init__(product_id, name, description, base_price)
        self._billing_period_months = billing_period_months
        self._auto_renew = auto_renew

    @property
    def billing_period_months(self) -> int:
        return self._billing_period_months

    @property
    def auto_renew(self) -> bool:
        return self._auto_renew

    def calculate_price(self) -> float:
        # Subscription product price logic
        return self._base_price

    def is_shipping_required(self) -> bool:
        return False
