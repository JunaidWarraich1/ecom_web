from datetime import datetime
import uuid
from backend.app.domain.exceptions import (
    InvalidStateTransitionException, 
    EmptyOrderException, 
    DoubleRefundException, 
    PaymentFailedException
)
from backend.app.domain.products import Product
from backend.app.domain.users import Customer
from backend.app.domain.checkout import PaymentMethod, DeliveryMethod, Discount

class OrderItem:
    def __init__(self, product: Product, quantity: int):
        self._product = product
        self._quantity = quantity
        # Price is locked at purchase time using polymorphism
        self._price_at_purchase = product.calculate_price()

    @property
    def product(self) -> Product:
        return self._product

    @property
    def quantity(self) -> int:
        return self._quantity

    @property
    def price_at_purchase(self) -> float:
        return self._price_at_purchase

    def get_subtotal(self) -> float:
        return self._quantity * self._price_at_purchase


class ShoppingCart:
    def __init__(self):
        self._items = {}  # product_id -> {"product": Product, "quantity": int}

    def add_item(self, product: Product, quantity: int = 1) -> None:
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")
        p_id = product.product_id
        if p_id in self._items:
            self._items[p_id]["quantity"] += quantity
        else:
            self._items[p_id] = {"product": product, "quantity": quantity}

    def remove_item(self, product_id: str, quantity: int = 1) -> None:
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")
        if product_id not in self._items:
            return
        if self._items[product_id]["quantity"] <= quantity:
            del self._items[product_id]
        else:
            self._items[product_id]["quantity"] -= quantity

    def clear(self) -> None:
        self._items.clear()

    def get_items_list(self) -> list:
        # Format for discount processor: list of dicts
        return [
            {
                "product": val["product"],
                "quantity": val["quantity"],
                "price": val["product"].calculate_price()
            }
            for val in self._items.values()
        ]

    def calculate_subtotal(self) -> float:
        # Polymorphic pricing
        return sum(
            val["quantity"] * val["product"].calculate_price()
            for val in self._items.values()
        )


class Invoice:
    def __init__(self, order_id: str, breakdown: dict):
        self.invoice_id = f"INV-{uuid.uuid4().hex[:8].upper()}"
        self.order_id = order_id
        self.issue_date = datetime.now().isoformat()
        self.subtotal = breakdown["subtotal"]
        self.shipping = breakdown["shipping"]
        self.tax = breakdown["tax"]
        self.customer_discount = breakdown["customer_discount"]
        self.promo_discount = breakdown["promo_discount"]
        self.additional_charges = breakdown["additional_charges"]
        self.final_amount = breakdown["final_amount"]


class Refund:
    def __init__(self, order_id: str, refund_amount: float):
        self.refund_id = f"REF-{uuid.uuid4().hex[:8].upper()}"
        self.order_id = order_id
        self.refund_date = datetime.now().isoformat()
        self.refund_amount = refund_amount


