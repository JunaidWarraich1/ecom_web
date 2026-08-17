from typing import Dict, List, Optional
from backend.app.domain.products import Product, PhysicalProduct, DigitalProduct, SubscriptionProduct
from backend.app.domain.users import Customer, RegularCustomer, PremiumCustomer, BusinessCustomer, User
from backend.app.domain.order import Order, OrderCalculator
from backend.app.domain.checkout import Discount, PercentageDiscount, FixedAmountDiscount, BuyOneGetOneDiscount, SeasonalDiscount

class Store:
    def __init__(self, name: str):
        self._name = name
        self._products: Dict[str, Product] = {}
        self._customers: Dict[str, Customer] = {}
        self._orders: Dict[str, Order] = {}
        self._discounts: Dict[str, Discount] = {}
        self._calculator = OrderCalculator()

    @property
    def name(self) -> str:
        return self._name

    @property
    def products(self) -> List[Product]:
        return list(self._products.values())

    @property
    def customers(self) -> List[Customer]:
        return list(self._customers.values())

    @property
    def orders(self) -> List[Order]:
        return list(self._orders.values())

    @property
    def discounts(self) -> List[Discount]:
        return list(self._discounts.values())

    # Adders (Aggregation interface)
    def register_product(self, product: Product) -> None:
        self._products[product.product_id] = product

    def register_customer(self, customer: Customer) -> None:
        self._customers[customer.user_id] = customer

    def register_discount(self, discount: Discount) -> None:
        self._discounts[discount.code] = discount

    def get_product(self, product_id: str) -> Optional[Product]:
        return self._products.get(product_id)

    def get_customer(self, customer_id: str) -> Optional[Customer]:
        return self._customers.get(customer_id)

    def get_discount(self, code: str) -> Optional[Discount]:
        return self._discounts.get(code)

    def get_order(self, order_id: str) -> Optional[Order]:
        return self._orders.get(order_id)

    def create_order(self, order_id: str, customer_id: str, items: List[tuple[Product, int]]) -> Order:
        customer = self.get_customer(customer_id)
        if not customer:
            raise ValueError(f"Customer with ID '{customer_id}' is not registered.")
            
        from backend.app.domain.order import OrderItem
        order_items = []
        for product, qty in items:
            order_items.append(OrderItem(product, qty))
            
        order = Order(order_id, customer, order_items)
        self._orders[order_id] = order
        return order

    def seed_data(self) -> None:
        """Seed initial products, customers, and discounts to demo the system."""
        # 1. Products
        # Physical
        self.register_product(PhysicalProduct(
            product_id="prod-phys-1",
            name="Ergonomic Mechanical Keyboard",
            description="Ultra-premium tactile mechanical keyboard with split-column layout, hot-swappable keys, and RGB.",
            base_price=189.99,
            stock=150,
            weight=1.2,
            dimensions={"width": 35, "height": 15, "depth": 4}
        ))
        self.register_product(PhysicalProduct(
            product_id="prod-phys-2",
            name="Noise-Cancelling Headphones",
            description="Active noise cancelling wireless over-ear headphones with 40-hour battery life and custom audio tuning.",
            base_price=299.99,
            stock=120,
            weight=0.35,
            dimensions={"width": 20, "height": 18, "depth": 8}
        ))
        self.register_product(PhysicalProduct(
            product_id="prod-phys-3",
            name="Coffee Mug (Premium Ceramic)",
            description="Heavy-duty double-walled ceramic travel mug that keeps drinks hot for up to 6 hours.",
            base_price=24.99,
            stock=350,
            weight=0.4,
            dimensions={"width": 9, "height": 15, "depth": 9}
        ))

        # Digital
        self.register_product(DigitalProduct(
            product_id="prod-dig-1",
            name="OOP Design Patterns E-Book",
            description="A comprehensive guide to understanding domain modelling, inheritance, encapsulation, and SOLID in Python & TS.",
            base_price=39.99,
            download_url="https://store.local/downloads/oop-patterns.pdf",
            file_size_mb=12.4
        ))
        self.register_product(DigitalProduct(
            product_id="prod-dig-2",
            name="Developer productivity VSCode Theme",
            description="A dark-mode synthwave themed skin optimized for syntax legibility and high contrast.",
            base_price=9.99,
            download_url="https://store.local/downloads/synthwave-vscode.vsix",
            file_size_mb=1.5
        ))

        # Subscription
        self.register_product(SubscriptionProduct(
            product_id="prod-sub-1",
            name="AI Assistant Premium (Monthly)",
            description="Monthly subscription access to advanced coding models, auto-refactoring, and live unit testing agents.",
            base_price=20.00,
            billing_period_months=1,
            auto_renew=True
        ))
        self.register_product(SubscriptionProduct(
            product_id="prod-sub-2",
            name="Developer Cloud Box (Annual)",
            description="1TB of cloud VM hosting, databases, and Docker container sandbox, billed yearly.",
            base_price=120.00,
            billing_period_months=12,
            auto_renew=True
        ))

        # 2. Customers
        # Regular (0% discount, no free shipping)
        self.register_customer(RegularCustomer(
            user_id="cust-reg",
            name="Alice Smith",
            email="alice@gmail.com",
            wallet_balance=100.00
        ))
        # Premium (10% discount, free shipping always)
        self.register_customer(PremiumCustomer(
            user_id="cust-prem",
            name="Bob Miller",
            email="bob.premium@company.com",
            wallet_balance=500.00
        ))
        # Business (15% discount, free shipping if order subtotal >= $100)
        self.register_customer(BusinessCustomer(
            user_id="cust-biz",
            name="Charlie Tech Solutions Ltd",
            email="procurement@charlietech.com",
            wallet_balance=1500.00
        ))

        # 3. Discount Codes
        self.register_discount(PercentageDiscount(code="WELCOME10", percentage=0.10))
        self.register_discount(FixedAmountDiscount(code="FLAT25", amount=25.00))
        self.register_discount(BuyOneGetOneDiscount(code="BOGOMUG", target_product_id="prod-phys-3"))
        self.register_discount(SeasonalDiscount(code="SUMMERSAVE", discount_amount=15.00, min_subtotal=60.00))
