# Smart Restaurant QR Ordering System

A complete modern restaurant web application built with **Flask, SQLite, HTML5, CSS3, Bootstrap 5, and JavaScript**.

## 🎯 Project Goal

Reduce customer waiting time in restaurants by enabling them to:
- Scan a QR code on their table
- Browse the menu on their mobile device  
- Place orders directly
- Allow restaurant owners to manage orders, menu, and tables in real-time

---

## 👥 User Roles

1. **Customer** - Orders food via QR code on table
2. **Admin/Owner** - Manages orders, menu items, and tables

---

## ✨ Features

### 👨‍🍳 Customer Side

- ✅ **QR Code Scanning** - Each table has unique URL (`/table/1`, `/table/2`, etc.)
- ✅ **Auto Table Detection** - No manual table entry needed
- ✅ **Mobile Responsive** - Beautiful design for all devices
- ✅ **Menu Display** - Browse items with images, names, descriptions, prices
- ✅ **Shopping Cart** - Add/remove items, adjust quantities
- ✅ **Order Summary** - Real-time price calculation with tax
- ✅ **Order Placement** - Submit orders with confirmation
- ✅ **Order Confirmation** - Get unique order number

### 👨‍💼 Admin Side

- ✅ **Secure Login** - Session-based authentication with password hashing
- ✅ **Modern Dashboard** - View all orders and statistics
- ✅ **Statistics Cards**:
  - Total Orders
  - Today's Orders
  - Revenue
  - Active Tables
- ✅ **Live Order List** - Display all incoming orders with details
- ✅ **Order Status Management** - Update order status (Pending → Preparing → Ready)
- ✅ **Menu Management** - Add, edit, delete menu items with images
- ✅ **Table Management** - Create/delete tables and generate QR codes
- ✅ **QR Code Generation** - Automatic QR generation for each table
- ✅ **QR Download** - Print or download QR codes

---

## 🏗️ Database Schema

### Tables

**admins**
- id (Primary Key)
- username
- password_hash

**restaurant_tables**
- id
- table_number
- created_at

**menu_items**
- id
- name
- description
- price
- image
- created_at

**orders**
- id
- table_no
- total_amount
- created_at
- status

**order_items**
- id
- order_id (Foreign Key)
- menu_item_id (Foreign Key)
- quantity
- price

---

## 📁 Folder Structure

```
restaurant-ordering/
│
├── app.py                      # Flask application & all routes
├── database.db                 # SQLite database (auto-created)
├── requirements.txt            # Python dependencies
│
├── static/
│   ├── css/
│   │   └── style.css          # Main styling
│   ├── js/
│   │   ├── menu.js            # Customer menu logic
│   │   ├── admin.js           # Admin menu management
│   │   └── tables.js          # Table management & QR
│   ├── images/                # Uploaded food images
│   └── qr/                    # Generated QR codes
│
├── templates/
│   ├── menu.html              # Customer menu page
│   ├── cart.html              # Shopping cart
│   ├── success.html           # Order confirmation
│   ├── login.html             # Admin login
│   ├── dashboard.html         # Admin dashboard
│   ├── manage_menu.html       # Menu management
│   ├── manage_tables.html     # Table management
│   ├── 404.html               # Error pages
│   └── 500.html
│
└── uploads/                   # User-uploaded files
```

---

## 🚀 Installation & Setup

### 1. Clone/Extract Project
```bash
cd c:\Users\NaveenKumar\Desktop\restaurent
```

### 2. Create Virtual Environment
```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run Application
```bash
python app.py
```

The app will start at: **http://localhost:5000**

---

## 📱 Pages & Routes

### Customer Pages

| Page | Route | Purpose |
|------|-------|---------|
| Menu | `/table/<id>` | Browse menu items |
| Cart | `/cart/<id>` | View shopping cart |
| Success | `/success/<id>` | Order confirmation |
| Login | `/login` | Admin login page |

### Admin Pages

| Page | Route | Purpose |
|------|-------|---------|
| Dashboard | `/dashboard` | View orders & stats |
| Menu Mgmt | `/menu-management` | Add/edit/delete items |
| Table Mgmt | `/table-management` | Create/delete tables & QR |

---

## 🔑 Default Login

```
Username: admin
Password: admin123
```

---

## 🔒 Security Features

- ✅ **Password Hashing** - Uses Werkzeug security
- ✅ **Session Authentication** - Secure admin sessions
- ✅ **Route Protection** - Admin routes require login
- ✅ **Input Validation** - All inputs validated
- ✅ **CSRF Protection Ready** - Can be enabled via Flask-WTF

---

## 📦 API Endpoints

### Menu
- `GET /api/menu` - Get all menu items

### Orders  
- `POST /api/orders` - Create new order
- `GET /api/orders/all` - Get all orders (admin)
- `PUT /api/orders/<id>/status` - Update order status

### Menu Items
- `POST /api/menu-items` - Add item (admin)
- `PUT /api/menu-items/<id>` - Update item (admin)
- `DELETE /api/menu-items/<id>` - Delete item (admin)

### Tables
- `POST /api/tables` - Create table (admin)
- `DELETE /api/tables/<id>` - Delete table (admin)
- `GET /api/tables/<id>/qr` - Generate QR code

---

## 🎨 Technology Stack

- **Backend**: Flask (Python)
- **Database**: SQLite3
- **Frontend**: HTML5, CSS3, Bootstrap 5, Vanilla JavaScript
- **QR Code**: python-qrcode, Pillow
- **Security**: Werkzeug (password hashing)

---

## 📊 Sample Menu Items

The app comes with 8 pre-loaded menu items:

1. Margherita Pizza - $8.99
2. Caesar Salad - $6.99
3. Spaghetti Carbonara - $10.99
4. Grilled Chicken Breast - $12.99
5. Fish Tacos - $9.99
6. Chocolate Cake - $5.99
7. Iced Tea - $2.99
8. Espresso - $2.49

---

## 🎯 Workflow

### Customer Journey
1. Customer scans QR code on table or visits `/table/1`
2. Browse menu items (auto-loaded from API)
3. Add items to cart with quantity selection
4. View cart with price calculation (including 10% tax)
5. Submit order with order details
6. See order confirmation page with Order #

### Admin Journey
1. Click "Dashboard" button (visible on customer pages)
2. Login with credentials
3. View dashboard with:
   - Statistics cards
   - Recent orders list
   - Order status updates
4. Navigate to:
   - **Orders**: View all orders
   - **Menu**: Add/edit/delete items
   - **Tables**: Create tables and generate QR codes

---

## 🔧 Configuration

Edit `app.py` to customize:

```python
app.secret_key = "restaurant_secret_2024"  # Change secret key
app.config['UPLOAD_FOLDER'] = 'uploads'    # Upload folder
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # Max file size
```

---

## 🚀 Future Enhancements

- [ ] Payment gateway integration (Stripe, PayPal)
- [ ] Email/SMS notifications for orders
- [ ] Real-time order notifications with WebSockets
- [ ] Kitchen display system (KDS)
- [ ] Customer ratings and reviews
- [ ] Loyalty program
- [ ] Advanced analytics and reports
- [ ] Multi-restaurant support
- [ ] Delivery tracking
- [ ] Promo codes and discounts

---

## 📝 License

This project is open source and available for personal and commercial use.

---

## 🤝 Support

For issues or questions, create an issue in the repository.

---

**Made with ❤️ for restaurants and food lovers**
