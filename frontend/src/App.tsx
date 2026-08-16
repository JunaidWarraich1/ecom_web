import React, { useState, useEffect, useRef } from "react";
import {
  ShoppingBag,
  ShoppingCart as CartIcon,
  User as UserIcon,
  Wallet,
  FileText,
  Terminal,
  RefreshCw,
  AlertTriangle,
  CheckCircle2,
  Truck,
  CreditCard as CardIcon,
  ArrowRight,
  BookOpen,
  Trash2,
  Plus,
  Minus,
  Check
} from "lucide-react";

const API_BASE = "http://localhost:8000";

interface Product {
  product_id: string;
  name: string;
  description: string;
  base_price: number;
  price: number;
  is_shipping_required: boolean;
  type: "Physical" | "Digital" | "Subscription";
  stock?: number;
  weight?: number;
  dimensions?: { width: number; height: number; depth: number };
  download_url?: string;
  file_size_mb?: number;
  billing_period_months?: number;
  auto_renew?: boolean;
}

interface Customer {
  user_id: string;
  name: string;
  email: string;
  wallet_balance: number;
  membership_level: "Regular" | "Premium" | "Business";
  discount_rate: number;
}

interface Invoice {
  invoice_id: string;
  order_id: string;
  issue_date: string;
  subtotal: number;
  shipping: number;
  tax: number;
  customer_discount: number;
  promo_discount: number;
  additional_charges: number;
  final_amount: number;
}

interface Refund {
  refund_id: string;
  order_id: string;
  refund_date: string;
  refund_amount: number;
}

interface OrderItem {
  product_id: string;
  name: string;
  quantity: number;
  price_at_purchase: number;
  subtotal: number;
}

interface Order {
  order_id: string;
  customer_id: string;
  customer_name: string;
  customer_membership: string;
  status: string;
  items: OrderItem[];
  delivery_method: string | null;
  applied_discount_code: string | null;
  invoice: Invoice | null;
  refund: Refund | null;
  payment_transaction: any;
}

interface SimulationLog {
  timestamp: string;
  event_type: string;
  message: string;
  details: any;
  is_error: boolean;
}

interface Breakdown {
  subtotal: number;
  shipping: number;
  tax: number;
  customer_discount: number;
  promo_discount: number;
  additional_charges: number;
  final_amount: number;
}

