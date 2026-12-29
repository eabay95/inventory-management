const $ = (id) => document.getElementById(id);

let products = [];
let lowStockOnly = false;
let searchTimer;
let messageTimer;
let productRequestId = 0;

const currency = new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD"
});

// -------------------------
// API client
// -------------------------

async function api(endpoint, options = {}) {
    const response = await fetch(`/api${endpoint}`, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...options.headers
        }
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.error || "Request failed");
    }

    return data;
}

// -------------------------
// Notifications
// -------------------------

function showMessage(text, type = "success") {
    const message = $("message");

    clearTimeout(messageTimer);

    message.textContent = text;
    message.className = `message ${type}`;
    message.hidden = false;

    messageTimer = setTimeout(() => {
        message.hidden = true;
    }, 5000);
}

// -------------------------
// Server health
// -------------------------

async function checkHealth() {
    const status = $("connection-status");

    try {
        await api("/health");

        status.textContent = "● Server connected";
        status.className = "connection-status online";
    } catch {
        status.textContent = "● Server unavailable";
        status.className = "connection-status offline";
    }
}

// -------------------------
// Statistics
// -------------------------

async function loadStatistics() {
    const stats = await api("/statistics");

    $("total-products").textContent = stats.total_products;
    $("total-units").textContent =
        stats.total_units.toLocaleString();

    $("total-value").textContent =
        currency.format(stats.total_value);

    $("low-stock-count").textContent =
        stats.low_stock_count;
}

// -------------------------
// Category filters
// -------------------------

async function loadCategories() {
    const categories = await api("/categories");
    const select = $("category-filter");
    const current = select.value;

    select.replaceChildren(
        new Option("All Categories", "")
    );

    categories.forEach(category => {
        select.add(new Option(category, category));
    });

    select.value = categories.includes(current)
        ? current
        : "";
}

// -------------------------
// Product table
// -------------------------

async function loadProducts() {
    const requestId = ++productRequestId;
    const params = new URLSearchParams();

    const search = $("search-input").value.trim();
    const category = $("category-filter").value;

    if (search) params.set("search", search);
    if (category) params.set("category", category);

    const result = await api(`/products?${params}`);

    if (requestId !== productRequestId) return;

    products = result;

    const filtered = lowStockOnly
        ? products.filter(product => product.low_stock)
        : products;

    renderProducts(filtered);
}

function addCell(row, value) {
    const cell = document.createElement("td");

    cell.textContent = value;
    row.appendChild(cell);

    return cell;
}

function createButton(text, className, callback) {
    const button = document.createElement("button");

    button.type = "button";
    button.textContent = text;
    button.className = `btn small ${className}`;
    button.addEventListener("click", callback);

    return button;
}

function createBadge(text, className) {
    const badge = document.createElement("span");

    badge.textContent = text;
    badge.className = `badge ${className}`;

    return badge;
}

function renderEmpty(body, message, columns) {
    const row = document.createElement("tr");
    const cell = addCell(row, message);

    cell.colSpan = columns;
    cell.className = "empty";

    body.appendChild(row);
}

function renderProducts(items) {
    const body = $("products-body");

    body.replaceChildren();

    if (!items.length) {
        renderEmpty(body, "No products found", 8);
        return;
    }

    items.forEach(product => {
        const row = document.createElement("tr");

        addCell(row, product.sku);
        addCell(row, product.name);
        addCell(row, product.category);
        addCell(row, currency.format(product.price));
        addCell(row, product.quantity);
        addCell(row, currency.format(product.total_value));

        const statusCell = addCell(row, "");

        if (product.quantity === 0) {
            statusCell.appendChild(
                createBadge("Out of Stock", "out-of-stock")
            );
        } else if (product.low_stock) {
            statusCell.appendChild(
                createBadge("Low Stock", "low-stock")
            );
        } else {
            statusCell.appendChild(
                createBadge("In Stock", "in-stock")
            );
        }

        const actionCell = addCell(row, "");
        const actions = document.createElement("div");

        actions.className = "actions";

        actions.append(
            createButton("Edit", "secondary", () => {
                openProductModal(product);
            }),

            createButton("Stock", "primary", () => {
                openStockModal(product);
            }),

            createButton("Delete", "danger", () => {
                deleteProduct(product);
            })
        );

        actionCell.appendChild(actions);
        body.appendChild(row);
    });
}

// -------------------------
// Product dialog
// -------------------------

function openProductModal(product = null) {
    $("product-form").reset();

    $("product-modal-title").textContent = product
        ? "Edit Product"
        : "Add Product";

    $("product-id").value = product?.id ?? "";
    $("product-name").value = product?.name ?? "";
    $("product-sku").value = product?.sku ?? "";
    $("product-category").value = product?.category ?? "";
    $("product-price").value = product?.price ?? "";
    $("product-quantity").value = product?.quantity ?? 0;
    $("product-reorder").value = product?.reorder_level ?? 5;

    $("quantity-field").hidden = Boolean(product);
    $("product-quantity").disabled = Boolean(product);

    $("product-modal").showModal();
}

