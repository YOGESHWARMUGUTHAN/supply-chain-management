
import sqlite3
import json
import hashlib
from pathlib import Path
from datetime import datetime, timezone


# Always use a database inside the project folder.
BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "supply_chain.db"


def get_connection():
    """Create a database connection."""
    connection = sqlite3.connect(str(DATABASE_PATH), timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    return connection


def init_db():
    """Create the product and blockchain event tables."""
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                manufacturer TEXT NOT NULL,
                origin TEXT NOT NULL,
                production_date TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS tracking_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                block_index INTEGER NOT NULL UNIQUE,
                product_id TEXT NOT NULL,
                event TEXT NOT NULL,
                location TEXT NOT NULL,
                actor TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                previous_hash TEXT NOT NULL,
                block_hash TEXT NOT NULL UNIQUE,
                FOREIGN KEY (product_id)
                    REFERENCES products(product_id)
                    ON DELETE RESTRICT
            );

            CREATE INDEX IF NOT EXISTS idx_tracking_product
            ON tracking_events(product_id);

            CREATE INDEX IF NOT EXISTS idx_products_name
            ON products(name);
        """)


def calculate_block_hash(block_data):
    """Calculate SHA-256 using the same canonical JSON format."""
    encoded = json.dumps(
        block_data,
        sort_keys=True,
        separators=(",", ":")
    ).encode("utf-8")

    return hashlib.sha256(encoded).hexdigest()


def create_block_data(
    block_index,
    product_id,
    event,
    location,
    actor,
    timestamp,
    previous_hash
):
    """Build the exact data used to calculate a block hash."""
    return {
        "index": block_index,
        "timestamp": timestamp,
        "product_id": product_id,
        "event": event,
        "location": location,
        "actor": actor,
        "previous_hash": previous_hash
    }


def register_product(
    product_id,
    name,
    category,
    manufacturer,
    origin,
    production_date
):
    """Register a product. Returns True when successful."""
    product_id = product_id.strip()

    if not all([
        product_id,
        name.strip(),
        category.strip(),
        manufacturer.strip(),
        origin.strip(),
        production_date.strip()
    ]):
        raise ValueError("All product fields are required.")

    created_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO products (
                product_id, name, category, manufacturer,
                origin, production_date, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            product_id,
            name.strip(),
            category.strip(),
            manufacturer.strip(),
            origin.strip(),
            production_date.strip(),
            created_at
        ))

    return True


def get_product(product_id):
    """Return one product as a dictionary, or None."""
    with get_connection() as conn:
        row = conn.execute("""
            SELECT *
            FROM products
            WHERE product_id = ?
        """, (product_id.strip(),)).fetchone()

    return dict(row) if row else None


def get_all_products():
    """Return all registered products."""
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT
                p.*,
                (
                    SELECT e.event
                    FROM tracking_events e
                    WHERE e.product_id = p.product_id
                    ORDER BY e.block_index DESC
                    LIMIT 1
                ) AS current_status,
                (
                    SELECT COUNT(*)
                    FROM tracking_events e
                    WHERE e.product_id = p.product_id
                ) AS tracking_count
            FROM products p
            ORDER BY p.id DESC
        """).fetchall()

    return [dict(row) for row in rows]


def get_latest_block():
    """Return the most recently stored block, or None."""
    with get_connection() as conn:
        row = conn.execute("""
            SELECT *
            FROM tracking_events
            ORDER BY block_index DESC
            LIMIT 1
        """).fetchone()

    return dict(row) if row else None


def add_tracking_event(product_id, event, location, actor="System"):
    """
    Add a hash-linked tracking event to persistent storage.

    The database transaction protects the block index and previous-hash
    lookup from concurrent writers.
    """
    product_id = product_id.strip()
    event = event.strip()
    location = location.strip()
    actor = actor.strip()

    if not all([product_id, event, location, actor]):
        raise ValueError("Product ID, event, location and actor are required.")

    with get_connection() as conn:
        # Acquire a write reservation before reading the chain tip.
        conn.execute("BEGIN IMMEDIATE")

        product = conn.execute("""
            SELECT product_id
            FROM products
            WHERE product_id = ?
        """, (product_id,)).fetchone()

        if product is None:
            raise ValueError("Product does not exist.")

        previous = conn.execute("""
            SELECT block_index, block_hash
            FROM tracking_events
            ORDER BY block_index DESC
            LIMIT 1
        """).fetchone()

        if previous:
            block_index = previous["block_index"] + 1
            previous_hash = previous["block_hash"]
        else:
            # The first event is linked to the genesis hash.
            genesis = calculate_block_hash({
                "index": 0,
                "timestamp": "GENESIS",
                "product_id": "GENESIS",
                "event": "Blockchain initialized",
                "location": "System",
                "previous_hash": "0"
            })

            block_index = 1
            previous_hash = genesis

        timestamp = datetime.now(timezone.utc).isoformat()

        block_data = create_block_data(
            block_index,
            product_id,
            event,
            location,
            actor,
            timestamp,
            previous_hash
        )

        block_hash = calculate_block_hash(block_data)

        conn.execute("""
            INSERT INTO tracking_events (
                block_index, product_id, event, location, actor,
                timestamp, previous_hash, block_hash
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            block_index,
            product_id,
            event,
            location,
            actor,
            timestamp,
            previous_hash,
            block_hash
        ))

    return {
        **block_data,
        "hash": block_hash
    }


def get_product_history(product_id):
    """Return a product's events in blockchain order."""
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT *
            FROM tracking_events
            WHERE product_id = ?
            ORDER BY block_index ASC
        """, (product_id.strip(),)).fetchall()

    history = []

    for row in rows:
        item = dict(row)
        item["hash"] = item.pop("block_hash")
        history.append(item)

    return history


def verify_database_chain():
    """
    Verify block hashes, previous-hash links, block indexes,
    and the genesis anchor.
    """
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT *
            FROM tracking_events
            ORDER BY block_index ASC
        """).fetchall()

    previous_hash = calculate_block_hash({
        "index": 0,
        "timestamp": "GENESIS",
        "product_id": "GENESIS",
        "event": "Blockchain initialized",
        "location": "System",
        "previous_hash": "0"
    })

    expected_index = 1

    for row in rows:
        block = dict(row)

        block_data = create_block_data(
            block["block_index"],
            block["product_id"],
            block["event"],
            block["location"],
            block["actor"],
            block["timestamp"],
            block["previous_hash"]
        )

        if block["block_index"] != expected_index:
            return False

        if block["previous_hash"] != previous_hash:
            return False

        if block["block_hash"] != calculate_block_hash(block_data):
            return False

        previous_hash = block["block_hash"]
        expected_index += 1

    return True


def get_dashboard_stats():
    """Return summary counts for the dashboard."""
    with get_connection() as conn:
        products = conn.execute("""
            SELECT COUNT(*) AS total FROM products
        """).fetchone()["total"]

        events = conn.execute("""
            SELECT COUNT(*) AS total FROM tracking_events
        """).fetchone()["total"]

        locations = conn.execute("""
            SELECT COUNT(DISTINCT location) AS total
            FROM tracking_events
        """).fetchone()["total"]

    return {
        "total_products": products,
        "total_events": events,
        "total_locations": locations,
        "chain_valid": verify_database_chain()
    }


if __name__ == "__main__":
    init_db()
    print("Supply chain database initialized.")
    print(f"Database location: {DATABASE_PATH}")
    print("Blockchain valid:", verify_database_chain())
