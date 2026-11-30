
import os
import re
import sqlite3
from pathlib import Path

from flask import (
    Flask,
    request,
    render_template,
    render_template_string,
    redirect,
    url_for,
    flash,
    jsonify,
)

import database as db


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
TEMPLATE_DIR = BASE_DIR / "templates"

app = Flask(
    __name__,
    template_folder=str(TEMPLATE_DIR),
    static_folder=str(BASE_DIR / "static"),
)

# Set SECRET_KEY in the environment before deployment.
# The fallback is for local development only.
app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "local-development-key-change-before-deployment"
)

app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

db.init_db()


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def clean_text(value, field_name, max_length=150):
    """Validate and normalize a required text field."""
    if not isinstance(value, str):
        raise ValueError(f"{field_name} is required.")

    value = value.strip()

    if not value:
        raise ValueError(f"{field_name} is required.")

    if len(value) > max_length:
        raise ValueError(
            f"{field_name} must be at most {max_length} characters."
        )

    return value


def get_input(name):
    """Read a field from JSON or a standard HTML form."""
    if request.is_json:
        data = request.get_json(silent=True) or {}
        return data.get(name)

    return request.form.get(name)


def wants_json():
    """Determine whether this request expects JSON output."""
    return (
        request.is_json
        or request.path.startswith("/api/")
        or request.accept_mimetypes.best == "application/json"
    )


def respond_error(message, status_code=400):
    """Return an API error or a form-friendly error."""
    if wants_json():
        return jsonify({"success": False, "error": message}), status_code

    flash(message, "error")
    return redirect(request.referrer or url_for("dashboard"))


def page(template_name, fallback_html, **context):
    """
    Render a real template if it exists.
    Until Step 4 creates the templates, display a basic fallback.
    """
    if (TEMPLATE_DIR / template_name).is_file():
        return render_template(template_name, **context)

    return render_template_string(fallback_html, **context)


def product_form_data():
    """Validate the product registration fields."""
    product_id = clean_text(
        get_input("product_id"), "Product ID", 50
    )
    name = clean_text(get_input("name"), "Product name", 150)
    category = clean_text(get_input("category"), "Category", 100)
    manufacturer = clean_text(
        get_input("manufacturer"), "Manufacturer", 150
    )
    origin = clean_text(get_input("origin"), "Origin", 150)
    production_date = clean_text(
        get_input("production_date"), "Production date", 10
    )

    # Product IDs are kept URL-friendly and easy to scan.
    if not re.fullmatch(r"[A-Za-z0-9_-]+", product_id):
        raise ValueError(
            "Product ID may contain only letters, numbers, "
            "hyphens and underscores."
        )

    # Validate the date format and reject impossible dates.
    from datetime import date

    try:
        date.fromisoformat(production_date)
    except ValueError:
        raise ValueError("Production date must be a valid YYYY-MM-DD date.")

    return {
        "product_id": product_id,
        "name": name,
        "category": category,
        "manufacturer": manufacturer,
        "origin": origin,
        "production_date": production_date,
    }


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/")
def index():
    stats = db.get_dashboard_stats()

    return page(
        "index.html",
        """
        <!doctype html>
        <html lang="en">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>ChainTrace | Supply Chain</title>
            <style>
                body {
                    margin: 0; padding: 40px 20px;
                    background: #080d1b; color: #edf4ff;
                    font-family: Arial, sans-serif;
                }
                main {
                    max-width: 900px; margin: auto;
                    padding: 32px; border: 1px solid #263957;
                    border-radius: 20px; background: #101a2e;
                }
                h1 { color: #58e0ef; }
                a, button {
                    display: inline-block; margin: 8px 8px 8px 0;
                    padding: 12px 16px; border-radius: 8px;
                    background: #123e55; color: white;
                    border: 1px solid #2b8199; text-decoration: none;
                    cursor: pointer;
                }
                .stats { display: flex; flex-wrap: wrap; gap: 16px; }
                .stat {
                    padding: 18px; min-width: 150px;
                    background: #17253c; border-radius: 12px;
                }
                code { overflow-wrap: anywhere; }
            </style>
        </head>
        <body>
        <main>
            <p>BLOCKCHAIN SUPPLY CHAIN TRACKING</p>
            <h1>ChainTrace</h1>
            <p>Your Flask backend is running.</p>
            <div class="stats">
                <div class="stat">Products<br><h2>{{ stats.total_products }}</h2></div>
                <div class="stat">Tracking events<br><h2>{{ stats.total_events }}</h2></div>
                <div class="stat">Locations<br><h2>{{ stats.total_locations }}</h2></div>
                <div class="stat">Chain valid<br><h2>{{ "YES" if stats.chain_valid else "NO" }}</h2></div>
            </div>
            <p>
                <a href="{{ url_for('dashboard') }}">Dashboard</a>
                <a href="{{ url_for('add_product') }}">Register product</a>
                <a href="{{ url_for('track_product') }}">Track product</a>
                <a href="{{ url_for('verify_chain') }}">Verify blockchain</a>
            </p>
            <p>API test: <a href="/api/health">Health status</a></p>
        </main>
        </body>
        </html>
        """,
        stats=stats,
    )


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

