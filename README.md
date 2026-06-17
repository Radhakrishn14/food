# FoodHub Restaurant - Order Management System

A complete restaurant ordering application built with Flask and SQLAlchemy, featuring a customer-facing menu page and an admin dashboard for order management.

## Features

✨ **Customer Features:**
- Browse restaurant menu organized by categories
- Filter menu items by category
- Add items to cart with quantity selection
- Real-time cart updates with subtotal, tax, and total calculation
- Place orders with delivery details
- Order confirmation with order ID

📊 **Admin Dashboard:**
- View all orders in real-time
- Filter orders by status (Pending, Confirmed, Preparing, Ready, Delivered)
- Update order status
- View detailed order information
- Delete orders
- View order statistics and total revenue
- Auto-refresh every 10 seconds

## Technology Stack

- **Backend:** Flask (Python)
- **Database:** SQLite with SQLAlchemy ORM
- **Frontend:** HTML5, CSS3, Vanilla JavaScript
- **Architecture:** MVC (Model-View-Controller)

## Project Structure

```
restaurant-ordering/
│
├── app.py                 # Flask application & database models
├── requirements.txt       # Python dependencies
├── database.db           # SQLite database (auto-created)
│
├── templates/
│   ├── menu.html         # Customer menu & ordering page
│   └── dashboard.html    # Admin dashboard for order management
│
└── static/
    └── style.css         # Responsive styling
```

## Setup & Installation

### 1. Create Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Supabase
Menu items, orders, order items and tables are stored in Supabase. Admin login
still uses local SQLite. Set the following environment variables before running:

```bash
export SUPABASE_URL="https://<your-project>.supabase.co"
export SUPABASE_KEY="<your-service_role-key>"
```

The Supabase project must contain `menu_items`, `orders`, `order_items` and
`restaurant_tables` tables (matching the columns documented below).

### 4. Run Application
```bash
python app.py
```

The application will start at `http://localhost:5000`

## Usage

### Customer Interface
1. **Menu Page** (`/`): Browse menu items by category
2. **Add Items**: Select quantity and click "Add to Cart"
3. **Review Cart**: See items, prices, and totals
4. **Checkout**: Enter delivery details and place order
5. **Confirmation**: Receive order ID and confirmation message

### Admin Dashboard
1. **Dashboard Page** (`/dashboard`): View all orders and statistics
2. **Filter Orders**: Use tabs to filter by status
3. **Update Status**: Change order status using dropdown
4. **View Details**: Click "View Details" for full order information
5. **Manage Orders**: Delete orders as needed

## Database Schema

### MenuItem Table
- `id`: Primary key
- `name`: Item name
- `description`: Item description
- `price`: Item price
- `category`: Category (Pizza, Salads, Pasta, Beverages, Desserts)
- `availability`: Boolean flag

### Order Table
- `id`: Primary key
- `customer_name`: Customer name
- `customer_email`: Customer email
- `customer_phone`: Customer phone number
- `total_amount`: Order total
- `status`: Order status (Pending, Confirmed, Preparing, Ready, Delivered)
- `created_at`: Order timestamp
- `delivery_time`: Requested delivery time

### OrderItem Table
- `id`: Primary key
- `order_id`: Foreign key to Order
- `menu_item_id`: Foreign key to MenuItem
- `quantity`: Item quantity
- `price_at_order`: Price at time of order

## API Endpoints

### Menu
- `GET /api/menu` - Get all menu items grouped by category

### Orders
- `POST /api/orders` - Create new order
- `GET /api/orders/all` - Get all orders
- `GET /api/orders/<id>` - Get specific order details
- `PUT /api/orders/<id>` - Update order status
- `DELETE /api/orders/<id>` - Delete order

## Sample Menu Items

The application comes pre-loaded with sample menu items:
- **Pizza**: Margherita, Pepperoni, Vegetarian
- **Salads**: Caesar, Greek
- **Pasta**: Spaghetti Carbonara, Penne Arrabbiata
- **Beverages**: Iced Tea, Soft Drinks
- **Desserts**: Tiramisu, Chocolate Cake

## Features Details

### Responsive Design
- Mobile-first design
- Works on desktop, tablet, and mobile
- Adaptive grid layouts

### Real-time Updates
- Dashboard auto-refreshes every 10 seconds
- Live cart updates
- Status change notifications

### Validation
- Customer name and phone required for orders
- Item availability checking
- Quantity validation

### Security
- CSRF protection ready (configure SECRET_KEY)
- SQL injection prevention via SQLAlchemy ORM
- Form validation

## Customization

### Change Restaurant Name
Edit `app.py` line header text and `templates/menu.html` title

### Change Color Scheme
Edit `static/style.css` CSS variables at the top:
```css
:root {
    --primary-color: #ff6b35;
    --secondary-color: #004e89;
    /* ... other colors ... */
}
```

### Add/Remove Menu Items
Edit the sample menu items in `app.py` in the `init_db()` function

### Change Secret Key
Update `app.config['SECRET_KEY']` in `app.py` with a secure key

## Future Enhancements

- User authentication & registration
- Payment integration (Stripe, PayPal)
- Email notifications for orders
- SMS notifications
- Advanced analytics & reports
- Delivery tracking
- Rating & review system
- Promotional codes & discounts
- Multiple restaurant support
- Admin user management

## Troubleshooting

**Database Issues:**
- Delete `database.db` to reset database and reinitialize

**Port 5000 Already in Use:**
- Change port in `app.py`: `app.run(port=5001)`

**CSS/JS Not Loading:**
- Clear browser cache (Ctrl+Shift+Del)
- Restart Flask application

## License

This project is open source and available for personal and commercial use.

## Support

For issues or questions, please create an issue in the repository or contact support.

---

**Made with ❤️ for restaurants and food lovers**