async function saveProduct(event) {
    event.preventDefault();

    const id = $("product-id").value;

    const data = {
        name: $("product-name").value.trim(),
        sku: $("product-sku").value.trim(),
        category: $("product-category").value.trim(),
        price: Number($("product-price").value),
        reorder_level: Number($("product-reorder").value)
    };

    if (!id) {
        data.quantity = Number($("product-quantity").value);
    }

    const submit = event.submitter;
    if (submit) submit.disabled = true;

    try {
        await api(id ? `/products/${id}` : "/products", {
            method: id ? "PUT" : "POST",
            body: JSON.stringify(data)
        });

        $("product-modal").close();

        showMessage(
            id ? "Product updated" : "Product created"
        );

        await refreshDashboard();
    } catch (error) {
        if ($("product-modal").open) {
            alert(error.message);
        } else {
            showMessage(error.message, "error");
        }
    } finally {
        if (submit) submit.disabled = false;
    }
}

// -------------------------
// Delete product
// -------------------------

async function deleteProduct(product) {
    const confirmed = confirm(
        `Delete "${product.name}"?`
    );

    if (!confirmed) return;

    try {
        await api(`/products/${product.id}`, {
            method: "DELETE"
        });

        showMessage("Product deleted");
        await refreshDashboard();
    } catch (error) {
        showMessage(error.message, "error");
    }
}

// -------------------------
// Stock adjustments
// -------------------------

function openStockModal(product) {
    $("stock-form").reset();

    $("stock-product-id").value = product.id;

    $("stock-product-name").textContent =
        `${product.name} · Current stock: ${product.quantity}`;

    $("stock-quantity").value = 1;

    $("stock-modal").showModal();
}

async function saveStockAdjustment(event) {
    event.preventDefault();

    const id = $("stock-product-id").value;

    const data = {
        transaction_type: $("stock-type").value,
        quantity: Number($("stock-quantity").value),
        note: $("stock-note").value.trim()
    };

    const submit = event.submitter;
    if (submit) submit.disabled = true;

    try {
        await api(`/products/${id}/stock`, {
            method: "POST",
            body: JSON.stringify(data)
        });

        $("stock-modal").close();

        showMessage("Stock adjusted successfully");

        await refreshDashboard();
    } catch (error) {
        if ($("stock-modal").open) {
            alert(error.message);
        } else {
            showMessage(error.message, "error");
        }
    } finally {
        if (submit) submit.disabled = false;
    }
}

// -------------------------
// Transaction history
// -------------------------

async function loadTransactions() {
    const transactions = await api("/transactions");
    const body = $("transactions-body");

    body.replaceChildren();

    if (!transactions.length) {
        renderEmpty(body, "No transactions found", 5);
        return;
    }

    transactions.forEach(transaction => {
        const row = document.createElement("tr");

        addCell(row, transaction.product_name);

        const typeCell = addCell(row, "");
        const isIncoming =
            transaction.transaction_type === "IN";

        typeCell.appendChild(
            createBadge(
                isIncoming ? "Stock In" : "Stock Out",
                isIncoming ? "stock-in" : "stock-out"
            )
        );

        addCell(
            row,
            `${isIncoming ? "+" : "−"}${transaction.quantity}`
        );

        addCell(row, transaction.note || "—");

        addCell(
            row,
            new Date(transaction.timestamp).toLocaleString()
        );

        body.appendChild(row);
    });
}

// -------------------------
// Dashboard refresh
// -------------------------

async function refreshDashboard() {
    await loadCategories();

    await Promise.all([
        loadStatistics(),
        loadProducts(),
        loadTransactions()
    ]);
}

async function handleError(action) {
    try {
        await action();
    } catch (error) {
        showMessage(error.message, "error");
    }
}

// -------------------------
// Event listeners
// -------------------------

$("add-product-btn").addEventListener("click", () => {
    openProductModal();
});

$("product-form").addEventListener("submit", saveProduct);

$("stock-form").addEventListener(
    "submit",
    saveStockAdjustment
);

$("search-input").addEventListener("input", () => {
    clearTimeout(searchTimer);

    searchTimer = setTimeout(() => {
        handleError(loadProducts);
    }, 300);
});

$("category-filter").addEventListener("change", () => {
    handleError(loadProducts);
});

$("low-stock-btn").addEventListener("click", () => {
    lowStockOnly = !lowStockOnly;

    $("low-stock-btn").setAttribute(
        "aria-pressed",
        String(lowStockOnly)
    );

    handleError(loadProducts);
});

$("refresh-transactions-btn").addEventListener(
    "click",
    () => handleError(loadTransactions)
);

document.querySelectorAll("[data-close]").forEach(button => {
    button.addEventListener("click", () => {
        $(button.dataset.close).close();
    });
});

// -------------------------
// Initialization
// -------------------------

async function initialize() {
    await checkHealth();
    await handleError(refreshDashboard);

    setInterval(checkHealth, 30000);
}

initialize();