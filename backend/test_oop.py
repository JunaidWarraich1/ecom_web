import sys
from pathlib import Path

# Add backend directory to path so app can be imported
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.app.domain.store import Store
from backend.app.domain.products import PhysicalProduct, DigitalProduct
from backend.app.domain.users import RegularCustomer, PremiumCustomer
from backend.app.domain.checkout import CreditCard, StandardDelivery, ExpressDelivery, PercentageDiscount, FixedAmountDiscount
from backend.app.domain.order import Order, OrderItem, OrderCalculator
from backend.app.domain.exceptions import (
    InsufficientStockException,
    InvalidStateTransitionException,
    EmptyOrderException,
    DoubleRefundException
)

def run_tests():
    print("=======================================")
    print("RUNNING DOMAIN OOP BUSINESS RULE TESTS")
    print("=======================================")
    
    # 1. Setup mock store
    store = Store("Test Store")
    p1 = PhysicalProduct("p1", "Keyboard", "Mechanical Keyboard", 100.0, 5, 1.0, {})
    p2 = DigitalProduct("p2", "Ebook", "OOP Guide", 10.0, "http://dl", 5.0)
    
    c1 = RegularCustomer("c1", "Regular Alice", "alice@reg.com", 100.0)
    c2 = PremiumCustomer("c2", "Premium Bob", "bob@prem.com", 500.0)
    
    store.register_product(p1)
    store.register_product(p2)
    store.register_customer(c1)
    store.register_customer(c2)
    
    calculator = OrderCalculator()
    
    # --- Test 1: Empty Order cannot be confirmed ---
    print("\nTest 1: Empty Order should raise EmptyOrderException on confirmation...")
    ord_empty = Order("ord-empty", c1, [])
    try:
        ord_empty.confirm()
        print("FAIL: Confirmed order with no items!")
    except EmptyOrderException as e:
        print(f"PASS: Caught expected exception on confirmation: {e}")
        
    # --- Test 2: Encapsulation & Stock limits ---
    print("\nTest 2: Insufficient stock should raise InsufficientStockException...")
    item_p1_excessive = OrderItem(p1, 10)  # stock is 5
    ord_excess = Order("ord-excess", c1, [item_p1_excessive])
    try:
        ord_excess.confirm()
        print("FAIL: Confirmed order exceeding stock!")
    except InsufficientStockException as e:
        print(f"PASS: Caught expected exception: {e}")
        assert p1.stock == 5, f"Stock should still be 5, but got {p1.stock}"
        
    # --- Test 3: Standard lifecycle & stock reduction ---
    print("\nTest 3: Order placement and stock deduction...")
    item_p1 = OrderItem(p1, 2)
    ord1 = Order("ord-1", c1, [item_p1])
    assert ord1.status == "CREATED"
    
    ord1.set_delivery_method(StandardDelivery())
    ord1.confirm()
    assert ord1.status == "CONFIRMED"
    assert p1.stock == 3, f"Stock should be 3 after deducting 2 from 5, got {p1.stock}"
    print("PASS: Stock deducted successfully. Current stock:", p1.stock)
    
    # --- Test 4: Pricing and Discount calculations ---
    print("\nTest 4: Discount & Shipping cost calculations (Polymorphism)...")
    # Subtotal = 2 * 100 = 200.
    # Regular customer has 0% discount, no free shipping.
    # We set Standard Delivery ($5).
    # Tax = 10% * 200 = 20.
    # Packaging surcharge (physical product present) = 2.
    # Total = 200 + 5 + 20 - 0 - 0 + 2 = 227.
    breakdown1 = calculator.calculate(ord1)
    print("Regular Customer Breakdown:", breakdown1)
    assert breakdown1["final_amount"] == 227.0, f"Expected 227.0, got {breakdown1['final_amount']}"
    
    # Premium customer gets 10% discount and free shipping.
    # Subtotal = 200
    # Customer discount = 200 * 10% = 20
    # Shipping = 0 (free)
    # Tax = 20
    # Surcharge = 2
    # Total = 200 + 0 + 20 - 20 - 0 + 2 = 202.
    ord2 = Order("ord-2", c2, [OrderItem(p1, 2)])
    ord2.set_delivery_method(StandardDelivery())
    breakdown2 = calculator.calculate(ord2)
    print("Premium Customer Breakdown:", breakdown2)
    assert breakdown2["final_amount"] == 202.0, f"Expected 202.0, got {breakdown2['final_amount']}"
    print("PASS: Polymorphic customer discounts and delivery costs calculate properly.")
    
    # --- Test 5: Negative total guard ---
    print("\nTest 5: Discount cannot make order total negative...")
    # Flat $500 discount on a $200 order
    huge_disc = FixedAmountDiscount("BIG", 500.0)
    ord2.set_applied_discount(huge_disc)
    breakdown_neg = calculator.calculate(ord2)
    print("Excessive Discount Breakdown:", breakdown_neg)
    assert breakdown_neg["final_amount"] >= 0.0, f"Total cannot be negative, got {breakdown_neg['final_amount']}"
    print("PASS: Protected against negative order total.")
    
    # --- Test 6: Payment and Double Refund Guard ---
    print("\nTest 6: Simulated payment & double refund guard...")
    ord2.confirm()
    cc = CreditCard("1111222233334444", "Bob Miller")
    ord2.pay(cc, calculator)
    assert ord2.status == "PAID"
    assert ord2.invoice is not None
    
    # Try to refund
    ord2.refund_order()
    assert ord2.status == "REFUNDED"
    assert ord2.refund is not None
    print("Refund details:", ord2.refund.refund_id, "Amount:", ord2.refund.refund_amount)
    
    try:
        ord2.refund_order()
        print("FAIL: Refunded twice successfully!")
    except DoubleRefundException as e:
        print(f"PASS: Caught expected exception: {e}")
        
    # --- Test 7: State transition rules ---
    print("\nTest 7: Order lifecycle transition constraints...")
    ord3 = Order("ord-3", c1, [OrderItem(p2, 1)]) # Digital product
    # Try to pay directly from CREATED (should fail, must be CONFIRMED first)
    try:
        ord3.pay(cc, calculator)
        print("FAIL: Paid order without confirmation!")
    except InvalidStateTransitionException as e:
        print(f"PASS: Caught expected exception (pay before confirm): {e}")
        
    # Complete payment standard path
    ord3.confirm()
    ord3.pay(cc, calculator)
    ord3.process()
    ord3.ship()
    ord3.deliver()
    assert ord3.status == "DELIVERED"
    
    # Try to cancel a delivered order (should fail)
    try:
        ord3.cancel()
        print("FAIL: Cancelled a DELIVERED order!")
    except InvalidStateTransitionException as e:
        print(f"PASS: Caught expected exception (cancel after deliver): {e}")
        
    # Try to ship a cancelled order (should fail)
    ord4 = Order("ord-4", c1, [OrderItem(p2, 1)])
    ord4.confirm()
    ord4.cancel()
    assert ord4.status == "CANCELLED"
    try:
        ord4.ship()
        print("FAIL: Shipped a CANCELLED order!")
    except InvalidStateTransitionException as e:
        print(f"PASS: Caught expected exception (ship after cancel): {e}")
        
    print("\nALL TESTS PASSED SUCCESSFULLY!")
    print("=======================================")

if __name__ == "__main__":
    run_tests()