@app.route("/dashboard")
def dashboard():
    stats = db.get_dashboard_stats()
    products = db.get_all_products()

    return page(
        "dashboard.html",
        """
        <!doctype html>
        <html lang="en">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>Dashboard | ChainTrace</title>
        </head>
        <body style="font-family:Arial;background:#080d1b;color:#edf4ff;padding:30px">
            <h1>Supply Chain Dashboard</h1>
            <p>Products: {{ stats.total_products }}</p>
            <p>Tracking events: {{ stats.total_events }}</p>
            <p>Locations: {{ stats.total_locations }}</p>
            <p>Blockchain valid: {{ stats.chain_valid }}</p>
            <p><a href="/" style="color:#58e0ef">Home</a></p>
            <h2>Products</h2>
            <ul>
            {% for product in products %}
                <li>
                    {{ product.name }} — {{ product.product_id }}
                    — {{ product.current_status or "Registered" }}
                    <a href="{{ url_for('product_history', product_id=product.product_id) }}">
                        View history
                    </a>
                </li>
            {% else %}
                <li>No products registered yet.</li>
            {% endfor %}
            </ul>
        </body>
        </html>
        """,
        stats=stats,
        products=products,
    )


# --------------------------------------------------
# PRODUCT REGISTRATION
# --------------------------------------------------

@app.route("/add-product", methods=["GET", "POST"])
def add_product():
    if request.method == "GET":
        return page(
            "add_product.html",
            """
            <!doctype html>
            <html lang="en">
            <head><meta charset="utf-8"><title>Register Product</title></head>
            <body style="font-family:Arial;max-width:650px;margin:40px auto">
                <h1>Register a Product</h1>
                <form method="post">
                    <label>Product ID <input name="product_id" required></label><br><br>
                    <label>Product name <input name="name" required></label><br><br>
                    <label>Category <input name="category" required></label><br><br>
                    <label>Manufacturer <input name="manufacturer" required></label><br><br>
                    <label>Origin <input name="origin" required></label><br><br>
                    <label>Production date <input type="date" name="production_date" required></label><br><br>
                    <button type="submit">Register product</button>
                </form>
                <p><a href="/">Home</a></p>
            </body>
            </html>
            """,
        )

    try:
        data = product_form_data()

        db.register_product(
            data["product_id"],
            data["name"],
            data["category"],
            data["manufacturer"],
            data["origin"],
            data["production_date"],
        )

        # Record registration as the first event.
        db.add_tracking_event(
            data["product_id"],
            "Product registered",
            data["origin"],
            "Manufacturer",
        )

        if wants_json():
            return jsonify({
                "success": True,
                "message": "Product registered successfully.",
                "product": db.get_product(data["product_id"]),
                "history": db.get_product_history(data["product_id"]),
            }), 201

        flash("Product registered successfully.", "success")
        return redirect(
            url_for("product_history", product_id=data["product_id"])
        )

    except ValueError as exc:
        return respond_error(str(exc))

    except sqlite3.IntegrityError:
        return respond_error(
            "That product ID already exists, or a database constraint was violated.",
            409,
        )


