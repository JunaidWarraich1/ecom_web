# E-Commerce Order & Delivery Management System

An Object-Oriented Programming (OOP) implementation of an E-Commerce checkout and order execution system. The project features a modular Python FastAPI backend containing the core domain business logic, verified by automated unit tests, paired with a web-based simulator client written in React and TypeScript.

---

## Domain Architecture & Design Decisions

### 1. Object-Oriented Principles

* **Encapsulation**: State fields in the `Order`, `Customer`, and `Product` models are protected using private prefixing (`_`) and exposed selectively through getter properties. Modifications to critical states are strictly controlled. For example, order status can only transition through validated state machine operations (`confirm()`, `pay()`, `ship()`, `deliver()`, `cancel()`, `refund_order()`), which reject invalid lifecycles. Wallet balances and inventory quantities can only be modified through bounded deposit/deduction methods that prevent negative balances.
* **Abstraction**: High-level system actions interact with abstract base classes (`ABC` in Python) rather than concrete implementations:
  * `PaymentMethod` defines abstract operations for `pay()` and `refund()`.
  * `DeliveryMethod` defines abstract operations for `calculate_shipping_cost()` and `estimate_delivery_time()`.
  * `Discount` defines abstract operations for `apply_discount()`.
* **Inheritance & Polymorphism**:
  * **Products**: The abstract base `Product` is subclassed by `PhysicalProduct` (adds weight, dimensions, and stock), `DigitalProduct` (adds download URLs), and `SubscriptionProduct` (adds billing period and auto-renew). Calling code calculates prices polymorphically using `product.calculate_price()`.
  * **Customers**: The base `Customer` is subclassed by `RegularCustomer` (0% discount, no free shipping), `PremiumCustomer` (10% discount, free shipping), and `BusinessCustomer` (15% discount, free shipping conditional on order subtotal).
  * **Deliveries**: `StandardDelivery`, `ExpressDelivery`, and `SameDayDelivery` calculate transit costs and timings dynamically based on delivery configurations and membership levels.
  * **Promotions**: Subclasses of `Discount` (`PercentageDiscount`, `FixedAmountDiscount`, `BuyOneGetOneDiscount`, `SeasonalDiscount`) calculate adjustments dynamically based on subtotal thresholds and line items.
* **Zero Type-Checking Restriction**: In compliance with OOP standards, there is **no** type checking code (e.g., `isinstance(product, PhysicalProduct)` or `customer.membership == 'Premium'`) to determine calculations. All operations resolve dynamically through polymorphic class methods.

### 2. Object Relationships

* **Composition (Order ──■ OrderItem)**: An `Order` has a strong ownership relationship with its `OrderItem` instances. An `OrderItem` represents a snapshot of a product's price and quantity and cannot exist independently of its parent order. If an order is destroyed, its line items are destroyed with it.
* **Association (Customer ─── Order)**: A looser, peer-to-peer relationship. A customer places an order, and the order references that customer to evaluate discount qualification. Both objects maintain independent lifecycles.
* **Aggregation (Store ──○ Product)**: A collection relationship where the `Store` acts as a catalog container managing various `Product` definitions. Products exist independently of their registration inside a store.

---

## Directory Structure

```text
ecommerce-oop-system/
├── backend/                  # Python FastAPI Backend
│   ├── app/
│   │   ├── domain/           # Core OOP Domain Logic (Decoupled from Web Framework)
│   │   │   ├── base.py
│   │   │   ├── checkout.py   # Strategy Subclasses (Payments, Deliveries, Discounts)
│   │   │   ├── exceptions.py # Custom Domain Exceptions (Stock limits, transition guards)
│   │   │   ├── order.py      # Cart, Order composition, OrderCalculator
│   │   │   ├── products.py   # Product inheritance hierarchy
│   │   │   ├── store.py      # Aggregation coordinator & seed mock data
│   │   │   └── users.py      # Customer membership and Admin classes
│   │   └── main.py           # FastAPI Web Application entry & endpoints
│   ├── venv/                 # Python Virtual Environment
│   └── test_oop.py           # Automated unit test suite verifying domain rules
└── frontend/                 # React TypeScript Frontend (Vite)
    ├── src/
    │   ├── App.tsx           # Dashboard Simulator & UML Architecture panels
    │   ├── index.css         # Styling system (Vanilla CSS, custom theme, dashboard layouts)
    │   └── main.tsx
    └── package.json
```

---

## Getting Started

### Prerequisites
* Python 3.10+
* Node.js 18+

### 1. Set Up and Run the Backend
Navigate to the `backend` directory, activate the virtual environment, install requirements, and run the FastAPI server:

```bash
cd backend

# Create Virtual Environment if not exists
python -m venv venv

# Activate Environment
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install fastapi uvicorn pydantic

# Run the backend dev server
uvicorn app.main:app --reload --port 8000
```
The backend API documentation will be available at `http://localhost:8000/docs`.

### 2. Run the Domain Test Suite
To verify that all OOP business constraints (such as preventing cancellations on delivered orders, handling double refunds, and validating stock deductions) behave correctly:

```bash
python test_oop.py
```

### 3. Set Up and Run the Frontend Client
Navigate to the `frontend` directory, install packages, and launch the Vite development server:

```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

---

## Simulation Scenarios to Test in UI

1. **Qualification Rules**: Select different active customers (Regular vs. Premium vs. Business) in the sidebar, add items, and inspect the cart checkout details. Observe how Premium gets a 10% discount and automatic free shipping, while Business gets 15% and free shipping only when subtotal exceeds $100.
2. **Encapsulation Enforcement**: Go to the **Placed Orders** tab and try to cancel an order that has reached the `SHIPPED` or `DELIVERED` status. The system will block the state transition, throw a custom exception, and display the error in the **Simulation Console** feed.
3. **Double Refund Protection**: Attempt to click the "Refund" transition button twice on a paid order. The first refund succeeds (status moves to `REFUNDED` or `CANCELLED`), and the second throws a `DoubleRefundException` as expected.
4. **Physical Surcharge**: Notice that adding any physical product adds a $2.00 packaging surcharge to the pricing breakdown, which is ignored for purely digital/subscription carts.
5. **Inventory Guard**: Attempt to order a product with a quantity that exceeds its listed stock. The checkout process will fail and log an `InsufficientStockException`.