export default function App() {
  // Tabs
  const [activeTab, setActiveTab] = useState<"catalog" | "cart" | "orders" | "architecture">("catalog");

  // Core Data
  const [products, setProducts] = useState<Product[]>([]);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [discounts, setDiscounts] = useState<{ code: string; type: string }[]>([]);
  const [orders, setOrders] = useState<Order[]>([]);
  const [logs, setLogs] = useState<SimulationLog[]>([]);

  // Selection state
  const [activeCustomerId, setActiveCustomerId] = useState<string>("");
  const [cart, setCart] = useState<{ [productId: string]: number }>({});
  const [deliveryMethod, setDeliveryMethod] = useState<string>("standard");
  const [discountCode, setDiscountCode] = useState<string>("");
  const [paymentMethod, setPaymentMethod] = useState<string>("wallet_balance");

  // Payment inputs
  const [paymentDetails, setPaymentDetails] = useState({
    card_number: "4111111111111111",
    card_holder: "",
    bank_name: "National Bank",
    account_number: "1234567890",
    provider: "PayPal",
    wallet_id: ""
  });

  // Wallet operations
  const [depositAmount, setDepositAmount] = useState<string>("50");

  // Calculation breakdowns
  const [breakdown, setBreakdown] = useState<Breakdown | null>(null);

  // Status flags
  const [backendConnected, setBackendConnected] = useState<boolean | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Console log bottom auto-scroll ref
  const consoleEndRef = useRef<HTMLDivElement>(null);

  const activeCustomer = customers.find((c) => c.user_id === activeCustomerId);

  // Initial Fetch
  useEffect(() => {
    fetchData();
  }, []);

  // Poll logs and products (to update stocks) when transitioning
  const fetchData = async () => {
    try {
      const pRes = await fetch(`${API_BASE}/store/products`);
      if (!pRes.ok) throw new Error();
      const pData = await pRes.json();
      setProducts(pData);

      const cRes = await fetch(`${API_BASE}/store/customers`);
      const cData = await cRes.json();
      setCustomers(cData);
      if (cData.length > 0 && !activeCustomerId) {
        setActiveCustomerId(cData[0].user_id);
      }

      const dRes = await fetch(`${API_BASE}/store/discounts`);
      const dData = await dRes.json();
      setDiscounts(dData);

      const oRes = await fetch(`${API_BASE}/orders`);
      const oData = await oRes.json();
      setOrders(oData);

      const lRes = await fetch(`${API_BASE}/logs`);
      const lData = await lRes.json();
      setLogs(lData);

      setBackendConnected(true);
      setErrorMessage(null);
    } catch (err) {
      setBackendConnected(false);
    }
  };

  // Sync pricing breakdown whenever cart, customer, delivery, or promo code changes
  useEffect(() => {
    if (Object.keys(cart).length > 0 && activeCustomerId) {
      calculateTotals();
    } else {
      setBreakdown(null);
    }
  }, [cart, activeCustomerId, deliveryMethod, discountCode]);

  const calculateTotals = async () => {
    try {
      const items = Object.entries(cart).map(([productId, quantity]) => ({
        product_id: productId,
        quantity
      }));

      const res = await fetch(`${API_BASE}/checkout/calculate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          customer_id: activeCustomerId,
          items,
          delivery_method: deliveryMethod,
          discount_code: discountCode || null
        })
      });

      if (res.ok) {
        const data = await res.json();
        setBreakdown(data);
      } else {
        const errData = await res.json();
        // Clear breakdown if recalculation fails due to validation errors
        setBreakdown(null);
      }
    } catch (e) {
      setBreakdown(null);
    }
  };

  // Operations
  const addToCart = (productId: string, qty: number = 1) => {
    setCart((prev) => {
      const newQty = (prev[productId] || 0) + qty;
      return { ...prev, [productId]: newQty };
    });
  };

  const updateCartQty = (productId: string, qty: number) => {
    if (qty <= 0) {
      removeFromCart(productId);
      return;
    }
    setCart((prev) => ({ ...prev, [productId]: qty }));
  };

  const removeFromCart = (productId: string) => {
    setCart((prev) => {
      const copy = { ...prev };
      delete copy[productId];
      return copy;
    });
  };

  const clearCart = () => {
    setCart({});
    setBreakdown(null);
  };

  const handleWalletDeposit = async () => {
    if (!activeCustomerId || !depositAmount) return;
    try {
      const res = await fetch(`${API_BASE}/store/customers/${activeCustomerId}/wallet/deposit`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ amount: parseFloat(depositAmount) })
      });
      if (res.ok) {
        fetchData();
      }
    } catch (e) {}
  };

  const handleWalletDeduct = async () => {
    if (!activeCustomerId || !depositAmount) return;
    try {
      const res = await fetch(`${API_BASE}/store/customers/${activeCustomerId}/wallet/deduct`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ amount: parseFloat(depositAmount) })
      });
      if (res.ok) {
        fetchData();
      } else {
        const errData = await res.json();
        alert(`Failed: ${errData.detail}`);
        fetchData(); // sync log list
      }
    } catch (e) {}
  };

  const handlePlaceOrder = async () => {
    if (!activeCustomerId || Object.keys(cart).length === 0) return;
    setIsSubmitting(true);
    setErrorMessage(null);

    const items = Object.entries(cart).map(([productId, quantity]) => ({
      product_id: productId,
      quantity
    }));

    try {
      const res = await fetch(`${API_BASE}/checkout/place-order`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          customer_id: activeCustomerId,
          items,
          delivery_method: deliveryMethod,
          discount_code: discountCode || null,
          payment_method: paymentMethod,
          payment_details: {
            ...paymentDetails,
            card_holder: paymentDetails.card_holder || (activeCustomer?.name || "")
          }
        })
      });

      const data = await res.json();

      if (res.ok) {
        clearCart();
        setActiveTab("orders");
        fetchData();
      } else {
        setErrorMessage(data.detail);
        fetchData(); // refresh logs to show the failure exception caught
      }
    } catch (e) {
      setErrorMessage("Network error processing checkout.");
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleTransition = async (orderId: string, action: string) => {
    try {
      const res = await fetch(`${API_BASE}/orders/${orderId}/transition?action=${action}`, {
        method: "POST"
      });
      const data = await res.json();
      if (!res.ok) {
        alert(`OOP Transition Refused: ${data.detail}`);
      }
      fetchData();
    } catch (e) {}
  };

  const handleResetStore = async () => {
    if (!confirm("Are you sure you want to reset all store data?")) return;
    try {
      const res = await fetch(`${API_BASE}/store/reset`, { method: "POST" });
      if (res.ok) {
        clearCart();
        fetchData();
      }
    } catch (e) {}
  };

  // Helper to format timestamps
  const formatTime = (isoString: string) => {
    const d = new Date(isoString);
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  };

  if (backendConnected === false) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100vh', gap: '1rem', padding: '2rem', textAlign: 'center' }}>
        <AlertTriangle size={64} color="#ef4444" />
        <h1 style={{ fontSize: '1.8rem', fontWeight: 600 }}>Backend Server Disconnected</h1>
        <p style={{ color: 'var(--text-secondary)', maxWidth: '500px' }}>
          Please make sure the Python FastAPI backend server is running locally on port 8000.
        </p>
        <p style={{ fontFamily: 'var(--font-mono)', fontSize: '0.85rem', background: 'rgba(255,255,255,0.05)', padding: '0.5rem 1rem', borderRadius: '4px', color: 'var(--primary)' }}>
          uvicorn app.main:app --reload --port 8000
        </p>
        <button className="btn btn-secondary" style={{ width: 'auto', marginTop: '1rem' }} onClick={fetchData}>
          <RefreshCw size={16} /> Retry Connection
        </button>
      </div>
    );
  }

  return (
    <div className="app-container">
      {/* Header */}
      <header className="app-header">
        <div>
          <h1 className="app-title">E-Commerce OOP Management System</h1>
          <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginTop: '0.2rem' }}>
            Interactive OOP Principles & Business Rules Simulator
          </p>
        </div>
        <button className="btn btn-danger btn-ctrl" style={{ width: 'auto' }} onClick={handleResetStore}>
          <RefreshCw size={14} /> Reset Simulator
        </button>
      </header>

      {/* Tabs Menu */}
      <nav className="tab-nav">
        <button className={`tab-btn ${activeTab === "catalog" ? "active" : ""}`} onClick={() => setActiveTab("catalog")}>
          <ShoppingBag size={16} /> Product Catalog
        </button>
        <button className={`tab-btn ${activeTab === "cart" ? "active" : ""}`} onClick={() => setActiveTab("cart")}>
          <CartIcon size={16} /> Cart & Checkout {Object.keys(cart).length > 0 && <span style={{ background: '#f43f5e', color: 'white', borderRadius: '50%', padding: '0.1rem 0.4rem', fontSize: '0.7rem', marginLeft: '0.25rem' }}>{Object.values(cart).reduce((a,b) => a+b, 0)}</span>}
        </button>
        <button className={`tab-btn ${activeTab === "orders" ? "active" : ""}`} onClick={() => setActiveTab("orders")}>
          <FileText size={16} /> Placed Orders {orders.length > 0 && <span style={{ background: 'var(--secondary)', color: 'white', borderRadius: '50%', padding: '0.1rem 0.4rem', fontSize: '0.7rem', marginLeft: '0.25rem' }}>{orders.length}</span>}
        </button>
        <button className={`tab-btn ${activeTab === "architecture" ? "active" : ""}`} onClick={() => setActiveTab("architecture")}>
          <BookOpen size={16} /> OOP UML Design & Relationships
        </button>
      </nav>

      {/* Main Grid */}
      <div className="dashboard-grid">
        {/* Left Side: Dynamic Tab Contents */}
        <main style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          
          {activeTab === "catalog" && (
            <section className="glass-panel">
              <h2 className="section-title"><ShoppingBag size={20} color="var(--primary)" /> Store Catalog</h2>
              <div className="grid-cards">
                {products.map((prod) => {
                  const isOutOfStock = prod.stock !== undefined && prod.stock <= 0;
                  return (
                    <div key={prod.product_id} className={`glass-panel product-card ${isOutOfStock ? "out-of-stock" : ""}`}>
                      <div>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <span className={`product-badge badge-${prod.type.toLowerCase()}`}>{prod.type}</span>
                          {prod.stock !== undefined && (
                            <span style={{ fontSize: '0.8rem', color: isOutOfStock ? 'var(--error)' : 'var(--success)', fontWeight: 500 }}>
                              {isOutOfStock ? "Out of Stock" : `Stock: ${prod.stock}`}
                            </span>
                          )}
                        </div>
                        <h3 style={{ fontSize: '1.05rem', fontWeight: 600, marginBottom: '0.5rem' }}>{prod.name}</h3>
                        <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginBottom: '1rem', minHeight: '40px' }}>
                          {prod.description}
                        </p>
                        
                        {/* Subclass-specific properties */}
                        <div style={{ background: 'rgba(255,255,255,0.02)', padding: '0.5rem', borderRadius: '6px', fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: '1rem' }}>
                          {prod.type === "Physical" && (
                            <div>
                              <p>Weight: {prod.weight} kg</p>
                              <p>Dims: {prod.dimensions?.width}x{prod.dimensions?.height}x{prod.dimensions?.depth} cm</p>
                            </div>
                          )}
                          {prod.type === "Digital" && (
                            <div>
                              <p>Size: {prod.file_size_mb} MB</p>
                              <p style={{ wordBreak: 'break-all' }}>Download URL: {prod.download_url}</p>
                            </div>
                          )}
                          {prod.type === "Subscription" && (
                            <div>
                              <p>Period: {prod.billing_period_months} month(s)</p>
                              <p>Auto-renew: {prod.auto_renew ? "Yes" : "No"}</p>
                            </div>
                          )}
                        </div>
                      </div>
                      
                      <div>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
                          <span className="price-text">${prod.base_price.toFixed(2)}</span>
                        </div>
                        <button 
                          className="btn btn-primary"
                          disabled={isOutOfStock}
                          onClick={() => addToCart(prod.product_id, 1)}
                        >
                          <CartIcon size={14} /> Add to Cart
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            </section>
          )}

          {activeTab === "cart" && (
            <section className="glass-panel">
              <h2 className="section-title"><CartIcon size={20} color="var(--primary)" /> Cart & Checkout</h2>
              {Object.keys(cart).length === 0 ? (
                <div style={{ padding: '3rem', textAlign: 'center', color: 'var(--text-secondary)' }}>
                  <CartIcon size={48} style={{ opacity: 0.3, marginBottom: '1rem' }} />
                  <p>Your shopping cart is empty.</p>
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
                  {/* Cart Items list */}
                  <table className="checkout-table">
                    <thead>
                      <tr>
                        <th>Product</th>
                        <th>Type</th>
                        <th style={{ textAlign: 'center' }}>Quantity</th>
                        <th>Price</th>
                        <th style={{ textAlign: 'right' }}>Total</th>
                        <th></th>
                      </tr>
                    </thead>
                    <tbody>
                      {Object.entries(cart).map(([pId, qty]) => {
                        const prod = products.find((p) => p.product_id === pId);
                        if (!prod) return null;
                        return (
                          <tr key={pId}>
                            <td>
                              <div style={{ fontWeight: 500 }}>{prod.name}</div>
                              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>ID: {pId}</div>
                            </td>
                            <td>
                              <span className={`product-badge badge-${prod.type.toLowerCase()}`} style={{ margin: 0 }}>
                                {prod.type}
                              </span>
                            </td>
                            <td style={{ textAlign: 'center' }}>
                              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.5rem' }}>
                                <button className="btn btn-secondary" style={{ padding: '0.2rem', width: 'auto' }} onClick={() => updateCartQty(pId, qty - 1)}>
                                  <Minus size={12} />
                                </button>
                                <span style={{ width: '20px', fontWeight: 600 }}>{qty}</span>
                                <button className="btn btn-secondary" style={{ padding: '0.2rem', width: 'auto' }} onClick={() => updateCartQty(pId, qty + 1)}>
                                  <Plus size={12} />
                                </button>
                              </div>
                            </td>
                            <td>${prod.price.toFixed(2)}</td>
                            <td style={{ textAlign: 'right', fontWeight: 600 }}>${(prod.price * qty).toFixed(2)}</td>
                            <td style={{ textAlign: 'center' }}>
                              <button className="btn btn-danger" style={{ padding: '0.3rem', width: 'auto' }} onClick={() => removeFromCart(pId)}>
                                <Trash2 size={12} />
                              </button>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>

                  {/* Checkout settings and parameters */}
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
                    
                    {/* Delivery & Discount Strategies */}
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                      <h3 style={{ fontSize: '0.95rem', fontWeight: 600, borderBottom: '1px solid var(--card-border)', paddingBottom: '0.25rem' }}>
                        Delivery & Promotion Rules
                      </h3>
                      
                      <div className="form-group">
                        <label className="form-label">Delivery Service Strategy (Polymorphism)</label>
                        <select className="form-select" value={deliveryMethod} onChange={(e) => setDeliveryMethod(e.target.value)}>
                          <option value="standard">Standard Delivery ($5.00 / 5 days)</option>
                          <option value="express">Express Delivery ($15.00 / 2 days)</option>
                          <option value="same_day">Same Day Delivery ($30.00 / Same Day)</option>
                        </select>
                      </div>

                      <div className="form-group">
                        <label className="form-label">Promotional Discount Strategy (Polymorphism)</label>
                        <select className="form-select" value={discountCode} onChange={(e) => setDiscountCode(e.target.value)}>
                          <option value="">No Promotional Discount</option>
                          {discounts.map((d) => (
                            <option key={d.code} value={d.code}>
                              {d.code} ({d.type.replace("Discount", "")})
                            </option>
                          ))}
                        </select>
                        <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '0.3rem' }}>
                          Percentage, Fixed Amount, Buy One Get One (BOGO Mug), or Seasonal thresholds.
                        </div>
                      </div>
                    </div>

                    {/* Payment Strategy Selection */}
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                      <h3 style={{ fontSize: '0.95rem', fontWeight: 600, borderBottom: '1px solid var(--card-border)', paddingBottom: '0.25rem' }}>
                        Payment Strategy
                      </h3>

                      <div className="form-group">
                        <label className="form-label">Payment Method Abstraction</label>
                        <select className="form-select" value={paymentMethod} onChange={(e) => setPaymentMethod(e.target.value)}>
                          <option value="wallet_balance">Customer Wallet Balance (Encapsulated)</option>
                          <option value="credit_card">Credit Card (Simulated Auth)</option>
                          <option value="bank_transfer">Bank Wire Transfer (Simulated Clearance)</option>
                          <option value="digital_wallet">Digital Wallet / Tokenized (Simulated Wallet)</option>
                        </select>
                      </div>

                      {/* Payment method fields */}
                      {paymentMethod === "credit_card" && (
                        <div style={{ display: 'flex', gap: '0.5rem' }}>
                          <input 
                            type="text" 
                            className="form-input" 
                            placeholder="Card Number" 
                            value={paymentDetails.card_number}
                            onChange={(e) => setPaymentDetails(prev => ({ ...prev, card_number: e.target.value }))}
                          />
                          <input 
                            type="text" 
                            className="form-input" 
                            placeholder="Holder Name" 
                            value={paymentDetails.card_holder}
                            onChange={(e) => setPaymentDetails(prev => ({ ...prev, card_holder: e.target.value }))}
                          />
                        </div>
                      )}
                      
                      {paymentMethod === "bank_transfer" && (
                        <div style={{ display: 'flex', gap: '0.5rem' }}>
                          <input 
                            type="text" 
                            className="form-input" 
                            placeholder="Bank Name" 
                            value={paymentDetails.bank_name}
                            onChange={(e) => setPaymentDetails(prev => ({ ...prev, bank_name: e.target.value }))}
                          />
                          <input 
                            type="text" 
                            className="form-input" 
                            placeholder="Account Number" 
                            value={paymentDetails.account_number}
                            onChange={(e) => setPaymentDetails(prev => ({ ...prev, account_number: e.target.value }))}
                          />
                        </div>
                      )}

                      {paymentMethod === "digital_wallet" && (
                        <div style={{ display: 'flex', gap: '0.5rem' }}>
                          <select 
                            className="form-select" 
                            value={paymentDetails.provider}
                            onChange={(e) => setPaymentDetails(prev => ({ ...prev, provider: e.target.value }))}
                          >
                            <option value="PayPal">PayPal</option>
                            <option value="ApplePay">Apple Pay</option>
                            <option value="GooglePay">Google Pay</option>
                          </select>
                          <input 
                            type="text" 
                            className="form-input" 
                            placeholder="Wallet ID / Email" 
                            value={paymentDetails.wallet_id}
                            onChange={(e) => setPaymentDetails(prev => ({ ...prev, wallet_id: e.target.value }))}
                          />
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Calculations breakdown list */}
                  {breakdown && (
                    <div className="checkout-summary" style={{ background: 'rgba(255,255,255,0.01)', padding: '1rem', borderRadius: '8px', border: '1px solid var(--card-border)' }}>
                      <div className="summary-row">
                        <span>Product Subtotal</span>
                        <span>${breakdown.subtotal.toFixed(2)}</span>
                      </div>
                      <div className="summary-row">
                        <span>Shipping Cost ({deliveryMethod})</span>
                        <span>{breakdown.shipping === 0 ? "FREE" : `$${breakdown.shipping.toFixed(2)}`}</span>
                      </div>
                      <div className="summary-row">
                        <span>Government Tax (10% standard)</span>
                        <span>${breakdown.tax.toFixed(2)}</span>
                      </div>
                      {breakdown.customer_discount > 0 && (
                        <div className="summary-row discount-applied">
                          <span>Customer Membership Discount ({activeCustomer?.membership_level})</span>
                          <span>-${breakdown.customer_discount.toFixed(2)}</span>
                        </div>
                      )}
                      {breakdown.promo_discount > 0 && (
                        <div className="summary-row discount-applied">
                          <span>Promotional Code Discount ({discountCode})</span>
                          <span>-${breakdown.promo_discount.toFixed(2)}</span>
                        </div>
                      )}
                      {breakdown.additional_charges > 0 && (
                        <div className="summary-row">
                          <span>Physical Packaging Surcharge</span>
                          <span>${breakdown.additional_charges.toFixed(2)}</span>
                        </div>
                      )}
                      <div className="summary-row total">
                        <span>Final Order Amount</span>
                        <span>${breakdown.final_amount.toFixed(2)}</span>
                      </div>
                    </div>
                  )}

                  {/* Error messaging */}
                  {errorMessage && (
                    <div style={{ background: 'rgba(239, 68, 68, 0.15)', border: '1px solid rgba(239, 68, 68, 0.2)', color: '#fca5a5', padding: '0.75rem', borderRadius: '6px', display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.85rem' }}>
                      <AlertTriangle size={16} />
                      <div><strong>Domain Exception Blocked:</strong> {errorMessage}</div>
                    </div>
                  )}

                  <div style={{ display: 'flex', gap: '1rem' }}>
                    <button className="btn btn-secondary" style={{ width: '200px' }} onClick={clearCart}>
                      Clear Cart
                    </button>
                    <button className="btn btn-primary" disabled={isSubmitting} onClick={handlePlaceOrder}>
                      {isSubmitting ? "Executing Checkout..." : "Place Order & Process Payment"} <ArrowRight size={16} />
                    </button>
                  </div>
                </div>
              )}
            </section>
          )}

          {activeTab === "orders" && (
            <section className="glass-panel">
              <h2 className="section-title"><FileText size={20} color="var(--primary)" /> Placed Orders</h2>
              {orders.length === 0 ? (
                <div style={{ padding: '3rem', textAlign: 'center', color: 'var(--text-secondary)' }}>
                  <FileText size={48} style={{ opacity: 0.3, marginBottom: '1rem' }} />
                  <p>No orders placed yet. Add items and complete checkout to see orders here.</p>
                </div>
              ) : (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
                  {orders.map((ord) => (
                    <div key={ord.order_id} className="active-order-item">
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', borderBottom: '1px solid var(--card-border)', paddingBottom: '0.5rem' }}>
                        <div>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                            <span style={{ fontWeight: 600, color: 'var(--primary)' }}>{ord.order_id}</span>
                            <span className={`order-badge-status status-${ord.status.toLowerCase()}`}>{ord.status}</span>
                          </div>
                          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '0.2rem' }}>
                            Placed by: <strong>{ord.customer_name}</strong> ({ord.customer_membership})
                          </div>
                        </div>
                        {ord.invoice && (
                          <div style={{ textAlign: 'right', fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                            Invoice: <strong>{ord.invoice.invoice_id}</strong>
                            <p style={{ fontWeight: 600, color: 'var(--text-primary)', fontSize: '0.85rem' }}>Total: ${ord.invoice.final_amount.toFixed(2)}</p>
                          </div>
                        )}
                      </div>

                      {/* Items */}
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
                        {ord.items.map((item, index) => (
                          <div key={index} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                            <span>{item.name} × {item.quantity}</span>
                            <span>${(item.price_at_purchase * item.quantity).toFixed(2)}</span>
                          </div>
                        ))}
                      </div>

                      <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', display: 'flex', gap: '0.75rem', background: 'rgba(255,255,255,0.01)', padding: '0.4rem', borderRadius: '4px' }}>
                        {ord.delivery_method && <span>Delivery: {ord.delivery_method}</span>}
                        {ord.applied_discount_code && <span>Promo: {ord.applied_discount_code}</span>}
                        {ord.payment_transaction && <span>Payment: {ord.payment_transaction.method}</span>}
                      </div>

                      {/* Refund Log Info */}
                      {ord.refund && (
                        <div style={{ fontSize: '0.75rem', color: 'var(--secondary)', border: '1px solid rgba(168, 85, 247, 0.2)', background: 'rgba(168, 85, 247, 0.05)', padding: '0.4rem', borderRadius: '4px' }}>
                          Refunded: {ord.refund.refund_id} for ${ord.refund.refund_amount.toFixed(2)} on {new Date(ord.refund.refund_date).toLocaleDateString()}
                        </div>
                      )}

                      {/* State Transition Actions */}
                      <div style={{ borderTop: '1px solid var(--card-border)', paddingTop: '0.5rem', marginTop: '0.25rem' }}>
                        <div style={{ fontSize: '0.75rem', fontWeight: 500, color: 'var(--text-secondary)', marginBottom: '0.3rem' }}>
                          Trigger State Transition (Encapsulated State Machine)
                        </div>
                        <div className="order-controls">
                          <button 
                            className="btn btn-secondary btn-ctrl"
                            disabled={ord.status !== "PAID"}
                            onClick={() => handleTransition(ord.order_id, "process")}
                          >
                            Process
                          </button>
                          <button 
                            className="btn btn-secondary btn-ctrl"
                            disabled={ord.status !== "PROCESSING"}
                            onClick={() => handleTransition(ord.order_id, "ship")}
                          >
                            Ship
                          </button>
                          <button 
                            className="btn btn-secondary btn-ctrl"
                            disabled={ord.status !== "SHIPPED"}
                            onClick={() => handleTransition(ord.order_id, "deliver")}
                          >
                            Deliver
                          </button>
                          <button 
                            className="btn btn-danger btn-ctrl"
                            disabled={["SHIPPED", "DELIVERED", "CANCELLED", "REFUNDED"].includes(ord.status)}
                            onClick={() => handleTransition(ord.order_id, "cancel")}
                          >
                            Cancel
                          </button>
                          <button 
                            className="btn btn-danger btn-ctrl"
                            disabled={!["PAID", "PROCESSING", "SHIPPED", "DELIVERED"].includes(ord.status) || ord.refund !== null}
                            onClick={() => handleTransition(ord.order_id, "refund")}
                          >
                            Refund
                          </button>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>
          )}

          {activeTab === "architecture" && (
            <section className="glass-panel">
              <h2 className="section-title"><BookOpen size={20} color="var(--primary)" /> OOP Principles & Architecture</h2>
              <div className="arch-grid">
                
                {/* UML Structure Diagrams */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                  <div className="uml-box">
                    <div className="uml-header">Composition Relationship</div>
                    <div className="uml-section">
                      <div className="uml-title">Order (Owner)</div>
                      <div className="uml-line">- _items: OrderItem[]</div>
                      <div className="uml-line">+ confirm()</div>
                      <div className="uml-line">+ cancel()</div>
                    </div>
                    <div className="uml-relation">◆ (Owns lifetime)</div>
                    <div className="uml-section">
                      <div className="uml-title">OrderItem (Part)</div>
                      <div className="uml-line">- product: Product</div>
                      <div className="uml-line">- quantity: int</div>
                      <div className="uml-line">+ get_subtotal()</div>
                    </div>
                  </div>

                  <div className="uml-box">
                    <div className="uml-header">Association Relationship</div>
                    <div className="uml-section">
                      <div className="uml-title">Customer</div>
                      <div className="uml-line">+ name: str</div>
                      <div className="uml-line">+ wallet_balance: float</div>
                    </div>
                    <div className="uml-relation">───── (References) ─────</div>
                    <div className="uml-section">
                      <div className="uml-title">Order</div>
                      <div className="uml-line">- _customer: Customer</div>
                    </div>
                  </div>

                  <div className="uml-box">
                    <div className="uml-header">Aggregation Relationship</div>
                    <div className="uml-section">
                      <div className="uml-title">Store</div>
                      <div className="uml-line">- _products: Product[]</div>
                      <div className="uml-line">+ register_product()</div>
                    </div>
                    <div className="uml-relation">◇ (Independent catalog)</div>
                    <div className="uml-section">
                      <div className="uml-title">Product</div>
                      <div className="uml-line">+ name: str</div>
                      <div className="uml-line">+ base_price: float</div>
                    </div>
                  </div>
                </div>

                {/* Explanation Details */}
                <div className="explanation-card">
                  <div className="explanation-item">
                    <h4>1. Encapsulation (State Protection)</h4>
                    <p>
                      The internal state of `Order` (`status`, `items`, `totalAmount`) cannot be modified directly from outside. 
                      Changes are strictly guarded by operations like `confirm()`, `pay()`, `ship()`, `deliver()`, and `cancel()`. 
                      Invalid state modifications (e.g., trying to cancel a DELIVERED order) throw custom domain exceptions which are nicely caught and logged.
                    </p>
                  </div>
                  <div className="explanation-item">
                    <h4>2. Abstraction (Decoupled Design)</h4>
                    <p>
                      The checkout system interacts with abstractions rather than implementations. 
                      `PaymentMethod`, `DeliveryMethod`, and `Discount` are abstract bases. 
                      The checkout flow doesn't know the specifics of how credit cards process or how standard shipping calculates time—it just invokes the high-level API.
                    </p>
                  </div>
                  <div className="explanation-item">
                    <h4>3. Inheritance (Hierarchical Behavior)</h4>
                    <p>
                      We establish clean inheritance branches:
                      `Product` splits into `PhysicalProduct` (handles weight/dimensions/stock), `DigitalProduct` (handles download link), and `SubscriptionProduct` (handles billing period). 
                      Similarly, `Customer` branches into `Regular`, `Premium`, and `Business` to isolate membership-specific logic.
                    </p>
                  </div>
                  <div className="explanation-item">
                    <h4>4. Polymorphism (No Type-Checking)</h4>
                    <p>
                      Business rules are applied dynamically without type checks (e.g., `isinstance(product, PhysicalProduct)`). 
                      Pricing, discount rates, shipping costs, and payment execution resolve dynamically at runtime via overriding methods like `calculatePrice()`, `calculateShippingCost()`, and `applyDiscount()`.
                    </p>
                  </div>
                </div>

              </div>
            </section>
          )}

        </main>

        {/* Right Side: Active Customer & Console Event logs */}
        <aside style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          
          {/* Active Customer profile panel */}
          <section className="glass-panel">
            <h2 className="section-title"><UserIcon size={18} color="var(--primary)" /> Customer Wallet Context</h2>
            
            <div className="form-group">
              <label className="form-label">Select Simulated Active Customer</label>
              <select className="form-select" value={activeCustomerId} onChange={(e) => setActiveCustomerId(e.target.value)}>
                {customers.map((c) => (
                  <option key={c.user_id} value={c.user_id}>
                    {c.name} ({c.membership_level})
                  </option>
                ))}
              </select>
            </div>

            {activeCustomer && (
              <div className="customer-profile">
                <div className="profile-avatar">
                  {activeCustomer.name.split(" ").map(n => n[0]).join("").substring(0,2)}
                </div>
                <div className="profile-details">
                  <div className="profile-name">{activeCustomer.name}</div>
                  <div className="profile-meta">
                    <span style={{ color: activeCustomer.membership_level === 'Regular' ? 'var(--text-secondary)' : activeCustomer.membership_level === 'Premium' ? 'var(--primary)' : 'var(--secondary)', fontWeight: 600 }}>
                      {activeCustomer.membership_level}
                    </span>
                    <span>Disc: {activeCustomer.discount_rate * 100}%</span>
                  </div>
                </div>
              </div>
            )}

            {activeCustomer && (
              <div style={{ background: 'rgba(10, 12, 16, 0.5)', padding: '1rem', borderRadius: '6px', border: '1px solid var(--card-border)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
                  <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Wallet Balance:</span>
                  <span style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--success)' }}>
                    ${activeCustomer.wallet_balance.toFixed(2)}
                  </span>
                </div>

                <div className="form-group" style={{ marginBottom: '0.5rem' }}>
                  <div style={{ display: 'flex', gap: '0.4rem' }}>
                    <input 
                      type="number" 
                      className="form-input" 
                      style={{ flexGrow: 1 }} 
                      value={depositAmount} 
                      onChange={(e) => setDepositAmount(e.target.value)}
                      placeholder="Amount"
                    />
                    <button className="btn btn-secondary btn-ctrl" style={{ width: '70px' }} onClick={handleWalletDeposit}>
                      Deposit
                    </button>
                    <button className="btn btn-danger btn-ctrl" style={{ width: '70px' }} onClick={handleWalletDeduct}>
                      Deduct
                    </button>
                  </div>
                </div>
              </div>
            )}
          </section>

          {/* Event Simulation Console Logs */}
          <section className="glass-panel console-panel">
            <div className="console-header">
              <h2 className="section-title" style={{ margin: 0 }}><Terminal size={18} color="var(--primary)" /> Simulation Console</h2>
              <span style={{ fontSize: '0.7rem', background: 'rgba(255,255,255,0.05)', padding: '0.2rem 0.4rem', borderRadius: '4px', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                PORT 8000
              </span>
            </div>

            <div className="console-body">
              {logs.length === 0 ? (
                <div style={{ color: 'var(--text-muted)', textAlign: 'center', padding: '2rem 0' }}>
                  Console initialized. Logs will stream here...
                </div>
              ) : (
                logs.map((log, idx) => (
                  <div key={idx} className={`log-entry ${log.is_error ? "error" : log.event_type.toLowerCase()}`}>
                    <div className="log-header">
                      <span>[{log.event_type}]</span>
                      <span>{formatTime(log.timestamp)}</span>
                    </div>
                    <div className="log-msg">{log.message}</div>
                    {log.details && Object.keys(log.details).length > 0 && (
                      <pre style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginTop: '0.2rem', overflowX: 'auto', background: 'rgba(0,0,0,0.2)', padding: '0.25rem', borderRadius: '3px' }}>
                        {JSON.stringify(log.details, null, 2)}
                      </pre>
                    )}
                  </div>
                ))
              )}
              <div ref={consoleEndRef} />
            </div>
          </section>

        </aside>
      </div>
    </div>
  );
}
