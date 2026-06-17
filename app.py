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
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from supabase import create_client, Client

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError(
        "SUPABASE_URL and SUPABASE_KEY environment variables must be set"
    )
# Accept a full REST URL (".../rest/v1") and normalize to the project base URL
SUPABASE_URL = SUPABASE_URL.rstrip("/")
if SUPABASE_URL.endswith("/rest/v1"):
    SUPABASE_URL = SUPABASE_URL[: -len("/rest/v1")]
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

IST = ZoneInfo("Asia/Kolkata")

def format_ist(timestamp):
    """Format a stored timestamp (UTC, ISO 8601 or 'YYYY-MM-DD HH:MM:SS') as IST."""
    if not timestamp:
        return ''
    if isinstance(timestamp, datetime):
        dt = timestamp
    else:
        dt = datetime.fromisoformat(str(timestamp).replace('Z', '+00:00'))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(IST).strftime("%d-%m-%Y %I:%M %p")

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
    """Initialize the SQLite database used only for admin authentication."""
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()

    # Admin users table (login stays in SQLite)
    c.execute('''
    CREATE TABLE IF NOT EXISTS admins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL
    )
    ''')
    conn.commit()

    # Create default admin if doesn't exist
    c.execute("SELECT * FROM admins WHERE username = 'admin'")
    if not c.fetchone():
        hashed_password = generate_password_hash('admin123')
        c.execute("INSERT INTO admins (username, password_hash) VALUES (?, ?)",
                  ('admin', hashed_password))
        conn.commit()

    conn.close()

init_db()

# ===========================
# SUPABASE DATA HELPERS
# ===========================

def _parse_dt(ts):
    """Parse a Supabase timestamp into a timezone-aware datetime (UTC if naive)."""
    dt = datetime.fromisoformat(str(ts).replace('Z', '+00:00'))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt

def _menu_name_map():
    """Map of menu_item id -> name."""
    result = supabase.table("menu_items").select("id, name").execute()
    return {row["id"]: row["name"] for row in result.data}

def _order_items_summary(order_ids):
    """Map of order_id -> 'Item (xN), ...' summary string."""
    if not order_ids:
        return {}
    name_map = _menu_name_map()
    result = supabase.table("order_items").select("*").in_("order_id", order_ids).execute()
    grouped = {}
    for it in result.data:
        name = name_map.get(it["menu_item_id"], "Unknown")
        grouped.setdefault(it["order_id"], []).append(f"{name} (x{it['quantity']})")
    return {oid: ", ".join(parts) for oid, parts in grouped.items()}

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
    result = supabase.table("restaurant_tables").select("id").eq("table_number", table_no).execute()

    if not result.data:
        return "Table not found", 404

    return render_template('menu_new.html', table_number=table_no)

@app.route('/api/menu')
def api_menu():
    """Get all menu items as JSON"""
    result = supabase.table("menu_items").select("*").order("id").execute()
    return jsonify(result.data)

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
        # Create order
        order = supabase.table("orders").insert({
            "table_no": table_no,
            "total_amount": total_amount
        }).execute()
        order_id = order.data[0]["id"]

        # Add order items
        for item in items:
            supabase.table("order_items").insert({
                "order_id": order_id,
                "menu_item_id": item["id"],
                "quantity": item["quantity"],
                "price": item["price"]
            }).execute()

        return jsonify({'success': True, 'order_id': order_id})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/success/<int:order_id>')
