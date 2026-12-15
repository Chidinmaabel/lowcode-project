import os
from datetime import date
import secrets
import sqlite3
from flask import Flask, abort, redirect, render_template, request, url_for, session

from db import (
    add_customer,
    add_enquiry,
    get_db,
    get_enquiry,
    init_app,
    list_enquiries,
    update_enquiry_status,
)

# The only statuses the database accepts. Spelling and capital letters matter.
STATUSES = ["New", "Contacted", "Quoted", "Won", "Lost"]

# Maximum lengths. These match the CHECK rules in schema/001_initial.sql.
MAX_NAME = 100
MAX_PHONE = 20
MAX_EMAIL = 254
MAX_SERVICE_TYPE = 100
MAX_DESCRIPTION = 2000


def clean_form(form):
    """Read the form fields, tidy them, and check the required ones.

    Returns (data, errors). errors is empty if everything is valid.
    """
    data = {
        "customer_name": form.get("customer_name", "").strip(),
        "phone": form.get("phone", "").strip(),
        "email": form.get("email", "").strip(),
        "service_type": form.get("service_type", "").strip(),
        "description": form.get("description", "").strip(),
        "follow_up_date": form.get("follow_up_date", "").strip(),
    }

    errors = {}

    if not data["customer_name"]:
        errors["customer_name"] = "Customer name is required."
    elif len(data["customer_name"]) > MAX_NAME:
        errors["customer_name"] = (
            f"Customer name must be {MAX_NAME} characters or fewer."
        )

    # At least one of phone or email is needed (either one, or both).
    if not data["phone"] and not data["email"]:
        errors["contact"] = "Please give a phone number, an email address, or both."

    if len(data["phone"]) > MAX_PHONE:
        errors["phone"] = f"Phone must be {MAX_PHONE} characters or fewer."

    if len(data["email"]) > MAX_EMAIL:
        errors["email"] = f"Email must be {MAX_EMAIL} characters or fewer."

    if len(data["service_type"]) > MAX_SERVICE_TYPE:
        errors["service_type"] = (
            f"Service type must be {MAX_SERVICE_TYPE} characters or fewer."
        )

    if len(data["description"]) > MAX_DESCRIPTION:
        errors["description"] = (
            f"Description must be {MAX_DESCRIPTION} characters or fewer."
        )

    # OUTSTANDING (to review with my tutor): the rule "a follow-up date must
    # not be earlier than the business's local calendar date on which the
    # enquiry was created" is NOT checked yet. It needs the business time
    # zone setting, and that needs time zone data that is not available
    # without adding a new library. For now we only check that the date is
    # a real date.
    if data["follow_up_date"]:
        try:
            parsed = date.fromisoformat(data["follow_up_date"])
        except ValueError:
            errors["follow_up_date"] = "Please enter a valid follow-up date."
        else:
            # Always store it as YYYY-MM-DD, as the data model says.
            data["follow_up_date"] = parsed.isoformat()
    return data, errors


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or os.urandom(32)

    init_app(app)
    @app.before_request
    def protect_post_requests():
        if request.method == "POST":
            token = session.get("_csrf_token")
            submitted_token = request.form.get("_csrf_token")

            if not token or not submitted_token:
                abort(400)

            if not secrets.compare_digest(token, submitted_token):
                abort(400)

    @app.context_processor
    def inject_csrf_token():
        def generate_csrf_token():
            if "_csrf_token" not in session:
                session["_csrf_token"] = secrets.token_hex(32)
            return session["_csrf_token"]

        return {"csrf_token": generate_csrf_token}
    # GET / : list all enquiries, newest first
    @app.route("/")
    def index():
        db = get_db()
        enquiries = list_enquiries(db)
        return render_template("index.html", enquiries=enquiries)

    # GET /enquiry/new : show the empty form
    @app.route("/enquiry/new")
    def new_enquiry():
        return render_template("enquiry_form.html", data={}, errors={})

    # POST /enquiry : validate, save, redirect to /
    @app.route("/enquiry", methods=["POST"])
    def create_enquiry():
        data, errors = clean_form(request.form)

        if errors:
            # Show the form again with messages and the values already typed
            return render_template(
                "enquiry_form.html", data=data, errors=errors
            ), 400

        db = get_db()
        try:
            # Every enquiry gets its own new customer record for now.
            customer_id = add_customer(
                db,
                data["customer_name"],
                data["phone"] or None,
                data["email"] or None,
            )
            add_enquiry(
                db,
                customer_id,
                data["service_type"] or None,
                data["description"] or None,
                data["follow_up_date"] or None,
            )
            # One commit for both, so either both are saved or neither is.
            db.commit()
        except sqlite3.IntegrityError:
            db.rollback()
            errors["form"] = (
                "Sorry, the enquiry could not be saved because the database "
                "rejected some of the details. Please check the form and try again."
            )
            return render_template(
                "enquiry_form.html", data=data, errors=errors
            ), 400
        return redirect(url_for("index"))

    # GET /enquiry/<id> : show one enquiry
    @app.route("/enquiry/<int:enquiry_id>")
    def show_enquiry(enquiry_id):
        db = get_db()
        enquiry = get_enquiry(db, enquiry_id)
        if enquiry is None:
            abort(404)
        return render_template(
            "enquiry_detail.html", enquiry=enquiry, statuses=STATUSES
        )

    # POST /enquiry/<id>/status : change status, redirect back to the enquiry
    @app.route("/enquiry/<int:enquiry_id>/status", methods=["POST"])
    def change_status(enquiry_id):
        new_status = request.form.get("status", "")
        if new_status not in STATUSES:
            abort(400)

        db = get_db()
        enquiry = get_enquiry(db, enquiry_id)
        if enquiry is None:
            abort(404)

        update_enquiry_status(db, enquiry_id, new_status)
        db.commit()
        return redirect(url_for("show_enquiry", enquiry_id=enquiry_id))

    return app
