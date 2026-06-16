from flask import Flask, render_template, request, redirect, session, jsonify, send_file
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import sqlite3
import os
try:
    import qrcode
except Exception:
    qrcode = None
from io import BytesIO
from datetime import datetime
from zoneinfo import ZoneInfo

def format_ist(timestamp):
    dt = datetime.fromisoformat(timestamp)
    dt = dt.replace(tzinfo=ZoneInfo("UTC"))
    ist = dt.astimezone(ZoneInfo("Asia/Kolkata"))
    return ist.strftime("%d-%m-%Y %I:%M %p")

app = Flask(__name__)
app.secret_key = "restaurant_secret_2024"
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Use a single canonical database path inside instance/
DATABASE = os.path.join('instance', 'database.db')
os.makedirs('instance', exist_ok=True)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database with all tables"""
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    
    # Admin users table
    c.execute('''
    CREATE TABLE IF NOT EXISTS admins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL
    )
    ''')
    
    # Tables in restaurant
    c.execute('''
    CREATE TABLE IF NOT EXISTS restaurant_tables (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        table_number INTEGER UNIQUE NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Menu items
    c.execute('''
    CREATE TABLE IF NOT EXISTS menu_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT,
        price REAL NOT NULL,
        image TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Orders
    c.execute('''
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        table_no INTEGER NOT NULL,
        total_amount REAL NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT DEFAULT 'Pending'
    )
    ''')
    
    # Order items
    c.execute('''
    CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        menu_item_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        price REAL NOT NULL,
        FOREIGN KEY(order_id) REFERENCES orders(id),
        FOREIGN KEY(menu_item_id) REFERENCES menu_items(id)
    )
    ''')
    
    conn.commit()
    
    # Lightweight migrations: add missing columns to existing tables if needed
    # Check orders table columns
    c.execute("PRAGMA table_info(orders)")
    cols = [row[1] for row in c.fetchall()]
    if 'created_at' not in cols:
        try:
            c.execute("ALTER TABLE orders ADD COLUMN created_at TIMESTAMP")
            # populate existing rows with current timestamp
            try:
                c.execute("UPDATE orders SET created_at = datetime('now') WHERE created_at IS NULL")
            except Exception:
                pass
        except Exception:
            pass
    if 'total_amount' not in cols:
        try:
            c.execute("ALTER TABLE orders ADD COLUMN total_amount REAL DEFAULT 0")
        except Exception:
            pass
    if 'status' not in cols:
        try:
            c.execute("ALTER TABLE orders ADD COLUMN status TEXT DEFAULT 'Pending'")
        except Exception:
            pass
    conn.commit()

    # Create default admin if doesn't exist
    c.execute("SELECT * FROM admins WHERE username = 'admin'")
    if not c.fetchone():
        hashed_password = generate_password_hash('admin123')
        c.execute("INSERT INTO admins (username, password_hash) VALUES (?, ?)", 
                  ('admin', hashed_password))
        conn.commit()
    
    # Create sample tables if empty
    c.execute("SELECT COUNT(*) FROM restaurant_tables")
    if c.fetchone()[0] == 0:
        for i in range(1, 6):
            c.execute("INSERT INTO restaurant_tables (table_number) VALUES (?)", (i,))
        conn.commit()
    
    # Create sample menu if empty
    c.execute("SELECT COUNT(*) FROM menu_items")
    if c.fetchone()[0] == 0:
        sample_items = [
            ('Margherita Pizza', 'Classic pizza with fresh mozzarella and basil', 8.99, None),
            ('Caesar Salad', 'Crisp romaine lettuce with parmesan and croutons', 6.99, None),
            ('Spaghetti Carbonara', 'Creamy pasta with bacon and parmesan', 10.99, None),
            ('Grilled Chicken Breast', 'Juicy chicken with seasonal vegetables', 12.99, None),
            ('Fish Tacos', 'Fresh fish with cabbage slaw and lime crema', 9.99, None),
            ('Chocolate Cake', 'Rich and moist chocolate layer cake', 5.99, None),
            ('Iced Tea', 'Refreshing homemade iced tea', 2.99, None),
            ('Espresso', 'Strong Italian espresso', 2.49, None),
        ]
        c.executemany(
            "INSERT INTO menu_items (name, description, price, image) VALUES (?, ?, ?, ?)",
            sample_items
        )
        conn.commit()
    
    conn.close()

init_db()

# ===========================
# CUSTOMER ROUTES
# ===========================

@app.route('/')
def home():
    """Redirect to table 1"""
    return redirect('/table/1')

@app.route('/table/')
def table_root():
    return redirect('/table/1')

@app.route('/table/<int:table_no>')
def table_menu(table_no):
    """Customer menu page for specific table"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM restaurant_tables WHERE table_number = ?", (table_no,))
    table = c.fetchone()
    conn.close()
    
    if not table:
        return "Table not found", 404
    
    return render_template('menu_new.html', table_number=table_no)

