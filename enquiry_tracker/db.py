import os
import sqlite3

from flask import g


def get_connection():
    """Open the database. Every part of the app must use this function.

    The file name comes from the DATABASE_PATH environment variable
    (default: app.db). Foreign keys are switched on here, because SQLite
    ignores them unless every connection asks for them.
    """
    path = os.environ.get("DATABASE_PATH", "app.db")
    conn = sqlite3.connect(path)
    # Lets us read columns by name, e.g. row["customer_name"]
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_db():
    """Return the connection for this request, opening it if needed."""
    if "db" not in g:
        g.db = get_connection()
    return g.db


def close_db(e=None):
    """Close the connection at the end of the request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_app(app):
    """Register the close function with the Flask app."""
    app.teardown_appcontext(close_db)


# The functions below do not commit. The code that calls them decides when
# to call db.commit(), so a customer and its enquiry can be saved together.


# ---------- customers ----------

def add_customer(db, name, phone, email):
    """Insert a customer and return the new customer's id."""
    cursor = db.execute(
        "INSERT INTO customer (name, phone, email) VALUES (?, ?, ?)",
        (name, phone, email),
    )
    return cursor.lastrowid


def get_customer(db, customer_id):
    """Return one customer, or None if there is no such customer."""
    return db.execute(
        "SELECT * FROM customer WHERE id = ?", (customer_id,)
    ).fetchone()


def list_customers(db):
    """Return all customers, ordered by name."""
    return db.execute("SELECT * FROM customer ORDER BY name, id").fetchall()


def update_customer(db, customer_id, name, phone, email):
    """Change a customer. Returns True if a row was changed, False if not found."""
    cursor = db.execute(
        "UPDATE customer SET name = ?, phone = ?, email = ? WHERE id = ?",
        (name, phone, email, customer_id),
    )
    return cursor.rowcount > 0


def delete_customer(db, customer_id):
    """Delete a customer. Returns True if a row was deleted, False if not found.

    If the customer still has enquiries, the database blocks this (RESTRICT)
    and sqlite3.IntegrityError is raised for the caller to handle.
    """
    cursor = db.execute("DELETE FROM customer WHERE id = ?", (customer_id,))
    return cursor.rowcount > 0


# ---------- enquiries ----------

def add_enquiry(db, customer_id, service_type, description, follow_up_date):
    """Insert an enquiry and return its id.

    status and created_at are left out on purpose: the database fills them
    in (status starts as New, created_at is the current time in UTC).
    """
    cursor = db.execute(
        "INSERT INTO enquiry (customer_id, service_type, description, follow_up_date) "
        "VALUES (?, ?, ?, ?)",
        (customer_id, service_type, description, follow_up_date),
    )
    return cursor.lastrowid


def get_enquiry(db, enquiry_id):
    """Return one enquiry with its customer's details, or None if not found."""
    return db.execute(
        "SELECT enquiry.*, customer.name AS customer_name, "
        "customer.phone AS phone, customer.email AS email "
        "FROM enquiry JOIN customer ON customer.id = enquiry.customer_id "
        "WHERE enquiry.id = ?",
        (enquiry_id,),
    ).fetchone()


def list_enquiries(db):
    """Return all enquiries with their customer's details, newest first."""
    return db.execute(
        "SELECT enquiry.*, customer.name AS customer_name, "
        "customer.phone AS phone, customer.email AS email "
        "FROM enquiry JOIN customer ON customer.id = enquiry.customer_id "
        "ORDER BY enquiry.created_at DESC, enquiry.id DESC"
    ).fetchall()


def update_enquiry(db, enquiry_id, service_type, description, status, follow_up_date):
    """Change an enquiry. Returns True if a row was changed, False if not found."""
    cursor = db.execute(
        "UPDATE enquiry SET service_type = ?, description = ?, status = ?, "
        "follow_up_date = ? WHERE id = ?",
        (service_type, description, status, follow_up_date, enquiry_id),
    )
    return cursor.rowcount > 0


def update_enquiry_status(db, enquiry_id, status):
    """Change only the status. Returns True if a row was changed, False if not found."""
    cursor = db.execute(
        "UPDATE enquiry SET status = ? WHERE id = ?", (status, enquiry_id)
    )
    return cursor.rowcount > 0


def delete_enquiry(db, enquiry_id):
    """Delete an enquiry. Returns True if a row was deleted, False if not found."""
    cursor = db.execute("DELETE FROM enquiry WHERE id = ?", (enquiry_id,))
    return cursor.rowcount > 0