@app.route("/api/products", methods=["GET", "POST"])
def api_products():
    if request.method == "GET":
        return jsonify({
            "success": True,
            "products": db.get_all_products(),
        })

    return add_product()


# --------------------------------------------------
# UPDATE TRACKING
# --------------------------------------------------

@app.route("/update-tracking", methods=["GET", "POST"])
def update_tracking():
    if request.method == "GET":
        products = db.get_all_products()

        return page(
            "update_tracking.html",
            """
            <!doctype html>
            <html lang="en">
            <head><meta charset="utf-8"><title>Update Tracking</title></head>
            <body style="font-family:Arial;max-width:650px;margin:40px auto">
                <h1>Update Product Tracking</h1>
                <form method="post">
                    <label>Product
                        <select name="product_id" required>
                        {% for p in products %}
                            <option value="{{ p.product_id }}">
                                {{ p.name }} ({{ p.product_id }})
                            </option>
                        {% endfor %}
                        </select>
                    </label><br><br>
                    <label>Event
                        <select name="event" required>
                            <option>Manufactured</option>
                            <option>Stored in warehouse</option>
                            <option>Dispatched</option>
                            <option>In transit</option>
                            <option>Received by distributor</option>
                            <option>Delivered to retailer</option>
                            <option>Delivered to customer</option>
                        </select>
                    </label><br><br>
                    <label>Location <input name="location" required></label><br><br>
                    <label>Actor / participant <input name="actor" required></label><br><br>
                    <button type="submit">Save tracking event</button>
                </form>
                <p><a href="/">Home</a></p>
            </body>
            </html>
            """,
            products=products,
        )

    try:
        product_id = clean_text(get_input("product_id"), "Product ID", 50)
        event = clean_text(get_input("event"), "Event", 150)
        location = clean_text(get_input("location"), "Location", 150)
        actor = clean_text(get_input("actor") or "System", "Actor", 100)

        if not re.fullmatch(r"[A-Za-z0-9_-]+", product_id):
            raise ValueError("Invalid product ID format.")

        if not db.get_product(product_id):
            return respond_error("Product not found.", 404)

        block = db.add_tracking_event(
            product_id, event, location, actor
        )

        if wants_json():
            return jsonify({
                "success": True,
                "message": "Tracking event added.",
                "block": block,
                "chain_valid": db.verify_database_chain(),
            }), 201

        flash("Tracking event added successfully.", "success")
        return redirect(
            url_for("product_history", product_id=product_id)
        )

    except ValueError as exc:
        return respond_error(str(exc))

    except sqlite3.IntegrityError:
        return respond_error(
            "The event could not be saved because a database constraint was violated.",
            409,
        )


@app.route("/api/tracking", methods=["POST"])
def api_tracking():
    return update_tracking()


# --------------------------------------------------
# PRODUCT TRACKING HISTORY
# --------------------------------------------------

@app.route("/track", methods=["GET", "POST"])
def track_product():
    if request.method == "POST":
        product_id = request.form.get("product_id", "").strip()
        return redirect(
            url_for("product_history", product_id=product_id)
        )

    return page(
        "track_product.html",
        """
        <!doctype html>
        <html lang="en">
        <head><meta charset="utf-8"><title>Track Product</title></head>
        <body style="font-family:Arial;max-width:650px;margin:40px auto">
            <h1>Track a Product</h1>
            <form method="post">
                <label>Product ID
                    <input name="product_id" required maxlength="50">
                </label>
                <button type="submit">Track</button>
            </form>
            <p><a href="/">Home</a></p>
        </body>
        </html>
        """,
    )


