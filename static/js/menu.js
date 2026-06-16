// Initialize cart from LocalStorage to persist across reloads
let cart = JSON.parse(localStorage.getItem('artisan_cart')) || {};
let allItems = [];
let currentCategory = 'All';

// Initial Load
document.addEventListener('DOMContentLoaded', () => {
    loadMenu();
    updateCart();
});

async function loadMenu() {
    const menuContainer = document.getElementById('menuContainer');
    const fallbackItems = [
        {
            id: 1,
            name: "Wagyu Ribeye Steak",
            description: "28-day dry-aged Wagyu beef, served with garlic herb butter and rosemary.",
            price: 85.00,
            category: "Steak",
            image: "https://images.unsplash.com/photo-1544025162-d76694265947?auto=format&fit=crop&w=800&q=80"
        },
        {
            id: 2,
            name: "Truffle Tagliatelle",
            description: "Handmade pasta tossed in a rich black truffle cream sauce with aged parmesan.",
            price: 32.00,
            category: "Pasta",
            image: "https://images.unsplash.com/photo-1473093295043-cdd812d0e601?auto=format&fit=crop&w=800&q=80"
        },
        {
            id: 3,
            name: "Pan-Seared Salmon",
            description: "Wild-caught Atlantic salmon on a bed of asparagus and lemon butter glaze.",
            price: 45.00,
            category: "Seafood",
            image: "https://images.unsplash.com/photo-1485921325833-c519f76c4927?auto=format&fit=crop&w=800&q=80"
        },
        {
            id: 4,
            name: "Dark Chocolate Fondant",
            description: "Warm molten chocolate cake served with Madagascar vanilla bean gelato.",
            price: 18.00,
            category: "Dessert",
            image: "https://images.unsplash.com/photo-1579954115545-a95591f28bfc?auto=format&fit=crop&w=800&q=80"
        }
    ];

    try {
        const response = await fetch('/api/menu');
        if (!response.ok) {
            throw new Error('Failed to fetch menu');
        }
        allItems = await response.json();
    } catch (error) {
        console.error('Error fetching menu:', error);
        allItems = fallbackItems;
        menuContainer.innerHTML = '<div class="col text-center text-warning">Failed to load live menu, showing sample dishes.</div>';
    }

    renderCategories();
    applyFilters();
}

function renderCategories() {
    const categories = ['All', ...new Set(allItems.map(item => item.category).filter(Boolean))];
    const catContainer = document.getElementById('categoryContainer');
    catContainer.innerHTML = categories.map(cat => `
        <button type="button" class="btn btn-gold-outline ${cat === currentCategory ? 'active' : ''}" onclick="filterByCategory('${cat.replace(/'/g, "\\'")}', this)">${cat}</button>
    `).join('');
}

function filterByCategory(category, btnElement) {
    currentCategory = category;
    document.querySelectorAll('#categoryContainer button').forEach(b => b.classList.remove('active'));
    if (btnElement) btnElement.classList.add('active');
    applyFilters();
}

function applyFilters() {
    const searchTerm = document.getElementById('searchInput').value.toLowerCase();
    const filteredItems = allItems.filter(item => {
        const matchesSearch = item.name.toLowerCase().includes(searchTerm) || 
                              (item.description && item.description.toLowerCase().includes(searchTerm));
        const matchesCategory = currentCategory === 'All' || item.category === currentCategory;
        return matchesSearch && matchesCategory;
    });
    renderMenu(filteredItems);
}

function renderMenu(items) {
    const menuContainer = document.getElementById('menuContainer');
    menuContainer.innerHTML = '';

    if (items.length === 0) {
        menuContainer.innerHTML = '<div class="col text-center text-muted">No dishes found.</div>';
        return;
    }

    items.forEach(item => {
        const imageUrl = item.image
    ? `/static/uploads/${item.image}`
    : "https://images.unsplash.com/photo-1414235077428-338989a2e8c0?auto=format&fit=crop&w=800&q=80";
        const cardHtml = `
            <div class="col">
                <div class="card h-100">
                    <div class="card-img-wrapper">
                        <img src="${imageUrl}" class="card-img-top" alt="${item.name}">
                    </div>
                    <div class="card-body d-flex flex-column">
                        <h5 class="card-title">${item.name}</h5>
                        <p class="card-text">${item.description || ''}</p>
                        <div class="price-row mt-auto">
                            <div class="menu-price">₹${parseFloat(item.price).toFixed(2)}</div>
                            <button class="btn-add" onclick="addToCart(${item.id}, '${item.name.replace(/'/g, "\\'")}', ${item.price})">+</button>
                        </div>
                    </div>
                </div>
            </div>
        `;
        menuContainer.innerHTML += cardHtml;
    });
}