@app.route('/api/menu')
def api_menu():
    """Get all menu items as JSON"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM menu_items ORDER BY id")
    items = c.fetchall()
    conn.close()
    
    return jsonify([dict(item) for item in items])

@app.route('/api/orders', methods=['POST'])
def place_order():
    """Place a new order"""
    data = request.json
    table_no = data.get('table_no')
    items = data.get('items')
    total_amount = data.get('total_amount')
    
    if not table_no or not items:
        return jsonify({'success': False, 'message': 'Invalid order data'}), 400
    
    try:
        conn = get_db_connection()
        c = conn.cursor()
        
        # Create order
        c.execute(
            "INSERT INTO orders (table_no, total_amount) VALUES (?, ?)",
            (table_no, total_amount)
        )
        order_id = c.lastrowid
        
        # Add order items
        for item in items:
            c.execute(
                "INSERT INTO order_items (order_id, menu_item_id, quantity, price) VALUES (?, ?, ?, ?)",
                (order_id, item['id'], item['quantity'], item['price'])
            )
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'order_id': order_id})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/success/<int:order_id>')
def success(order_id):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
    order = c.fetchone()
    conn.close()

    if not order:
        return "Order not found", 404

    order_dict = dict(order)

    if order_dict.get('created_at'):
        order_dict['created_at'] = format_ist(order_dict['created_at'])

    return render_template(
        'success_new.html',
        order=order_dict
    )

# ===========================
# AUTHENTICATION ROUTES
# ===========================

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Admin login"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT * FROM admins WHERE username = ?", (username,))
        admin = c.fetchone()
        conn.close()
        
        if admin and check_password_hash(admin['password_hash'], password):
            session['admin_id'] = admin['id']
            session['admin_username'] = admin['username']
            return redirect('/dashboard')
        else:
            return render_template('login_new.html', error='Invalid credentials')
    
    return render_template('login_new.html')

@app.route('/logout')
def logout():
    """Admin logout"""
    session.pop('admin_id', None)
    session.pop('admin_username', None)
    return redirect('/')

def is_admin():
    """Check if user is logged in as admin"""
    return 'admin_id' in session

def admin_required(f):
    """Decorator for admin-only routes"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not is_admin():
            return redirect('/login')
        return f(*args, **kwargs)
    return decorated_function

# ===========================
# ADMIN DASHBOARD ROUTES
# ===========================