def success(order_id):
    result = supabase.table("orders").select("*").eq("id", order_id).execute()

    if not result.data:
        return "Order not found", 404

    order_dict = result.data[0]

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
    all_orders = supabase.table("orders").select("*").execute().data

    # Get statistics
    total_orders = len(all_orders)
    revenue = sum((o.get('total_amount') or 0) for o in all_orders)

    today_ist = datetime.now(IST).date()
    todays_orders = [
        o for o in all_orders
        if o.get('created_at') and _parse_dt(o['created_at']).astimezone(IST).date() == today_ist
    ]
    today_orders = len(todays_orders)
    active_tables = len({o['table_no'] for o in todays_orders})

    # Get recent orders (most recent first, capped at 100)
    recent = sorted(all_orders, key=lambda o: o.get('created_at') or '', reverse=True)[:100]
    summary = _order_items_summary([o['id'] for o in recent])
    recent_orders = []
    for o in recent:
        recent_orders.append({
            'id': o['id'],
            'table_no': o['table_no'],
            'total_amount': o['total_amount'],
            'created_at': format_ist(o.get('created_at')) if o.get('created_at') else '',
            'status': o.get('status'),
            'order_items': summary.get(o['id'])
        })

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

    all_orders = supabase.table("orders").select("*").order("id", desc=True).limit(100).execute().data
    summary = _order_items_summary([o['id'] for o in all_orders])
    df = pd.DataFrame([
        {
            'id': o['id'],
            'table_no': o['table_no'],
            'total_amount': o['total_amount'],
            'created_at': o.get('created_at'),
            'items': summary.get(o['id'])
        }
        for o in all_orders
    ])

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

    rows = supabase.table("orders").select("*").order("id", desc=True).limit(100).execute().data
    summary = _order_items_summary([o['id'] for o in rows])

    data = [
        ['Order ID', 'Table', 'Amount', 'Items', 'Date']
    ]
    for row in rows:
        data.append([
            row['id'],
            row['table_no'],
            f"₹{(row['total_amount'] or 0):.2f}",
            summary.get(row['id']) or 'No items',
            row.get('created_at')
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
    all_orders = supabase.table("orders").select("*").execute().data
    all_orders.sort(key=lambda o: o.get('created_at') or '', reverse=True)
    summary = _order_items_summary([o['id'] for o in all_orders])

    orders = []
    for o in all_orders:
        orders.append({
            'id': o['id'],
            'table_no': o['table_no'],
            'total_amount': o['total_amount'],
            'created_at': format_ist(o.get('created_at')) if o.get('created_at') else '',
            'status': o.get('status'),
            'order_items': summary.get(o['id'])
        })

    return jsonify(orders)

@app.route('/api/orders/<int:order_id>/status', methods=['PUT'])
@admin_required
def update_order_status(order_id):
    """Update order status"""
    data = request.json
    status = data.get('status')

    supabase.table("orders").update({"status": status}).eq("id", order_id).execute()

    return jsonify({'success': True})

# ===========================
# MENU MANAGEMENT ROUTES
# ===========================

@app.route('/menu-management')
@admin_required
def manage_menu():
    """Menu management page"""
    result = supabase.table("menu_items").select("*").order("created_at", desc=True).execute()
    items = result.data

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

        result = supabase.table("menu_items").insert({
            "name": name,
            "description": description,
            "price": price,
            "image": image
        }).execute()
        item_id = result.data[0]["id"]

        return jsonify({'success': True, 'id': item_id})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/menu-items/<int:item_id>', methods=['PUT'])
@admin_required
def update_menu_item(item_id):
    """Update menu item"""
    try:
        data = request.json
        name = data.get('name')
        description = data.get('description')
        price = float(data.get('price'))

        supabase.table("menu_items").update({
            "name": name,
            "description": description,
            "price": price
        }).eq("id", item_id).execute()

        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/menu-items/<int:item_id>', methods=['DELETE'])
@admin_required
def delete_menu_item(item_id):
    """Delete menu item"""
    try:
        supabase.table("menu_items").delete().eq("id", item_id).execute()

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
    result = supabase.table("restaurant_tables").select("*").order("table_number").execute()
    tables = result.data

    return render_template('manage_tables_new.html', tables=tables)

@app.route('/api/tables', methods=['POST'])
@admin_required
def add_table():
    """Add new table"""
    try:
        table_number = int(request.json.get('table_number'))

        result = supabase.table("restaurant_tables").insert({
            "table_number": table_number
        }).execute()
        table_id = result.data[0]["id"]

        return jsonify({'success': True, 'id': table_id})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/tables/<int:table_id>', methods=['DELETE'])
@admin_required
def delete_table(table_id):
    """Delete table"""
    try:
        supabase.table("restaurant_tables").delete().eq("id", table_id).execute()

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
