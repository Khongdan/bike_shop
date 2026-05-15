# database/db_manager.py
import sqlite3
from datetime import datetime
from pathlib import Path


class DatabaseManager:
    """Manages all database operations using SQLite."""

    def __init__(self, db_path=None):
        if db_path is None:
            app_dir = Path.home() / ".bike_shop"
            app_dir.mkdir(exist_ok=True)
            db_path = app_dir / "bike_shop.db"
        self.db_path = str(db_path)
        self._conn = None

    def get_connection(self):
        if self._conn is None:
            self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA foreign_keys = ON")
            self._conn.execute("PRAGMA journal_mode = WAL")
        return self._conn

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None

    # ─────────────────────────────────────────────
    # INITIALIZATION
    # ─────────────────────────────────────────────
    def initialize(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.executescript("""
            CREATE TABLE IF NOT EXISTS categories (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                name        TEXT NOT NULL UNIQUE,
                description TEXT,
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS suppliers (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                name           TEXT NOT NULL,
                contact_person TEXT,
                phone          TEXT,
                email          TEXT,
                address        TEXT,
                tax_code       TEXT,
                notes          TEXT,
                created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS products (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                code           TEXT UNIQUE NOT NULL,
                name           TEXT NOT NULL,
                category_id    INTEGER,
                unit           TEXT DEFAULT 'cái',
                purchase_price REAL DEFAULT 0,
                selling_price  REAL DEFAULT 0,
                description    TEXT,
                supplier_id    INTEGER,
                is_active      INTEGER DEFAULT 1,
                created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id) REFERENCES categories(id),
                FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
            );

            CREATE TABLE IF NOT EXISTS inventory (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id   INTEGER UNIQUE NOT NULL,
                quantity     REAL DEFAULT 0,
                min_quantity REAL DEFAULT 5,
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products(id)
            );

            CREATE TABLE IF NOT EXISTS inventory_logs (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id       INTEGER NOT NULL,
                transaction_type TEXT NOT NULL,
                quantity         REAL NOT NULL,
                price            REAL DEFAULT 0,
                reference_id     INTEGER,
                reference_type   TEXT,
                notes            TEXT,
                created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products(id)
            );

            CREATE TABLE IF NOT EXISTS customers (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                code            TEXT UNIQUE,
                name            TEXT NOT NULL,
                phone           TEXT,
                email           TEXT,
                address         TEXT,
                notes           TEXT,
                total_purchases REAL DEFAULT 0,
                debt            REAL DEFAULT 0,
                created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS invoices (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_number TEXT UNIQUE NOT NULL,
                customer_id    INTEGER,
                invoice_date   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                subtotal       REAL DEFAULT 0,
                discount_pct   REAL DEFAULT 0,
                discount_amt   REAL DEFAULT 0,
                tax_pct        REAL DEFAULT 0,
                tax_amt        REAL DEFAULT 0,
                total_amount   REAL DEFAULT 0,
                paid_amount    REAL DEFAULT 0,
                payment_method TEXT DEFAULT 'cash',
                status         TEXT DEFAULT 'completed',
                notes          TEXT,
                created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (customer_id) REFERENCES customers(id)
            );

            CREATE TABLE IF NOT EXISTS invoice_items (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_id      INTEGER NOT NULL,
                product_id      INTEGER NOT NULL,
                quantity        REAL NOT NULL,
                unit_price      REAL NOT NULL,
                discount_pct    REAL DEFAULT 0,
                subtotal        REAL NOT NULL,
                FOREIGN KEY (invoice_id) REFERENCES invoices(id),
                FOREIGN KEY (product_id) REFERENCES products(id)
            );

            CREATE TABLE IF NOT EXISTS purchase_orders (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                order_number TEXT UNIQUE NOT NULL,
                supplier_id  INTEGER,
                order_date   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                total_amount REAL DEFAULT 0,
                paid_amount  REAL DEFAULT 0,
                status       TEXT DEFAULT 'completed',
                notes        TEXT,
                created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (supplier_id) REFERENCES suppliers(id)
            );

            CREATE TABLE IF NOT EXISTS purchase_order_items (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id   INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity   REAL NOT NULL,
                unit_price REAL NOT NULL,
                subtotal   REAL NOT NULL,
                FOREIGN KEY (order_id)   REFERENCES purchase_orders(id),
                FOREIGN KEY (product_id) REFERENCES products(id)
            );

            CREATE TABLE IF NOT EXISTS repair_services (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                code             TEXT UNIQUE NOT NULL,
                name             TEXT NOT NULL,
                description      TEXT,
                default_price    REAL DEFAULT 0,
                duration_minutes INTEGER DEFAULT 60,
                vehicle_type     TEXT DEFAULT 'both',
                is_active        INTEGER DEFAULT 1,
                created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS repair_orders (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                order_number    TEXT UNIQUE NOT NULL,
                customer_id     INTEGER,
                customer_name   TEXT,
                customer_phone  TEXT,
                vehicle_type    TEXT DEFAULT 'bicycle',
                vehicle_desc    TEXT,
                vehicle_color   TEXT,
                issue_desc      TEXT,
                technician      TEXT,
                status          TEXT DEFAULT 'received',
                received_date   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                estimated_done  TIMESTAMP,
                completed_date  TIMESTAMP,
                delivered_date  TIMESTAMP,
                labor_cost      REAL DEFAULT 0,
                parts_cost      REAL DEFAULT 0,
                total_amount    REAL DEFAULT 0,
                paid_amount     REAL DEFAULT 0,
                payment_method  TEXT DEFAULT 'cash',
                deposit_amount  REAL DEFAULT 0,
                notes           TEXT,
                created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (customer_id) REFERENCES customers(id)
            );

            CREATE TABLE IF NOT EXISTS repair_order_services (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                repair_order_id INTEGER NOT NULL,
                service_id      INTEGER,
                service_name    TEXT NOT NULL,
                price           REAL NOT NULL,
                notes           TEXT,
                FOREIGN KEY (repair_order_id) REFERENCES repair_orders(id),
                FOREIGN KEY (service_id)      REFERENCES repair_services(id)
            );

            CREATE TABLE IF NOT EXISTS repair_order_parts (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                repair_order_id INTEGER NOT NULL,
                product_id      INTEGER,
                part_name       TEXT NOT NULL,
                quantity        REAL NOT NULL DEFAULT 1,
                unit_price      REAL NOT NULL DEFAULT 0,
                subtotal        REAL NOT NULL DEFAULT 0,
                FOREIGN KEY (repair_order_id) REFERENCES repair_orders(id),
                FOREIGN KEY (product_id)      REFERENCES products(id)
            );
        """)

        defaults = [
            ("Xe đạp",           "Các loại xe đạp nguyên chiếc"),
            ("Linh kiện xe đạp", "Phụ tùng và linh kiện xe đạp"),
            ("Linh kiện xe máy", "Phụ tùng và linh kiện xe máy"),
            ("Phụ kiện",         "Mũ bảo hiểm, đèn, khóa, …"),
            ("Dịch vụ sửa chữa", "Công sửa chữa và bảo dưỡng"),
        ]
        for name, desc in defaults:
            cursor.execute(
                "INSERT OR IGNORE INTO categories (name, description) VALUES (?, ?)",
                (name, desc)
            )

        # Seed default repair services
        default_services = [
            ("DV001", "Vá xe đạp (1 lỗ)",          "Vá ruột xe đạp",          25_000,  20, "bicycle"),
            ("DV002", "Vá xe máy (1 lỗ)",           "Vá ruột xe máy",          30_000,  20, "motorbike"),
            ("DV003", "Thay ruột xe đạp",            "Thay mới ruột xe đạp",    50_000,  30, "bicycle"),
            ("DV004", "Thay ruột xe máy",            "Thay mới ruột xe máy",    60_000,  30, "motorbike"),
            ("DV005", "Thay lốp xe đạp",             "Thay mới lốp xe đạp",     80_000,  45, "bicycle"),
            ("DV006", "Thay lốp xe máy",             "Thay mới lốp xe máy",    100_000,  45, "motorbike"),
            ("DV007", "Chỉnh phanh xe đạp",          "Điều chỉnh hệ thống phanh xe đạp", 30_000, 20, "bicycle"),
            ("DV008", "Thay bố phanh xe đạp",        "Thay má phanh xe đạp",    40_000,  25, "bicycle"),
            ("DV009", "Chỉnh bộ truyền động (líp/xích)", "Chỉnh căng xích, líp xe đạp", 40_000, 30, "bicycle"),
            ("DV010", "Thay xích xe đạp",            "Thay xích truyền động",   60_000,  30, "bicycle"),
            ("DV011", "Thay xích xe máy",            "Thay xích truyền động xe máy", 80_000, 45, "motorbike"),
            ("DV012", "Bơm vá xe (bơm lốp)",         "Bơm lốp xe",              10_000,   5, "both"),
            ("DV013", "Chỉnh vành xe đạp",           "Chỉnh vành cong, lệch",   50_000,  40, "bicycle"),
            ("DV014", "Thay vành xe đạp",            "Thay vành mới",          150_000,  60, "bicycle"),
            ("DV015", "Tra dầu mỡ bảo dưỡng",       "Bảo dưỡng toàn bộ xe đạp", 80_000, 60, "bicycle"),
            ("DV016", "Rửa xe đạp",                  "Rửa vệ sinh xe đạp",     30_000,  20, "bicycle"),
            ("DV017", "Sửa đèn xe máy",              "Sửa/thay bóng đèn xe máy", 50_000, 30, "motorbike"),
            ("DV018", "Thay nhớt xe máy",            "Thay dầu nhớt xe máy",    80_000,  20, "motorbike"),
            ("DV019", "Sửa điện xe máy",             "Chẩn đoán và sửa hệ thống điện", 150_000, 90, "motorbike"),
            ("DV020", "Kiểm tra tổng quát",          "Kiểm tra toàn bộ và tư vấn", 50_000, 30, "both"),
        ]
        for code, name, desc, price, dur, vtype in default_services:
            cursor.execute(
                """INSERT OR IGNORE INTO repair_services
                   (code, name, description, default_price, duration_minutes, vehicle_type)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (code, name, desc, price, dur, vtype)
            )
        conn.commit()

    # ─────────────────────────────────────────────
    # CATEGORIES
    # ─────────────────────────────────────────────
    def get_categories(self):
        c = self.get_connection().cursor()
        c.execute("SELECT * FROM categories ORDER BY name")
        return c.fetchall()

    # ─────────────────────────────────────────────
    # PRODUCTS
    # ─────────────────────────────────────────────
    def get_products(self, search=None, category_id=None, active_only=True):
        conn = self.get_connection()
        q = """
            SELECT p.*, c.name AS category_name, s.name AS supplier_name,
                   COALESCE(i.quantity, 0)     AS stock_quantity,
                   COALESCE(i.min_quantity, 5) AS min_quantity
            FROM products p
            LEFT JOIN categories c ON p.category_id = c.id
            LEFT JOIN suppliers  s ON p.supplier_id  = s.id
            LEFT JOIN inventory  i ON p.id = i.product_id
            WHERE 1=1
        """
        params = []
        if active_only:
            q += " AND p.is_active = 1"
        if category_id:
            q += " AND p.category_id = ?"; params.append(category_id)
        if search:
            q += " AND (p.name LIKE ? OR p.code LIKE ?)"; params += [f"%{search}%"] * 2
        q += " ORDER BY p.name"
        c = conn.cursor()
        c.execute(q, params)
        return c.fetchall()

    def get_product(self, product_id):
        c = self.get_connection().cursor()
        c.execute("""
            SELECT p.*, COALESCE(i.quantity, 0) AS stock_quantity,
                   COALESCE(i.min_quantity, 5) AS min_quantity
            FROM products p
            LEFT JOIN inventory i ON p.id = i.product_id
            WHERE p.id = ?
        """, (product_id,))
        return c.fetchone()

    def generate_product_code(self):
        c = self.get_connection().cursor()
        c.execute("SELECT COUNT(*) FROM products")
        n = c.fetchone()[0]
        return f"SP{n + 1:04d}"

    def add_product(self, data):
        conn = self.get_connection()
        c = conn.cursor()
        c.execute("""
            INSERT INTO products
                (code, name, category_id, unit, purchase_price,
                 selling_price, description, supplier_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (data['code'], data['name'], data.get('category_id'),
              data.get('unit', 'cái'), data.get('purchase_price', 0),
              data.get('selling_price', 0), data.get('description', ''),
              data.get('supplier_id')))
        pid = c.lastrowid
        c.execute("""
            INSERT INTO inventory (product_id, quantity, min_quantity)
            VALUES (?, ?, ?)
        """, (pid, data.get('initial_quantity', 0), data.get('min_quantity', 5)))
        conn.commit()
        return pid

    def update_product(self, product_id, data):
        conn = self.get_connection()
        c = conn.cursor()
        c.execute("""
            UPDATE products
            SET code=?, name=?, category_id=?, unit=?,
                purchase_price=?, selling_price=?, description=?, supplier_id=?
            WHERE id=?
        """, (data['code'], data['name'], data.get('category_id'),
              data.get('unit', 'cái'), data.get('purchase_price', 0),
              data.get('selling_price', 0), data.get('description', ''),
              data.get('supplier_id'), product_id))
        c.execute("UPDATE inventory SET min_quantity=? WHERE product_id=?",
                  (data.get('min_quantity', 5), product_id))
        conn.commit()

    def deactivate_product(self, product_id):
        conn = self.get_connection()
        conn.execute("UPDATE products SET is_active=0 WHERE id=?", (product_id,))
        conn.commit()

    # ─────────────────────────────────────────────
    # INVENTORY
    # ─────────────────────────────────────────────
    def get_inventory(self, search=None):
        q = """
            SELECT p.id, p.code, p.name, c.name AS category_name,
                   p.unit, p.purchase_price, p.selling_price,
                   COALESCE(i.quantity, 0)     AS quantity,
                   COALESCE(i.min_quantity, 5) AS min_quantity,
                   i.last_updated
            FROM products p
            LEFT JOIN categories c ON p.category_id = c.id
            LEFT JOIN inventory  i ON p.id = i.product_id
            WHERE p.is_active = 1
        """
        params = []
        if search:
            q += " AND (p.name LIKE ? OR p.code LIKE ?)"; params += [f"%{search}%"] * 2
        q += " ORDER BY p.name"
        c = self.get_connection().cursor()
        c.execute(q, params)
        return c.fetchall()

    def get_low_stock(self):
        c = self.get_connection().cursor()
        c.execute("""
            SELECT p.code, p.name, i.quantity, i.min_quantity, c.name AS category_name
            FROM inventory i
            JOIN products p ON i.product_id = p.id
            LEFT JOIN categories c ON p.category_id = c.id
            WHERE i.quantity <= i.min_quantity AND p.is_active = 1
            ORDER BY (i.quantity - i.min_quantity)
        """)
        return c.fetchall()

    def adjust_inventory(self, product_id, qty_change, ttype, notes="", price=0):
        conn = self.get_connection()
        c = conn.cursor()
        c.execute("""
            UPDATE inventory
            SET quantity = quantity + ?, last_updated = CURRENT_TIMESTAMP
            WHERE product_id = ?
        """, (qty_change, product_id))
        c.execute("""
            INSERT INTO inventory_logs
                (product_id, transaction_type, quantity, price, notes)
            VALUES (?, ?, ?, ?, ?)
        """, (product_id, ttype, qty_change, price, notes))
        conn.commit()

    # ─────────────────────────────────────────────
    # CUSTOMERS
    # ─────────────────────────────────────────────
    def get_customers(self, search=None):
        q = "SELECT * FROM customers WHERE 1=1"
        params = []
        if search:
            q += " AND (name LIKE ? OR phone LIKE ? OR code LIKE ?)"
            params += [f"%{search}%"] * 3
        q += " ORDER BY name"
        c = self.get_connection().cursor()
        c.execute(q, params)
        return c.fetchall()

    def add_customer(self, data):
        conn = self.get_connection()
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM customers")
        n = c.fetchone()[0]
        code = data.get('code') or f"KH{n + 1:04d}"
        c.execute("""
            INSERT INTO customers (code, name, phone, email, address, notes)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (code, data['name'], data.get('phone', ''), data.get('email', ''),
              data.get('address', ''), data.get('notes', '')))
        conn.commit()
        return c.lastrowid

    def update_customer(self, cid, data):
        conn = self.get_connection()
        conn.execute("""
            UPDATE customers SET name=?, phone=?, email=?, address=?, notes=?
            WHERE id=?
        """, (data['name'], data.get('phone', ''), data.get('email', ''),
              data.get('address', ''), data.get('notes', ''), cid))
        conn.commit()

    def delete_customer(self, cid):
        conn = self.get_connection()
        conn.execute("DELETE FROM customers WHERE id=?", (cid,))
        conn.commit()

    # ─────────────────────────────────────────────
    # SUPPLIERS
    # ─────────────────────────────────────────────
    def get_suppliers(self, search=None):
        q = "SELECT * FROM suppliers WHERE 1=1"
        params = []
        if search:
            q += " AND (name LIKE ? OR phone LIKE ?)"; params += [f"%{search}%"] * 2
        q += " ORDER BY name"
        c = self.get_connection().cursor()
        c.execute(q, params)
        return c.fetchall()

    def add_supplier(self, data):
        conn = self.get_connection()
        c = conn.cursor()
        c.execute("""
            INSERT INTO suppliers
                (name, contact_person, phone, email, address, tax_code, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (data['name'], data.get('contact_person', ''), data.get('phone', ''),
              data.get('email', ''), data.get('address', ''),
              data.get('tax_code', ''), data.get('notes', '')))
        conn.commit()
        return c.lastrowid

    def update_supplier(self, sid, data):
        conn = self.get_connection()
        conn.execute("""
            UPDATE suppliers
            SET name=?, contact_person=?, phone=?, email=?,
                address=?, tax_code=?, notes=?
            WHERE id=?
        """, (data['name'], data.get('contact_person', ''), data.get('phone', ''),
              data.get('email', ''), data.get('address', ''),
              data.get('tax_code', ''), data.get('notes', ''), sid))
        conn.commit()

    def delete_supplier(self, sid):
        conn = self.get_connection()
        conn.execute("DELETE FROM suppliers WHERE id=?", (sid,))
        conn.commit()

    # ─────────────────────────────────────────────
    # INVOICES
    # ─────────────────────────────────────────────
    def generate_invoice_number(self):
        today = datetime.now().strftime("%Y%m%d")
        c = self.get_connection().cursor()
        c.execute("SELECT COUNT(*) FROM invoices WHERE invoice_number LIKE ?",
                  (f"HD{today}%",))
        n = c.fetchone()[0]
        return f"HD{today}{n + 1:03d}"

    def create_invoice(self, inv_data, items):
        conn = self.get_connection()
        c = conn.cursor()
        try:
            c.execute("""
                INSERT INTO invoices
                    (invoice_number, customer_id, subtotal, discount_pct,
                     discount_amt, tax_pct, tax_amt, total_amount,
                     paid_amount, payment_method, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (inv_data['invoice_number'], inv_data.get('customer_id'),
                  inv_data['subtotal'], inv_data.get('discount_pct', 0),
                  inv_data.get('discount_amt', 0), inv_data.get('tax_pct', 0),
                  inv_data.get('tax_amt', 0), inv_data['total_amount'],
                  inv_data.get('paid_amount', inv_data['total_amount']),
                  inv_data.get('payment_method', 'cash'),
                  inv_data.get('notes', '')))
            inv_id = c.lastrowid

            for item in items:
                c.execute("""
                    INSERT INTO invoice_items
                        (invoice_id, product_id, quantity, unit_price,
                         discount_pct, subtotal)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (inv_id, item['product_id'], item['quantity'],
                      item['unit_price'], item.get('discount_pct', 0),
                      item['subtotal']))
                c.execute("""
                    UPDATE inventory
                    SET quantity = quantity - ?,
                        last_updated = CURRENT_TIMESTAMP
                    WHERE product_id = ?
                """, (item['quantity'], item['product_id']))
                c.execute("""
                    INSERT INTO inventory_logs
                        (product_id, transaction_type, quantity, price,
                         reference_id, reference_type, notes)
                    VALUES (?, 'export', ?, ?, ?, 'invoice', ?)
                """, (item['product_id'], -item['quantity'],
                      item['unit_price'], inv_id,
                      f"Bán hàng {inv_data['invoice_number']}"))

            if inv_data.get('customer_id'):
                c.execute("""
                    UPDATE customers
                    SET total_purchases = total_purchases + ?
                    WHERE id = ?
                """, (inv_data['total_amount'], inv_data['customer_id']))

            conn.commit()
            return inv_id
        except Exception:
            conn.rollback()
            raise

    def get_invoices(self, search=None, limit=100):
        q = """
            SELECT inv.*, COALESCE(cu.name, 'Khách lẻ') AS customer_name
            FROM invoices inv
            LEFT JOIN customers cu ON inv.customer_id = cu.id
            WHERE 1=1
        """
        params = []
        if search:
            q += " AND (inv.invoice_number LIKE ? OR cu.name LIKE ?)"
            params += [f"%{search}%"] * 2
        q += " ORDER BY inv.created_at DESC LIMIT ?"
        params.append(limit)
        c = self.get_connection().cursor()
        c.execute(q, params)
        return c.fetchall()

    def get_invoice_detail(self, invoice_id):
        c = self.get_connection().cursor()
        c.execute("""
            SELECT inv.*, COALESCE(cu.name, 'Khách lẻ') AS customer_name,
                   cu.phone AS customer_phone
            FROM invoices inv
            LEFT JOIN customers cu ON inv.customer_id = cu.id
            WHERE inv.id = ?
        """, (invoice_id,))
        inv = c.fetchone()
        c.execute("""
            SELECT ii.*, p.name AS product_name, p.code AS product_code, p.unit
            FROM invoice_items ii
            JOIN products p ON ii.product_id = p.id
            WHERE ii.invoice_id = ?
        """, (invoice_id,))
        items = c.fetchall()
        return inv, items

    # ─────────────────────────────────────────────
    # DASHBOARD STATISTICS
    # ─────────────────────────────────────────────
    def get_dashboard_stats(self):
        c = self.get_connection().cursor()
        stats = {}

        c.execute("SELECT COALESCE(SUM(total_amount),0) FROM invoices WHERE DATE(created_at)=DATE('now')")
        stats['today_revenue'] = c.fetchone()[0]

        c.execute("SELECT COALESCE(SUM(total_amount),0) FROM invoices WHERE strftime('%Y-%m',created_at)=strftime('%Y-%m','now')")
        stats['month_revenue'] = c.fetchone()[0]

        c.execute("SELECT COUNT(*) FROM invoices WHERE DATE(created_at)=DATE('now')")
        stats['today_invoices'] = c.fetchone()[0]

        c.execute("SELECT COUNT(*) FROM products WHERE is_active=1")
        stats['total_products'] = c.fetchone()[0]

        c.execute("SELECT COUNT(*) FROM customers")
        stats['total_customers'] = c.fetchone()[0]

        c.execute("""
            SELECT COUNT(*) FROM inventory i
            JOIN products p ON i.product_id=p.id
            WHERE i.quantity <= i.min_quantity AND p.is_active=1
        """)
        stats['low_stock_count'] = c.fetchone()[0]

        c.execute("""
            SELECT inv.invoice_number, inv.total_amount, inv.created_at,
                   COALESCE(cu.name,'Khách lẻ') AS customer_name
            FROM invoices inv
            LEFT JOIN customers cu ON inv.customer_id=cu.id
            ORDER BY inv.created_at DESC LIMIT 8
        """)
        stats['recent_invoices'] = c.fetchall()

        c.execute("""
            SELECT strftime('%m/%Y', created_at) AS month,
                   SUM(total_amount) AS revenue
            FROM invoices
            WHERE created_at >= DATE('now','-5 months')
            GROUP BY strftime('%Y-%m', created_at)
            ORDER BY strftime('%Y-%m', created_at)
        """)
        stats['monthly_revenue'] = c.fetchall()

        # Repair stats
        c.execute("""
            SELECT COUNT(*) FROM repair_orders
            WHERE status NOT IN ('delivered','cancelled')
        """)
        stats['active_repairs'] = c.fetchone()[0]

        c.execute("""
            SELECT COUNT(*) FROM repair_orders
            WHERE DATE(created_at) = DATE('now')
        """)
        stats['today_repairs'] = c.fetchone()[0]

        c.execute("""
            SELECT ro.order_number, ro.customer_name,
                   ro.vehicle_type, ro.vehicle_desc,
                   ro.status, ro.received_date
            FROM repair_orders ro
            WHERE ro.status NOT IN ('delivered','cancelled')
            ORDER BY ro.received_date DESC LIMIT 6
        """)
        stats['active_repair_list'] = c.fetchall()

        return stats

    # ─────────────────────────────────────────────
    # REPAIR SERVICES (Danh mục dịch vụ)
    # ─────────────────────────────────────────────
    def get_repair_services(self, search=None, vehicle_type=None, active_only=True):
        q = "SELECT * FROM repair_services WHERE 1=1"
        params = []
        if active_only:
            q += " AND is_active=1"
        if vehicle_type and vehicle_type != "all":
            q += " AND (vehicle_type=? OR vehicle_type='both')"
            params.append(vehicle_type)
        if search:
            q += " AND (name LIKE ? OR code LIKE ?)"
            params += [f"%{search}%"] * 2
        q += " ORDER BY code"
        c = self.get_connection().cursor()
        c.execute(q, params)
        return c.fetchall()

    def get_repair_service(self, service_id):
        c = self.get_connection().cursor()
        c.execute("SELECT * FROM repair_services WHERE id=?", (service_id,))
        return c.fetchone()

    def generate_service_code(self):
        c = self.get_connection().cursor()
        c.execute("SELECT COUNT(*) FROM repair_services")
        n = c.fetchone()[0]
        return f"DV{n + 1:03d}"

    def add_repair_service(self, data):
        conn = self.get_connection()
        c = conn.cursor()
        c.execute("""
            INSERT INTO repair_services
                (code, name, description, default_price, duration_minutes, vehicle_type)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (data['code'], data['name'], data.get('description', ''),
              data.get('default_price', 0), data.get('duration_minutes', 60),
              data.get('vehicle_type', 'both')))
        conn.commit()
        return c.lastrowid

    def update_repair_service(self, sid, data):
        conn = self.get_connection()
        conn.execute("""
            UPDATE repair_services
            SET code=?, name=?, description=?, default_price=?,
                duration_minutes=?, vehicle_type=?
            WHERE id=?
        """, (data['code'], data['name'], data.get('description', ''),
              data.get('default_price', 0), data.get('duration_minutes', 60),
              data.get('vehicle_type', 'both'), sid))
        conn.commit()

    def deactivate_repair_service(self, sid):
        conn = self.get_connection()
        conn.execute("UPDATE repair_services SET is_active=0 WHERE id=?", (sid,))
        conn.commit()

    # ─────────────────────────────────────────────
    # REPAIR ORDERS (Phiếu sửa chữa)
    # ─────────────────────────────────────────────
    def generate_repair_number(self):
        today = datetime.now().strftime("%Y%m%d")
        c = self.get_connection().cursor()
        c.execute("SELECT COUNT(*) FROM repair_orders WHERE order_number LIKE ?",
                  (f"SC{today}%",))
        n = c.fetchone()[0]
        return f"SC{today}{n + 1:03d}"

    def get_repair_orders(self, search=None, status=None, limit=200):
        q = """
            SELECT ro.*,
                   COALESCE(cu.name, ro.customer_name) AS cust_name,
                   COALESCE(cu.phone, ro.customer_phone) AS cust_phone
            FROM repair_orders ro
            LEFT JOIN customers cu ON ro.customer_id = cu.id
            WHERE 1=1
        """
        params = []
        if status and status != "all":
            q += " AND ro.status=?"; params.append(status)
        if search:
            q += """ AND (ro.order_number LIKE ?
                      OR ro.customer_name LIKE ?
                      OR ro.customer_phone LIKE ?
                      OR ro.vehicle_desc LIKE ?)"""
            params += [f"%{search}%"] * 4
        q += " ORDER BY ro.received_date DESC LIMIT ?"
        params.append(limit)
        c = self.get_connection().cursor()
        c.execute(q, params)
        return c.fetchall()

    def get_repair_order(self, order_id):
        c = self.get_connection().cursor()
        c.execute("""
            SELECT ro.*,
                   COALESCE(cu.name,  ro.customer_name)  AS cust_name,
                   COALESCE(cu.phone, ro.customer_phone) AS cust_phone,
                   cu.address AS cust_address
            FROM repair_orders ro
            LEFT JOIN customers cu ON ro.customer_id = cu.id
            WHERE ro.id = ?
        """, (order_id,))
        order = c.fetchone()

        c.execute("""
            SELECT ros.*, rs.code AS service_code
            FROM repair_order_services ros
            LEFT JOIN repair_services rs ON ros.service_id = rs.id
            WHERE ros.repair_order_id = ?
        """, (order_id,))
        services = c.fetchall()

        c.execute("""
            SELECT rop.*, p.code AS product_code, p.unit
            FROM repair_order_parts rop
            LEFT JOIN products p ON rop.product_id = p.id
            WHERE rop.repair_order_id = ?
        """, (order_id,))
        parts = c.fetchall()

        return order, services, parts

    def create_repair_order(self, data, services, parts):
        """
        data: dict with order header fields
        services: list of {service_id, service_name, price, notes}
        parts: list of {product_id, part_name, quantity, unit_price, subtotal}
        """
        conn = self.get_connection()
        c = conn.cursor()
        try:
            labor_cost = sum(s['price'] for s in services)
            parts_cost = sum(p['subtotal'] for p in parts)
            total      = labor_cost + parts_cost

            c.execute("""
                INSERT INTO repair_orders
                    (order_number, customer_id, customer_name, customer_phone,
                     vehicle_type, vehicle_desc, vehicle_color,
                     issue_desc, technician, status,
                     estimated_done, labor_cost, parts_cost,
                     total_amount, deposit_amount, payment_method, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data['order_number'],
                data.get('customer_id'),
                data.get('customer_name', ''),
                data.get('customer_phone', ''),
                data.get('vehicle_type', 'bicycle'),
                data.get('vehicle_desc', ''),
                data.get('vehicle_color', ''),
                data.get('issue_desc', ''),
                data.get('technician', ''),
                data.get('status', 'received'),
                data.get('estimated_done'),
                labor_cost, parts_cost, total,
                data.get('deposit_amount', 0),
                data.get('payment_method', 'cash'),
                data.get('notes', ''),
            ))
            order_id = c.lastrowid

            for svc in services:
                c.execute("""
                    INSERT INTO repair_order_services
                        (repair_order_id, service_id, service_name, price, notes)
                    VALUES (?, ?, ?, ?, ?)
                """, (order_id, svc.get('service_id'),
                      svc['service_name'], svc['price'],
                      svc.get('notes', '')))

            for part in parts:
                c.execute("""
                    INSERT INTO repair_order_parts
                        (repair_order_id, product_id, part_name,
                         quantity, unit_price, subtotal)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (order_id, part.get('product_id'),
                      part['part_name'], part['quantity'],
                      part['unit_price'], part['subtotal']))
                # Deduct from inventory if linked to product
                if part.get('product_id'):
                    c.execute("""
                        UPDATE inventory
                        SET quantity = quantity - ?,
                            last_updated = CURRENT_TIMESTAMP
                        WHERE product_id = ?
                    """, (part['quantity'], part['product_id']))
                    c.execute("""
                        INSERT INTO inventory_logs
                            (product_id, transaction_type, quantity, price,
                             reference_id, reference_type, notes)
                        VALUES (?, 'export', ?, ?, ?, 'repair', ?)
                    """, (part['product_id'], -part['quantity'],
                          part['unit_price'], order_id,
                          f"Linh kien SC {data['order_number']}"))

            conn.commit()
            return order_id
        except Exception:
            conn.rollback()
            raise

    def update_repair_status(self, order_id, status, notes=""):
        conn = self.get_connection()
        c = conn.cursor()
        updates = {"status": status}
        if status == "completed":
            c.execute("""
                UPDATE repair_orders
                SET status=?, completed_date=CURRENT_TIMESTAMP
                WHERE id=?
            """, (status, order_id))
        elif status == "delivered":
            c.execute("""
                UPDATE repair_orders
                SET status=?, delivered_date=CURRENT_TIMESTAMP
                WHERE id=?
            """, (status, order_id))
        else:
            c.execute("UPDATE repair_orders SET status=? WHERE id=?",
                      (status, order_id))
        conn.commit()

    def update_repair_payment(self, order_id, paid_amount, payment_method="cash"):
        conn = self.get_connection()
        conn.execute("""
            UPDATE repair_orders
            SET paid_amount=?, payment_method=?
            WHERE id=?
        """, (paid_amount, payment_method, order_id))
        conn.commit()

    def update_repair_order(self, order_id, data, services, parts):
        """Full update: replace all services and parts."""
        conn = self.get_connection()
        c = conn.cursor()
        try:
            # Restore inventory for old parts before deleting
            c.execute("""
                SELECT product_id, quantity FROM repair_order_parts
                WHERE repair_order_id=? AND product_id IS NOT NULL
            """, (order_id,))
            old_parts = c.fetchall()
            for op in old_parts:
                c.execute("""
                    UPDATE inventory SET quantity=quantity+?,
                    last_updated=CURRENT_TIMESTAMP WHERE product_id=?
                """, (op['quantity'], op['product_id']))

            c.execute("DELETE FROM repair_order_services WHERE repair_order_id=?", (order_id,))
            c.execute("DELETE FROM repair_order_parts    WHERE repair_order_id=?", (order_id,))

            labor_cost = sum(s['price'] for s in services)
            parts_cost = sum(p['subtotal'] for p in parts)
            total      = labor_cost + parts_cost

            c.execute("""
                UPDATE repair_orders
                SET customer_id=?, customer_name=?, customer_phone=?,
                    vehicle_type=?, vehicle_desc=?, vehicle_color=?,
                    issue_desc=?, technician=?, estimated_done=?,
                    labor_cost=?, parts_cost=?, total_amount=?,
                    deposit_amount=?, payment_method=?, notes=?
                WHERE id=?
            """, (
                data.get('customer_id'), data.get('customer_name', ''),
                data.get('customer_phone', ''),
                data.get('vehicle_type', 'bicycle'),
                data.get('vehicle_desc', ''), data.get('vehicle_color', ''),
                data.get('issue_desc', ''), data.get('technician', ''),
                data.get('estimated_done'),
                labor_cost, parts_cost, total,
                data.get('deposit_amount', 0),
                data.get('payment_method', 'cash'),
                data.get('notes', ''), order_id,
            ))

            for svc in services:
                c.execute("""
                    INSERT INTO repair_order_services
                        (repair_order_id, service_id, service_name, price, notes)
                    VALUES (?, ?, ?, ?, ?)
                """, (order_id, svc.get('service_id'), svc['service_name'],
                      svc['price'], svc.get('notes', '')))

            for part in parts:
                c.execute("""
                    INSERT INTO repair_order_parts
                        (repair_order_id, product_id, part_name,
                         quantity, unit_price, subtotal)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (order_id, part.get('product_id'), part['part_name'],
                      part['quantity'], part['unit_price'], part['subtotal']))
                if part.get('product_id'):
                    c.execute("""
                        UPDATE inventory SET quantity=quantity-?,
                        last_updated=CURRENT_TIMESTAMP WHERE product_id=?
                    """, (part['quantity'], part['product_id']))

            conn.commit()
        except Exception:
            conn.rollback()
            raise

    def cancel_repair_order(self, order_id):
        conn = self.get_connection()
        c = conn.cursor()
        try:
            # Restore parts to inventory
            c.execute("""
                SELECT product_id, quantity FROM repair_order_parts
                WHERE repair_order_id=? AND product_id IS NOT NULL
            """, (order_id,))
            for row in c.fetchall():
                c.execute("""
                    UPDATE inventory SET quantity=quantity+?,
                    last_updated=CURRENT_TIMESTAMP WHERE product_id=?
                """, (row['quantity'], row['product_id']))
            c.execute("""
                UPDATE repair_orders SET status='cancelled' WHERE id=?
            """, (order_id,))
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    # ─────────────────────────────────────────────
    # USER MANAGEMENT
    # ─────────────────────────────────────────────
    def init_users(self):
        conn = self.get_connection()
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                username      TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name     TEXT NOT NULL,
                role          TEXT DEFAULT 'staff',
                is_active     INTEGER DEFAULT 1,
                last_login    TIMESTAMP,
                created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        conn.commit()
        # Seed default admin if no users exist
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM users")
        if c.fetchone()[0] == 0:
            import hashlib
            pw = hashlib.sha256("admin123".encode()).hexdigest()
            c.execute("""
                INSERT INTO users (username, password_hash, full_name, role)
                VALUES ('admin', ?, 'Quan tri vien', 'admin')
            """, (pw,))
            conn.commit()

    def verify_login(self, username, password):
        import hashlib
        pw_hash = hashlib.sha256(password.encode()).hexdigest()
        c = self.get_connection().cursor()
        c.execute("""
            SELECT * FROM users
            WHERE username=? AND password_hash=? AND is_active=1
        """, (username, pw_hash))
        user = c.fetchone()
        if user:
            self.get_connection().execute(
                "UPDATE users SET last_login=CURRENT_TIMESTAMP WHERE id=?",
                (user['id'],))
            self.get_connection().commit()
        return user

    def get_users(self):
        c = self.get_connection().cursor()
        c.execute("SELECT id,username,full_name,role,is_active,last_login,created_at FROM users ORDER BY role,full_name")
        return c.fetchall()

    def add_user(self, data):
        import hashlib
        pw = hashlib.sha256(data['password'].encode()).hexdigest()
        conn = self.get_connection()
        c = conn.cursor()
        c.execute("""
            INSERT INTO users (username, password_hash, full_name, role)
            VALUES (?, ?, ?, ?)
        """, (data['username'], pw, data['full_name'], data.get('role','staff')))
        conn.commit()
        return c.lastrowid

    def update_user(self, uid, data):
        import hashlib
        conn = self.get_connection()
        if data.get('password'):
            pw = hashlib.sha256(data['password'].encode()).hexdigest()
            conn.execute("""
                UPDATE users SET full_name=?, role=?, password_hash=? WHERE id=?
            """, (data['full_name'], data['role'], pw, uid))
        else:
            conn.execute("""
                UPDATE users SET full_name=?, role=? WHERE id=?
            """, (data['full_name'], data['role'], uid))
        conn.commit()

    def toggle_user_active(self, uid, active):
        conn = self.get_connection()
        conn.execute("UPDATE users SET is_active=? WHERE id=?", (1 if active else 0, uid))
        conn.commit()

    def change_password(self, uid, new_password):
        import hashlib
        pw = hashlib.sha256(new_password.encode()).hexdigest()
        conn = self.get_connection()
        conn.execute("UPDATE users SET password_hash=? WHERE id=?", (pw, uid))
        conn.commit()

    # ─────────────────────────────────────────────
    # REPORT QUERIES
    # ─────────────────────────────────────────────
    def report_revenue_by_day(self, from_date, to_date):
        c = self.get_connection().cursor()
        c.execute("""
            SELECT DATE(created_at) as day,
                   COUNT(*) as invoice_count,
                   SUM(total_amount) as revenue,
                   SUM(total_amount - paid_amount) as unpaid
            FROM invoices
            WHERE DATE(created_at) BETWEEN ? AND ?
            GROUP BY DATE(created_at)
            ORDER BY day
        """, (from_date, to_date))
        return c.fetchall()

    def report_revenue_by_month(self, year):
        c = self.get_connection().cursor()
        c.execute("""
            SELECT strftime('%m', created_at) as month,
                   COUNT(*) as invoice_count,
                   SUM(total_amount) as revenue,
                   SUM(discount_amt) as total_discount
            FROM invoices
            WHERE strftime('%Y', created_at) = ?
            GROUP BY strftime('%m', created_at)
            ORDER BY month
        """, (str(year),))
        return c.fetchall()

    def report_top_products(self, from_date, to_date, limit=20):
        c = self.get_connection().cursor()
        c.execute("""
            SELECT p.code, p.name, c.name as category_name, p.unit,
                   SUM(ii.quantity) as total_qty,
                   SUM(ii.subtotal) as total_revenue,
                   COUNT(DISTINCT ii.invoice_id) as invoice_count
            FROM invoice_items ii
            JOIN products p ON ii.product_id = p.id
            LEFT JOIN categories c ON p.category_id = c.id
            JOIN invoices inv ON ii.invoice_id = inv.id
            WHERE DATE(inv.created_at) BETWEEN ? AND ?
            GROUP BY p.id
            ORDER BY total_revenue DESC
            LIMIT ?
        """, (from_date, to_date, limit))
        return c.fetchall()

    def report_top_customers(self, from_date, to_date, limit=20):
        c = self.get_connection().cursor()
        c.execute("""
            SELECT COALESCE(cu.name,'Khach le') as customer_name,
                   cu.phone,
                   COUNT(inv.id) as invoice_count,
                   SUM(inv.total_amount) as total_spent,
                   AVG(inv.total_amount) as avg_order
            FROM invoices inv
            LEFT JOIN customers cu ON inv.customer_id = cu.id
            WHERE DATE(inv.created_at) BETWEEN ? AND ?
            GROUP BY inv.customer_id
            ORDER BY total_spent DESC
            LIMIT ?
        """, (from_date, to_date, limit))
        return c.fetchall()

    def report_repair_summary(self, from_date, to_date):
        c = self.get_connection().cursor()
        c.execute("""
            SELECT
                COUNT(*) as total_orders,
                SUM(CASE WHEN status='delivered' THEN 1 ELSE 0 END) as delivered,
                SUM(CASE WHEN status='cancelled' THEN 1 ELSE 0 END) as cancelled,
                SUM(CASE WHEN status NOT IN ('delivered','cancelled') THEN 1 ELSE 0 END) as in_progress,
                COALESCE(SUM(total_amount),0) as total_revenue,
                COALESCE(SUM(labor_cost),0)  as labor_revenue,
                COALESCE(SUM(parts_cost),0)  as parts_revenue,
                COALESCE(SUM(paid_amount),0) as total_paid
            FROM repair_orders
            WHERE DATE(received_date) BETWEEN ? AND ?
        """, (from_date, to_date))
        return c.fetchone()

    def report_repair_by_type(self, from_date, to_date):
        c = self.get_connection().cursor()
        c.execute("""
            SELECT vehicle_type,
                   COUNT(*) as total,
                   COALESCE(SUM(total_amount),0) as revenue
            FROM repair_orders
            WHERE DATE(received_date) BETWEEN ? AND ?
            GROUP BY vehicle_type
        """, (from_date, to_date))
        return c.fetchall()

    def report_inventory_value(self):
        c = self.get_connection().cursor()
        c.execute("""
            SELECT p.code, p.name, cat.name as category_name,
                   p.unit, p.purchase_price, p.selling_price,
                   COALESCE(i.quantity,0) as quantity,
                   COALESCE(i.quantity,0)*p.purchase_price as cost_value,
                   COALESCE(i.quantity,0)*p.selling_price  as sell_value
            FROM products p
            LEFT JOIN categories cat ON p.category_id=cat.id
            LEFT JOIN inventory i   ON p.id=i.product_id
            WHERE p.is_active=1
            ORDER BY cat.name, p.name
        """)
        return c.fetchall()

    def report_top_services(self, from_date, to_date, limit=20):
        c = self.get_connection().cursor()
        c.execute("""
            SELECT ros.service_name,
                   COUNT(*) as usage_count,
                   SUM(ros.price) as total_revenue
            FROM repair_order_services ros
            JOIN repair_orders ro ON ros.repair_order_id = ro.id
            WHERE DATE(ro.received_date) BETWEEN ? AND ?
            GROUP BY ros.service_name
            ORDER BY total_revenue DESC
            LIMIT ?
        """, (from_date, to_date, limit))
        return c.fetchall()