class Order:
    # Order Status Lifecycle:
    # CREATED -> CONFIRMED -> PAID -> PROCESSING -> SHIPPED -> DELIVERED
    # CANCELLED, REFUNDED
    
    def __init__(self, order_id: str, customer: Customer, items: list[OrderItem] = None):
        self._order_id = order_id
        self._customer = customer
        self._items = list(items) if items is not None else []  # Composition: Order owns these OrderItems
        self._status = "CREATED"
        
        self._payment_method = None
        self._delivery_method = None
        self._applied_discount = None
        
        self._invoice = None
        self._refund = None
        self._payment_transaction = None
        self._total_amount = 0.0

    @property
    def order_id(self) -> str:
        return self._order_id

    @property
    def customer(self) -> Customer:
        return self._customer

    @property
    def items(self) -> list[OrderItem]:
        # Return a copy or read-only list to protect encapsulation
        return list(self._items)

    @property
    def status(self) -> str:
        return self._status

    @property
    def payment_method(self) -> PaymentMethod:
        return self._payment_method

    @property
    def delivery_method(self) -> DeliveryMethod:
        return self._delivery_method

    @property
    def applied_discount(self) -> Discount:
        return self._applied_discount

    @property
    def invoice(self) -> Invoice:
        return self._invoice

    @property
    def refund(self) -> Refund:
        return self._refund

    @property
    def payment_transaction(self) -> dict:
        return self._payment_transaction

    @property
    def total_amount(self) -> float:
        return self._total_amount

    def add_item(self, product: Product, quantity: int = 1) -> None:
        if self._status != "CREATED":
            raise InvalidStateTransitionException(self._status, f"ADD_ITEM({product.name})")
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")
            
        for item in self._items:
            if item.product.product_id == product.product_id:
                item._quantity += quantity
                return
        
        self._items.append(OrderItem(product, quantity))

    def remove_item(self, product_id: str, quantity: int = 1) -> None:
        if self._status != "CREATED":
            raise InvalidStateTransitionException(self._status, f"REMOVE_ITEM({product_id})")
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")
            
        for index, item in enumerate(self._items):
            if item.product.product_id == product_id:
                if item.quantity <= quantity:
                    self._items.pop(index)
                else:
                    item._quantity -= quantity
                break

    def calculate_total(self, calculator) -> float:
        breakdown = calculator.calculate(self)
        self._total_amount = breakdown["final_amount"]
        return self._total_amount

    # Setters for strategies (Checkout properties)
    def set_delivery_method(self, delivery_method: DeliveryMethod) -> None:
        if self._status != "CREATED":
            raise InvalidStateTransitionException(self._status, f"SET_DELIVERY({delivery_method.name})")
        self._delivery_method = delivery_method

    def set_applied_discount(self, discount: Discount) -> None:
        if self._status != "CREATED":
            raise InvalidStateTransitionException(self._status, f"SET_DISCOUNT({discount.code})")
        self._applied_discount = discount

    # Lifecycle State Transitions (Encapsulated)
    def confirm(self) -> None:
        if self._status != "CREATED":
            raise InvalidStateTransitionException(self._status, "CONFIRMED")
            
        if not self._items:
            raise EmptyOrderException()
        
        # Guard: Deduct stock from physical products during confirmation to hold inventory
        for item in self._items:
            product = item.product
            # Check if it has deduct_stock method (polymorphism / encapsulation protection)
            if hasattr(product, "deduct_stock"):
                product.deduct_stock(item.quantity)
                
        self._status = "CONFIRMED"

    def pay(self, payment_method: PaymentMethod, calculator) -> None:
        if self._status != "CONFIRMED":
            raise InvalidStateTransitionException(self._status, "PAID")
        
        # Calculate final order total
        breakdown = calculator.calculate(self)
        final_amount = breakdown["final_amount"]
        
        # Handle wallet payment specifically if customer wallet is selected
        self._payment_method = payment_method
        
        # Process the payment strategy
        tx_data = payment_method.pay(final_amount)
        if tx_data.get("status") != "success":
            raise PaymentFailedException("Transaction denied.")
            
        self._payment_transaction = tx_data
        
        # Generate the invoice
        self._invoice = Invoice(self._order_id, breakdown)
        self._status = "PAID"

    def process(self) -> None:
        if self._status != "PAID":
            raise InvalidStateTransitionException(self._status, "PROCESSING")
        self._status = "PROCESSING"

    def ship(self) -> None:
        if self._status != "PROCESSING":
            raise InvalidStateTransitionException(self._status, "SHIPPED")
        
        # Guard: Shipped order must have delivery method if any item requires shipping
        requires_shipping = any(item.product.is_shipping_required() for item in self._items)
        if requires_shipping and not self._delivery_method:
            raise ValueError("Cannot ship order: No delivery method selected for physical items.")
            
        self._status = "SHIPPED"

    def deliver(self) -> None:
        if self._status != "SHIPPED":
            raise InvalidStateTransitionException(self._status, "DELIVERED")
        self._status = "DELIVERED"

    def cancel(self) -> None:
        # Guard: Delivered or Shipped orders cannot be cancelled
        if self._status in ["SHIPPED", "DELIVERED"]:
            raise InvalidStateTransitionException(self._status, "CANCELLED")
        if self._status == "CANCELLED":
            return
            
        # Restock physical items
        for item in self._items:
            product = item.product
            if hasattr(product, "restock") and self._status != "CREATED":
                product.restock(item.quantity)
                
        # If paid, trigger automatic refund
        if self._status in ["PAID", "PROCESSING"] and self._invoice:
            self.refund_order()
            
        self._status = "CANCELLED"

    def refund_order(self) -> None:
        # Guard: A payment cannot be refunded twice
        if self._refund is not None:
            raise DoubleRefundException()
            
        # Guard: Can only refund paid, processing, shipped, or delivered orders
        if self._status not in ["PAID", "PROCESSING", "SHIPPED", "DELIVERED", "CANCELLED"]:
            raise InvalidStateTransitionException(self._status, "REFUNDED")
            
        if not self._invoice:
            raise ValueError("Cannot refund an order without a generated invoice.")
            
        # Refund payment strategy
        refund_amount = self._invoice.final_amount
        refund_tx = self._payment_method.refund(refund_amount)
        
        self._refund = Refund(self._order_id, refund_amount)
        
        # If we cancel and refund, we set state to CANCELLED. Otherwise it's REFUNDED
        if self._status != "CANCELLED":
            self._status = "REFUNDED"


class OrderCalculator:
    """Helper class that performs order total calculations.
    
    Decoupled from Order to prevent a giant class structure.
    """
    
    def calculate(self, order: Order) -> dict:
        # 1. Product Subtotal
        subtotal = sum(item.get_subtotal() for item in order.items)
        
        # 2. Shipping charges
        shipping = 0.0
        requires_shipping = any(item.product.is_shipping_required() for item in order.items)
        
        if requires_shipping and order.delivery_method:
            # Customer polymorphism: gets free shipping status
            has_free = order.customer.has_free_shipping(subtotal)
            shipping = order.delivery_method.calculate_shipping_cost(subtotal, has_free)
            
        # 3. Tax (10% of subtotal)
        tax = subtotal * 0.10
        
        # 4. Customer discount (from membership)
        customer_discount = subtotal * order.customer.get_discount_rate()
        
        # 5. Promo/Campaign discount
        promo_discount = 0.0
        if order.applied_discount:
            # Format items for the discount calculator
            discount_items = [
                {
                    "product": item.product,
                    "quantity": item.quantity,
                    "price": item.price_at_purchase
                }
                for item in order.items
            ]
            promo_discount = order.applied_discount.apply_discount(subtotal, discount_items)
            
        # 6. Additional Charges: E.g., handling/packaging surcharge if physical items exist ($2.00)
        additional_charges = 2.00 if requires_shipping else 0.0
        
        # 7. Final Amount calculation
        # Subtotal + Shipping + Tax - CustomerDiscount - PromoDiscount + AddCharges
        final_amount = subtotal + shipping + tax - customer_discount - promo_discount + additional_charges
        
        # Enforce business rule: A discount cannot make the order total negative
        if final_amount < 0:
            final_amount = 0.0
            
        return {
            "subtotal": round(subtotal, 2),
            "shipping": round(shipping, 2),
            "tax": round(tax, 2),
            "customer_discount": round(customer_discount, 2),
            "promo_discount": round(promo_discount, 2),
            "additional_charges": round(additional_charges, 2),
            "final_amount": round(final_amount, 2)
        }