@app.route("/track/<product_id>")
def product_history(product_id):
    product = db.get_product(product_id)
    history = db.get_product_history(product_id)
    chain_valid = db.verify_database_chain()

    if not product:
        if wants_json():
            return jsonify({
                "success": False,
                "error": "Product not found.",
            }), 404

        return (
            render_template_string(
                """
                <h1>Product not found</h1>
                <p>No product exists with that ID.</p>
                <a href="{{ url_for('track_product') }}">Try again</a>
                """,
            ),
            404,
        )

    return page(
        "track_product.html",
        """
        <!doctype html>
        <html lang="en">
        <head><meta charset="utf-8"><title>Product History</title></head>
        <body style="font-family:Arial;max-width:900px;margin:40px auto">
            <h1>{{ product.name }}</h1>
            <p>Product ID: {{ product.product_id }}</p>
            <p>Category: {{ product.category }}</p>
            <p>Manufacturer: {{ product.manufacturer }}</p>
            <p>Origin: {{ product.origin }}</p>
            <p>Blockchain valid: {{ chain_valid }}</p>
            <h2>Journey</h2>
            <ol>
            {% for event in history %}
                <li>
                    {{ event.event }} — {{ event.location }}
                    — {{ event.timestamp }}
                    <details>
                        <summary>View block hashes</summary>
                        <p>Previous: {{ event.previous_hash }}</p>
                        <p>Hash: {{ event.hash }}</p>
                    </details>
                </li>
            {% else %}
                <li>No tracking events.</li>
            {% endfor %}
            </ol>
            <a href="{{ url_for('track_product') }}">Track another product</a>
        </body>
        </html>
        """,
        product=product,
        history=history,
        chain_valid=chain_valid,
    )


@app.route("/api/products/<product_id>")
def api_product_history(product_id):
    product = db.get_product(product_id)

    if not product:
        return jsonify({
            "success": False,
            "error": "Product not found.",
        }), 404

    return jsonify({
        "success": True,
        "product": product,
        "history": db.get_product_history(product_id),
        "chain_valid": db.verify_database_chain(),
    })


# --------------------------------------------------
# BLOCKCHAIN VERIFICATION
# --------------------------------------------------

@app.route("/verify")
def verify_chain():
    valid = db.verify_database_chain()
    stats = db.get_dashboard_stats()

    if wants_json():
        return jsonify({
            "success": True,
            "chain_valid": valid,
            "total_products": stats["total_products"],
            "total_events": stats["total_events"],
        })

    return page(
        "dashboard.html",
        """
        <!doctype html>
        <html lang="en">
        <head><meta charset="utf-8"><title>Blockchain Verification</title></head>
        <body style="font-family:Arial;background:#080d1b;color:#edf4ff;padding:40px">
            <h1>Blockchain Verification</h1>
            <h2 style="color:{{ '#4ade80' if valid else '#fb7185' }}">
                {{ "CHAIN VALID" if valid else "CHAIN INVALID" }}
            </h2>
            <p>Products: {{ stats.total_products }}</p>
            <p>Tracking events: {{ stats.total_events }}</p>
            <p>Verification checks block indexes, hashes and previous-hash links.</p>
            <a href="/" style="color:#58e0ef">Return home</a>
        </body>
        </html>
        """,
        valid=valid,
        stats=stats,
    )


@app.route("/api/verify")
def api_verify_chain():
    return jsonify({
        "success": True,
        "chain_valid": db.verify_database_chain(),
    })


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.route("/api/health")
def health():
    return jsonify({
        "status": "online",
        "application": "Blockchain Supply Chain Tracking System",
        "database": "connected",
        "blockchain_valid": db.verify_database_chain(),
    })


# --------------------------------------------------
# ERROR HANDLERS
# --------------------------------------------------

@app.errorhandler(404)
def not_found(error):
    if wants_json():
        return jsonify({
            "success": False,
            "error": "Endpoint not found.",
        }), 404

    return "Page not found.", 404


@app.errorhandler(413)
def file_too_large(error):
    return jsonify({
        "success": False,
        "error": "Request is too large.",
    }), 413


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":
    print("=" * 55)
    print("BLOCKCHAIN SUPPLY CHAIN TRACKING SYSTEM")
    print("=" * 55)
    print("Database:", db.DATABASE_PATH)
    print("Blockchain valid:", db.verify_database_chain())
    print("Open: http://127.0.0.1:5000")
    print("=" * 55)

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
    )