@app.route('/dashboard')
@admin_required
def dashboard():
    """Admin dashboard"""
    conn = get_db_connection()
    c = conn.cursor()
    
    # Get statistics
    c.execute("SELECT COUNT(*) as total FROM orders")
    total_orders = c.fetchone()[0]
    
    c.execute("""
        SELECT COUNT(*) as today_count FROM orders 
        WHERE DATE(created_at) = DATE('now')
    """)
    today_orders = c.fetchone()[0]
    
    c.execute("SELECT SUM(total_amount) as revenue FROM orders")
    revenue_result = c.fetchone()[0]
    revenue = revenue_result if revenue_result else 0
    
    c.execute("SELECT COUNT(DISTINCT table_no) as active_tables FROM orders WHERE DATE(created_at) = DATE('now')")
    active_tables = c.fetchone()[0]
    
    # Get recent orders
    c.execute("""
        SELECT o.id, o.table_no, o.total_amount, o.created_at, o.status, 
               GROUP_CONCAT(m.name || ' (x' || oi.quantity || ')', ', ') as items
        FROM orders o
        LEFT JOIN order_items oi ON o.id = oi.order_id
        LEFT JOIN menu_items m ON oi.menu_item_id = m.id
        GROUP BY o.id
        ORDER BY o.created_at DESC
        LIMIT 100
    """)
    
    recent_orders_data = c.fetchall()
    recent_orders = []
    for row in recent_orders_data:
        recent_orders.append({
            'id': row[0],
            'table_no': row[1],
            'total_amount': row[2],
            'created_at': format_ist(row[3]) if row[3] else '',
            'status': row[4],
            'order_items': row[5]
        })
    
    conn.close()
    
    return render_template('dashboard_new.html', 
                         total_orders=total_orders,
                         today_orders=today_orders,
                         revenue=revenue,
                         active_tables=active_tables,
                         recent_orders=recent_orders)

