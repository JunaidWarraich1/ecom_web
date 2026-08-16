class DomainException(Exception):
    """Base exception for all domain-specific errors."""
    pass

class InsufficientStockException(DomainException):
    """Raised when trying to purchase more items than available in stock."""
    def __init__(self, product_name: str, available: int, requested: int):
        super().__init__(
            f"Insufficient stock for '{product_name}'. Requested: {requested}, Available: {available}."
        )

class InvalidStateTransitionException(DomainException):
    """Raised when an invalid transition in the order lifecycle is attempted."""
    def __init__(self, current_state: str, target_state: str):
        super().__init__(
            f"Invalid order lifecycle transition: cannot move from {current_state} to {target_state}."
        )

class EmptyOrderException(DomainException):
    """Raised when trying to place or confirm an order with no items."""
    def __init__(self):
        super().__init__("Cannot place or confirm an order with zero items.")

class PaymentFailedException(DomainException):
    """Raised when payment processing fails."""
    def __init__(self, reason: str):
        super().__init__(f"Payment failed: {reason}")

class DoubleRefundException(DomainException):
    """Raised when attempting to refund an order or payment that has already been refunded."""
    def __init__(self):
        super().__init__("Payment has already been refunded and cannot be refunded again.")

class NegativeWalletBalanceException(DomainException):
    """Raised when a wallet operation results in a negative balance."""
    def __init__(self, current_balance: float, requested_deduction: float):
        super().__init__(
            f"Insufficient wallet balance. Current: ${current_balance:.2f}, Deducting: ${requested_deduction:.2f}."
        )

class InvalidDiscountException(DomainException):
    """Raised when a discount is invalid or makes the order subtotal negative."""
    def __init__(self, reason: str):
        super().__init__(f"Invalid discount: {reason}")
