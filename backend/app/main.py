from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime

# Domain imports
from backend.app.domain.store import Store
from backend.app.domain.products import Product, PhysicalProduct, DigitalProduct, SubscriptionProduct
from backend.app.domain.users import Customer, RegularCustomer, PremiumCustomer, BusinessCustomer
from backend.app.domain.checkout import (
    CreditCard, BankTransfer, DigitalWallet,
    StandardDelivery, ExpressDelivery, SameDayDelivery,
    PercentageDiscount, FixedAmountDiscount, BuyOneGetOneDiscount, SeasonalDiscount
)
from backend.app.domain.order import Order, OrderItem, OrderCalculator
from backend.app.domain.exceptions import DomainException

# Initialize FastAPI app
app = FastAPI(
    title="E-Commerce OOP System Simulator API",
    description="Backend API exposing pure OOP domain models for order and delivery management."
)

# Enable CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production specify exact frontend url
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global in-memory Store and Simulator Logs
store = Store("Antigravity E-Shop")
store.seed_data()

SIMULATION_LOGS: List[Dict[str, Any]] = []

def log_event(event_type: str, message: str, details: Optional[Dict[str, Any]] = None, is_error: bool = False):
    SIMULATION_LOGS.insert(0, {
        "timestamp": datetime.now().isoformat(),
        "event_type": event_type,
        "message": message,
        "details": details or {},
        "is_error": is_error
    })

# Log initialization
log_event("SYSTEM", "Store catalog and customer database seeded successfully.")


# Helpers to serialize Domain models to JSON dicts
def serialize_product(product: Product) -> Dict[str, Any]:
    data = {
        "product_id": product.product_id,
        "name": product.name,
        "description": product.description,
        "base_price": product.base_price,
        "price": product.calculate_price(),
        "is_shipping_required": product.is_shipping_required(),
    }
    if isinstance(product, PhysicalProduct):
        data.update({
            "type": "Physical",
            "stock": product.stock,
            "weight": product.weight,
            "dimensions": product.dimensions
        })
    elif isinstance(product, DigitalProduct):
        data.update({
            "type": "Digital",
            "download_url": product.download_url,
            "file_size_mb": product.file_size_mb
        })
    elif isinstance(product, SubscriptionProduct):
        data.update({
            "type": "Subscription",
            "billing_period_months": product.billing_period_months,
            "auto_renew": product.auto_renew
        })
    return data

def serialize_customer(customer: Customer) -> Dict[str, Any]:
    return {
        "user_id": customer.user_id,
        "name": customer.name,
        "email": customer.email,
        "wallet_balance": customer.wallet_balance,
        "membership_level": customer.membership_level,
        "discount_rate": customer.get_discount_rate()
    }

def serialize_invoice(invoice) -> Optional[Dict[str, Any]]:
    if not invoice:
        return None
    return {
        "invoice_id": invoice.invoice_id,
        "order_id": invoice.order_id,
        "issue_date": invoice.issue_date,
        "subtotal": invoice.subtotal,
        "shipping": invoice.shipping,
        "tax": invoice.tax,
        "customer_discount": invoice.customer_discount,
        "promo_discount": invoice.promo_discount,
        "additional_charges": invoice.additional_charges,
        "final_amount": invoice.final_amount
    }

def serialize_refund(refund) -> Optional[Dict[str, Any]]:
    if not refund:
        return None
    return {
        "refund_id": refund.refund_id,
        "order_id": refund.order_id,
        "refund_date": refund.refund_date,
        "refund_amount": refund.refund_amount
    }

def serialize_order(order: Order) -> Dict[str, Any]:
    return {
        "order_id": order.order_id,
        "customer_id": order.customer.user_id,
        "customer_name": order.customer.name,
        "customer_membership": order.customer.membership_level,
        "status": order.status,
        "items": [
            {
                "product_id": item.product.product_id,
                "name": item.product.name,
                "quantity": item.quantity,
                "price_at_purchase": item.price_at_purchase,
                "subtotal": item.get_subtotal()
            }
            for item in order.items
        ],
        "delivery_method": order.delivery_method.name if order.delivery_method else None,
        "applied_discount_code": order.applied_discount.code if order.applied_discount else None,
        "invoice": serialize_invoice(order.invoice),
        "refund": serialize_refund(order.refund),
        "payment_transaction": order.payment_transaction
    }


# Pydantic schemas for requests
class WalletRequest(BaseModel):
    amount: float = Field(gt=0, description="Amount must be positive")