@app.route('/export/excel')
@admin_required
def export_excel():
    try:
        import pandas as pd
    except ImportError:
        return 'pandas and openpyxl are required to export Excel', 500

    conn = get_db_connection()
    df = pd.read_sql_query(
        '''
        SELECT o.id,
               o.table_no,
               o.total_amount,
               o.created_at,
               GROUP_CONCAT(m.name || ' (x' || oi.quantity || ')', ', ') AS items
        FROM orders o
        LEFT JOIN order_items oi ON o.id = oi.order_id
        LEFT JOIN menu_items m ON oi.menu_item_id = m.id
        GROUP BY o.id
        ORDER BY o.id DESC
        LIMIT 100
        ''', conn)
    conn.close()

    output = BytesIO()
    try:
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Orders')
    except ImportError:
        return 'openpyxl is required to export Excel', 500

    output.seek(0)
    return send_file(
        output,
        as_attachment=True,
        download_name='ledger.xlsx',
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

@app.route('/export/pdf')
@admin_required
def export_pdf():
    try:
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
    except ImportError:
        return 'reportlab is required to export PDF', 500

    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''
        SELECT o.id,
               o.table_no,
               o.total_amount,
               GROUP_CONCAT(m.name || ' (x' || oi.quantity || ')', ', ') AS items,
               o.created_at
        FROM orders o
        LEFT JOIN order_items oi ON o.id = oi.order_id
        LEFT JOIN menu_items m ON oi.menu_item_id = m.id
        GROUP BY o.id
        ORDER BY o.id DESC
        LIMIT 100
    ''')
    rows = c.fetchall()
    conn.close()

    data = [
        ['Order ID', 'Table', 'Amount', 'Items', 'Date']
    ]
    for row in rows:
        data.append([
            row['id'],
            row['table_no'],
            f"₹{row['total_amount']:.2f}",
            row['items'] or 'No items',
            row['created_at']
        ])

    output = BytesIO()
    doc = SimpleDocTemplate(output, pagesize=letter)
    table = Table(data, hAlign='LEFT')
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.gold),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ALIGN', (2, 1), (2, -1), 'RIGHT')
    ]))
    doc.build([table])
    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name='ledger.pdf',
        mimetype='application/pdf'
    )

@app.route('/api/orders/all')
@admin_required
def api_all_orders():
    """Get all orders as JSON"""
    conn = get_db_connection()
    c = conn.cursor()
    
    c.execute("""
        SELECT o.id, o.table_no, o.total_amount, o.created_at, o.status,
               GROUP_CONCAT(m.name || ' (x' || oi.quantity || ')', ', ') as items
        FROM orders o
        LEFT JOIN order_items oi ON o.id = oi.order_id
        LEFT JOIN menu_items m ON oi.menu_item_id = m.id
        GROUP BY o.id
        ORDER BY o.created_at DESC
    """)
    
    orders_data = c.fetchall()
    orders = []
    for row in orders_data:
        orders.append({
            'id': row[0],
            'table_no': row[1],
            'total_amount': row[2],
            'created_at': format_ist(row[3]) if row[3] else '',
            'status': row[4],
            'order_items': row[5]
        })
    
    conn.close()
    
    return jsonify(orders)

@app.route('/api/orders/<int:order_id>/status', methods=['PUT'])
@admin_required
def update_order_status(order_id):
    """Update order status"""
    data = request.json
    status = data.get('status')
    
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True})

# ===========================
# MENU MANAGEMENT ROUTES
# ===========================

@app.route('/menu-management')
@admin_required
def manage_menu():
    """Menu management page"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM menu_items ORDER BY created_at DESC")
    items = [dict(row) for row in c.fetchall()]
    conn.close()
    
    return render_template('manage_menu_new.html', items=items)

@app.route('/api/menu-items', methods=['POST'])
@admin_required
def add_menu_item():
    """Add new menu item"""
    try:
        name = request.form.get('name')
        description = request.form.get('description')
        price = float(request.form.get('price'))
        image = None
        
        if 'image' in request.files:
            file = request.files['image']
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                filename = f"{datetime.now().timestamp()}_{filename}"
                os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                image = filename
        
        conn = get_db_connection()
        c = conn.cursor()
        c.execute(
            "INSERT INTO menu_items (name, description, price, image) VALUES (?, ?, ?, ?)",
            (name, description, price, image)
        )
        conn.commit()
        item_id = c.lastrowid
        conn.close()
        
        return jsonify({'success': True, 'id': item_id})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/menu-items/<int:item_id>', methods=['PUT'])
@admin_required
def update_menu_item(item_id):
    """Update menu item"""
    try:
        data = request.json
        print("Updating item:", item_id)
        print(data)
        name = data.get('name')
        description = data.get('description')
        price = float(data.get('price'))
        
        conn = get_db_connection()
        c = conn.cursor()
        c.execute(
            "UPDATE menu_items SET name = ?, description = ?, price = ? WHERE id = ?",
            (name, description, price, item_id)
        )
        conn.commit()
        conn.close()
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/menu-items/<int:item_id>', methods=['DELETE'])
@admin_required
def delete_menu_item(item_id):
    """Delete menu item"""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("DELETE FROM menu_items WHERE id = ?", (item_id,))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ===========================
# TABLE MANAGEMENT ROUTES
# ===========================

@app.route('/table-management')
@admin_required
def manage_tables():
    """Table management page"""
    conn = get_db_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM restaurant_tables ORDER BY table_number")
    tables = [dict(row) for row in c.fetchall()]
    conn.close()
    
    return render_template('manage_tables_new.html', tables=tables)

@app.route('/api/tables', methods=['POST'])
@admin_required
def add_table():
    """Add new table"""
    try:
        table_number = int(request.json.get('table_number'))
        
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("INSERT INTO restaurant_tables (table_number) VALUES (?)", (table_number,))
        conn.commit()
        table_id = c.lastrowid
        conn.close()
        
        return jsonify({'success': True, 'id': table_id})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/tables/<int:table_id>', methods=['DELETE'])
@admin_required
def delete_table(table_id):
    """Delete table"""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("DELETE FROM restaurant_tables WHERE id = ?", (table_id,))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/tables/<int:table_number>/qr')
@admin_required
def generate_qr(table_number):
    """Generate QR code for table"""
    try:
        if qrcode is None:
            return jsonify({'success': False, 'message': 'qrcode package is not installed on the server'}), 500
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        url = request.host_url.rstrip('/') + f"/table/{table_number}"
        qr.add_data(url)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes.seek(0)
        
        return send_file(img_bytes, mimetype='image/png')
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ===========================
# STATIC FILE ROUTES
# ===========================

@app.route('/uploads/<filename>')
def uploads(filename):
    """Serve uploaded files"""
    return send_file(os.path.join(app.config['UPLOAD_FOLDER'], filename))

# ===========================
# ERROR HANDLERS
# ===========================

@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def server_error(error):
    return render_template('500.html'), 500

if __name__ == '__main__':
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    app.run(debug=True, host='localhost', port=5000)