function addToCart(id, name, price) {
    if (cart[id]) {
        cart[id].quantity++;
    } else {
        cart[id] = { id, name, price, quantity: 1 };
    }
    saveCart();
    updateCart();
    showToast(`${name} added to cart!`);
}

function saveCart() {
    localStorage.setItem('artisan_cart', JSON.stringify(cart));
}

function updateCart() {
    const cartItems = document.getElementById('cartItems');
    const cartCount = document.getElementById('cartCount');
    const checkoutBtn = document.getElementById('checkoutBtn');
    const cartSummary = document.getElementById('cartSummary');
    const items = Object.values(cart);
    cartCount.textContent = items.reduce((sum, item) => sum + item.quantity, 0);

    if (items.length === 0) {
        cartItems.innerHTML = '<p class="text-muted text-center">Your cart is empty</p>';
        cartSummary.style.display = 'none';
        checkoutBtn.disabled = true;
        return;
    }

    let html = '';
    let subtotal = 0;

    items.forEach(item => {
        const itemTotal = item.price * item.quantity;
        subtotal += itemTotal;

        html += `
            <div class="cart-item">
                <div class="cart-item-header d-flex justify-content-between align-items-center flex-wrap gap-3">
                    <div>
                        <div class="cart-item-name">${item.name}</div>
                        <div class="cart-item-price">₹${itemTotal.toFixed(2)}</div>
                    </div>
                    <div class="d-flex align-items-center gap-2">
                        <button class="btn btn-sm btn-outline-light" onclick="updateQuantity(${item.id}, -1)">−</button>
                        <span style="min-width: 30px; text-align: center;">${item.quantity}</span>
                        <button class="btn btn-sm btn-outline-light" onclick="updateQuantity(${item.id}, 1)">+</button>
                        <button class="btn btn-sm btn-danger" onclick="removeFromCart(${item.id})">Remove</button>
                    </div>
                </div>
            </div>
        `;
    });

    cartItems.innerHTML = html;
    const total = subtotal;
    document.getElementById('subtotal').textContent = `₹${subtotal.toFixed(2)}`;
    document.getElementById('total').textContent = `₹${total.toFixed(2)}`;
    cartSummary.style.display = 'block';
    checkoutBtn.disabled = false;
}

function updateQuantity(id, delta) {
    if (cart[id]) {
        cart[id].quantity += delta;
        if (cart[id].quantity <= 0) {
            delete cart[id];
        }
        saveCart();
        updateCart();
    }
}

function removeFromCart(id) {
    delete cart[id];
    saveCart();
    updateCart();
}

async function checkout() {
    const items = Object.values(cart);
    if (items.length === 0) {
        alert('Your cart is empty');
        return;
    }

    const subtotal = items.reduce((sum, item) => sum + (item.price * item.quantity), 0);
    const total = subtotal;

    try {
        const response = await fetch('/api/orders', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                table_no: tableNumber,
                items: items,
                total_amount: total
            })
        });

        const data = await response.json();
        if (data.success) {
            localStorage.removeItem('artisan_cart');
            window.location.href = `/success/${data.order_id}`;
        } else {
            alert('Error placing order: ' + data.message);
        }
    } catch (error) {
        console.error('Error:', error);
        alert('Server error while placing order.');
    }
}

function showToast(message) {
    const toast = document.createElement('div');
    toast.className = 'alert alert-dark alert-dismissible fade show border border-warning';
    toast.style.position = 'fixed';
    toast.style.bottom = '20px';
    toast.style.right = '20px';
    toast.style.maxWidth = '300px';
    toast.style.zIndex = '9999';
    toast.innerHTML = `
        <strong>Success!</strong> ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    document.body.appendChild(toast);
    setTimeout(() => { toast.remove(); }, 3000);
}