class CartItemInput(BaseModel):
    product_id: str
    quantity: int = Field(gt=0, description="Quantity must be at least 1")

class CheckoutCalculationInput(BaseModel):
    customer_id: str
    items: List[CartItemInput]
    delivery_method: Optional[str] = None  # "standard", "express", "same_day"
    discount_code: Optional[str] = None

class PlaceOrderInput(BaseModel):
    customer_id: str
    items: List[CartItemInput]
    delivery_method: Optional[str] = None
    discount_code: Optional[str] = None
    payment_method: str  # "credit_card", "bank_transfer", "digital_wallet", "wallet_balance"
    payment_details: Optional[Dict[str, str]] = None


# HTTP Endpoints
@app.get("/store/products")
def get_products():
    return [serialize_product(p) for p in store.products]

@app.get("/store/customers")
def get_customers():
    return [serialize_customer(c) for c in store.customers]

@app.get("/store/discounts")
def get_discounts():
    return [
        {"code": d.code, "type": d.__class__.__name__}
        for d in store.discounts
    ]

@app.post("/store/customers/{customer_id}/wallet/deposit")
def wallet_deposit(customer_id: str, payload: WalletRequest):
    customer = store.get_customer(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    
    customer.deposit_wallet(payload.amount)
    log_event("WALLET", f"Deposited ${payload.amount:.2f} to customer {customer.name}'s wallet.", {
        "customer_id": customer_id,
        "new_balance": customer.wallet_balance
    })
    return serialize_customer(customer)

@app.post("/store/customers/{customer_id}/wallet/deduct")
def wallet_deduct(customer_id: str, payload: WalletRequest):
    customer = store.get_customer(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    
    try:
        customer.deduct_wallet(payload.amount)
        log_event("WALLET", f"Deducted ${payload.amount:.2f} from customer {customer.name}'s wallet.", {
            "customer_id": customer_id,
            "new_balance": customer.wallet_balance
        })
        return serialize_customer(customer)
    except DomainException as e:
        log_event("WALLET_ERROR", f"Wallet deduction failed: {str(e)}", {"customer_id": customer_id}, is_error=True)
        raise HTTPException(status_code=400, detail=str(e))


def resolve_delivery_method(name: Optional[str]) -> Optional[DeliveryMethod]:
    if not name:
        return None
    name_lower = name.lower()
    if "standard" in name_lower:
        return StandardDelivery()
    elif "express" in name_lower:
        return ExpressDelivery()
    elif "same" in name_lower or "day" in name_lower:
        return SameDayDelivery()
    return None


@app.post("/checkout/calculate")
def checkout_calculate(payload: CheckoutCalculationInput):
    customer = store.get_customer(payload.customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
        
    # Build temporary order items to calculate totals
    temp_items = []
    for item in payload.items:
        prod = store.get_product(item.product_id)
        if not prod:
            raise HTTPException(status_code=404, detail=f"Product '{item.product_id}' not found")
        temp_items.append(OrderItem(prod, item.quantity))
        
    if not temp_items:
        raise HTTPException(status_code=400, detail="Cart is empty")
        
    try:
        # Instantiate temp Order (which performs Composition)
        temp_order = Order("temp", customer, temp_items)
        
        # Set delivery method strategy if provided
        deliv = resolve_delivery_method(payload.delivery_method)
        if deliv:
            temp_order.set_delivery_method(deliv)
            
        # Set discount strategy if provided
        if payload.discount_code:
            disc = store.get_discount(payload.discount_code)
            if disc:
                temp_order.set_applied_discount(disc)
            else:
                raise HTTPException(status_code=404, detail=f"Discount code '{payload.discount_code}' not found")
                
        # Calculate totals
        calc = OrderCalculator()
        breakdown = calc.calculate(temp_order)
        return breakdown
    except DomainException as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/checkout/place-order")
def checkout_place_order(payload: PlaceOrderInput):
    customer = store.get_customer(payload.customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
        
    # Resolve order items
    items_to_order = []
    for item in payload.items:
        prod = store.get_product(item.product_id)
        if not prod:
            raise HTTPException(status_code=404, detail=f"Product '{item.product_id}' not found")
        items_to_order.append((prod, item.quantity))
        
    order_id = f"ORD-{uuid.uuid4().hex[:8].upper()}"
    
    try:
        # 1. Create order
        order = store.create_order(order_id, payload.customer_id, items_to_order)
        
        # 2. Attach delivery method strategy
        deliv = resolve_delivery_method(payload.delivery_method)
        if deliv:
            order.set_delivery_method(deliv)
            
        # 3. Attach discount strategy
        if payload.discount_code:
            disc = store.get_discount(payload.discount_code)
            if disc:
                order.set_applied_discount(disc)
                
        # 4. Confirm the order (Guards state & deducts stock)
        order.confirm()
        
        # 5. Resolve and process payment method strategy
        calc = OrderCalculator()
        breakdown = calc.calculate(order)
        final_amount = breakdown["final_amount"]
        
        payment_strategy = None
        if payload.payment_method == "wallet_balance":
            # Wallet balance payment: Deduct from customer wallet, wrapped as a DigitalWallet
            # We enforce encapsulation by calling customer.deduct_wallet()
            # If it fails, order remains confirmed but unpaid
            customer.deduct_wallet(final_amount)
            # Create a virtual wallet payment representing this deduction
            payment_strategy = DigitalWallet(provider="Store Wallet", wallet_id=customer.email)
        elif payload.payment_method == "credit_card":
            details = payload.payment_details or {}
            payment_strategy = CreditCard(
                card_number=details.get("card_number", "4111111111111111"),
                card_holder=details.get("card_holder", customer.name)
            )
        elif payload.payment_method == "bank_transfer":
            details = payload.payment_details or {}
            payment_strategy = BankTransfer(
                bank_name=details.get("bank_name", "National Bank"),
                account_number=details.get("account_number", "1234567890")
            )
        elif payload.payment_method == "digital_wallet":
            details = payload.payment_details or {}
            payment_strategy = DigitalWallet(
                provider=details.get("provider", "PayPal"),
                wallet_id=details.get("wallet_id", customer.email)
            )
        else:
            raise HTTPException(status_code=400, detail="Invalid payment method")
            
        # 6. Execute payment and generate invoice
        order.pay(payment_strategy, calc)
        
        # Log successful placement
        log_event("ORDER", f"Successfully placed and paid order {order_id} for ${final_amount:.2f}.", {
            "order_id": order_id,
            "customer_id": payload.customer_id,
            "final_amount": final_amount,
            "payment_method": payload.payment_method
        })
        
        return serialize_order(order)
        
    except DomainException as e:
        # Log exception triggered during simulation
        log_event("ORDER_ERROR", f"Checkout failed: {str(e)}", {
            "customer_id": payload.customer_id,
            "items": [{"product_id": i.product_id, "qty": i.quantity} for i in payload.items]
        }, is_error=True)
        # If order was created in store but failed, we might want to clean it or keep it
        # Let's return a 400 bad request with exception details
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        log_event("CRITICAL_ERROR", f"System error during checkout: {str(e)}", is_error=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/orders")
def get_orders():
    return [serialize_order(o) for o in store.orders]

@app.post("/orders/{order_id}/transition")
def transition_order(order_id: str, action: str):
    order = store.get_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
        
    try:
        prev_status = order.status
        if action == "process":
            order.process()
            log_event("ORDER_STATE", f"Order {order_id} moved to PROCESSING.", {"order_id": order_id})
        elif action == "ship":
            order.ship()
            log_event("ORDER_STATE", f"Order {order_id} moved to SHIPPED.", {"order_id": order_id})
        elif action == "deliver":
            order.deliver()
            log_event("ORDER_STATE", f"Order {order_id} moved to DELIVERED.", {"order_id": order_id})
        elif action == "cancel":
            order.cancel()
            log_event("ORDER_STATE", f"Order {order_id} was CANCELLED.", {"order_id": order_id})
        elif action == "refund":
            order.refund_order()
            log_event("ORDER_STATE", f"Order {order_id} was REFUNDED.", {"order_id": order_id})
        else:
            raise HTTPException(status_code=400, detail="Invalid lifecycle action")
            
        return serialize_order(order)
        
    except DomainException as e:
        log_event("TRANSITION_ERROR", f"Transition '{action}' failed for order {order_id}: {str(e)}", {
            "order_id": order_id,
            "current_status": order.status
        }, is_error=True)
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/logs")
def get_logs():
    return SIMULATION_LOGS

@app.post("/store/reset")
def reset_store():
    global store, SIMULATION_LOGS
    store = Store("Antigravity E-Shop")
    store.seed_data()
    SIMULATION_LOGS.clear()
    log_event("SYSTEM", "Store reset. Seed data re-populated.")
    return {"status": "success", "message": "Store reset successfully."}

if __name__ == "__main__":
    import uvicorn
    import sys
    from pathlib import Path
    # Add project root directory to path so uvicorn reloader can import 'backend'
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))
    uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8000, reload=True)
