document.getElementById("user-id").textContent = USER_ID;
document.getElementById("gateway-url").textContent = API_BASE;

// ---------- Tab navigation ----------
const tabs = document.querySelectorAll(".tab");
const views = document.querySelectorAll(".view");

tabs.forEach((tab) => {
  tab.addEventListener("click", () => {
    tabs.forEach((t) => t.classList.remove("active"));
    views.forEach((v) => v.classList.remove("active"));
    tab.classList.add("active");
    document.getElementById(`view-${tab.dataset.view}`).classList.add("active");

    if (tab.dataset.view === "cart") loadCart();
    if (tab.dataset.view === "orders") loadOrders();
  });
});

// ---------- Catalog ----------
async function loadProducts() {
  const grid = document.getElementById("product-grid");
  try {
    const res = await fetch(`${API_BASE}/products`);
    const products = await res.json();
    grid.innerHTML = products.map(renderProductCard).join("");

    grid.querySelectorAll(".btn-add").forEach((btn) => {
      btn.addEventListener("click", () => addToCart(Number(btn.dataset.id)));
    });
  } catch (err) {
    grid.innerHTML = `<p class="empty-note">Could not reach catalog-service. Is docker-compose running?</p>`;
  }
}

function renderProductCard(p) {
  const low = p.stock < 10;
  return `
    <div class="product-card">
      <div class="sku-row">
        <span>SKU-${String(p.id).padStart(4, "0")}</span>
        <span class="stock-tag ${low ? "low" : ""}">${p.stock} IN STOCK</span>
      </div>
      <p class="product-name">${p.name}</p>
      <div class="price-row">
        <span class="price">$${p.price.toFixed(2)}</span>
        <button class="btn-add" data-id="${p.id}">Add to cart</button>
      </div>
    </div>
  `;
}

// ---------- Cart ----------
async function addToCart(productId) {
  await fetch(`${API_BASE}/cart/${USER_ID}/add`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ product_id: productId, quantity: 1 }),
  });
  refreshCartCount();
}

async function refreshCartCount() {
  const res = await fetch(`${API_BASE}/cart/${USER_ID}`);
  const data = await res.json();
  const count = data.items.reduce((sum, i) => sum + i.quantity, 0);
  document.getElementById("cart-count").textContent = count;
}

async function loadCart() {
  const linesEl = document.getElementById("receipt-lines");
  const totalEl = document.getElementById("cart-total");
  const checkoutBtn = document.getElementById("checkout-btn");

  const [cartRes, productsRes] = await Promise.all([
    fetch(`${API_BASE}/cart/${USER_ID}`),
    fetch(`${API_BASE}/products`),
  ]);
  const cart = await cartRes.json();
  const products = await productsRes.json();
  const productMap = Object.fromEntries(products.map((p) => [p.id, p]));

  if (cart.items.length === 0) {
    linesEl.innerHTML = `<p class="empty-note">Cart is empty. Add something from the catalog.</p>`;
    totalEl.textContent = "$0.00";
    checkoutBtn.disabled = true;
    return;
  }

  let total = 0;
  linesEl.innerHTML = cart.items
    .map((item) => {
      const product = productMap[item.product_id];
      const lineTotal = product.price * item.quantity;
      total += lineTotal;
      return `
        <div class="receipt-row">
          <span>${product.name}</span>
          <span>x${item.quantity}</span>
          <span>$${lineTotal.toFixed(2)}</span>
        </div>
      `;
    })
    .join("");

  totalEl.textContent = `$${total.toFixed(2)}`;
  checkoutBtn.disabled = false;
}

document.getElementById("checkout-btn").addEventListener("click", placeOrder);

async function placeOrder() {
  const statusEl = document.getElementById("checkout-status");
  const btn = document.getElementById("checkout-btn");
  statusEl.textContent = "Processing payment...";
  statusEl.className = "status-msg";
  btn.disabled = true;

  const cartRes = await fetch(`${API_BASE}/cart/${USER_ID}`);
  const cart = await cartRes.json();
  const items = cart.items.map((i) => ({ product_id: i.product_id, quantity: i.quantity }));

  try {
    const res = await fetch(`${API_BASE}/orders`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: USER_ID, items }),
    });

    if (!res.ok) throw new Error("Order failed");
    const order = await res.json();

    await fetch(`${API_BASE}/cart/${USER_ID}/clear`, { method: "DELETE" });

    statusEl.textContent = `Order #${order.order_id} confirmed — txn ${order.transaction_id.slice(0, 8)}`;
    statusEl.className = "status-msg success";
    refreshCartCount();
    loadCart();
  } catch (err) {
    statusEl.textContent = "Payment or order failed. Check that all services are running.";
    statusEl.className = "status-msg error";
    btn.disabled = false;
  }
}

// ---------- Orders ----------
async function loadOrders() {
  const listEl = document.getElementById("orders-list");
  try {
    const res = await fetch(`${API_BASE}/orders`);
    const orders = await res.json();

    if (orders.length === 0) {
      listEl.innerHTML = `<p class="empty-note">No orders yet. Place one from your cart.</p>`;
      return;
    }

    listEl.innerHTML = orders
      .slice()
      .reverse()
      .map(
        (o) => `
      <div class="order-card">
        <div class="order-card-head">
          <span>ORDER #${o.order_id}</span>
          <span class="order-status">${o.payment_status}</span>
        </div>
        <div class="order-total">$${o.total.toFixed(2)}</div>
      </div>
    `
      )
      .join("");
  } catch (err) {
    listEl.innerHTML = `<p class="empty-note">Could not reach order-service.</p>`;
  }
}

// ---------- Init ----------
loadProducts();
refreshCartCount();
