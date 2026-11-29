"""One-time fictional neighbourhood and opening inventory."""

from datetime import datetime, timedelta
import sqlite3
from unicodedata import normalize

from app.business_time import KOLKATA, business_stamp, utc_stamp

DEMO_SHOPS = (
    ("Murugan Stores", "Murugan", "ta", "Sri Murugan Kirana Store", 3),
    ("Raja Stores", "Raja", "hi", "Lakshmi Provision Mart", 30),
    ("Lakshmi Mart", "Lakshmi", "te", "Kaveri Fresh & Groceries", 18),
)
NEIGHBOURHOOD = "Market Lane, Sundar Nagar (simulated)"
LANGUAGES = ("ta", "ml", "te", "kn", "hi")

# Name, category, unit, purchase/selling paise, stock/threshold milli-units,
# shelf life from first seed (days), and localized aliases.
PRODUCTS = (
    ("Milk", "Dairy", "pack", 2400, 2800, 0, 5000, 1, ("பால்", "പാൽ", "పాలు", "ಹಾಲು", "दूध")),
    ("Rice", "Grains", "kg", 4200, 5400, 25750, 6000, None, ("அரிசி", "അരി", "బియ్యం", "ಅಕ್ಕಿ", "चावल")),
    ("Sugar", "Groceries", "kg", 3900, 4800, 9500, 3000, None, ("சர்க்கரை", "പഞ്ചസാര", "చక్కెర", "ಸಕ್ಕರೆ", "चीनी")),
    ("Bread", "Bakery", "pack", 3000, 3800, 3000, 5000, 2, ("ரொட்டி", "ബ്രെഡ്", "బ్రెడ్", "ಬ್ರೆಡ್", "ब्रेड")),
    ("Biscuits", "Snacks", "pack", 1800, 2200, 24000, 5000, None, ("பிஸ்கட்", "ബിസ്കറ്റ്", "బిస్కెట్లు", "ಬಿಸ್ಕತ್ತು", "बिस्कुट")),
    ("Eggs", "Groceries", "pcs", 550, 700, 36000, 10000, 5, ("முட்டை", "മുട്ട", "గుడ్లు", "ಮೊಟ್ಟೆ", "अंडे")),
    ("Cooking oil", "Groceries", "l", 10300, 12500, 5750, 2000, None, ("எண்ணெய்", "എണ്ണ", "వంట నూనె", "ಅಡುಗೆ ಎಣ್ಣೆ", "खाने का तेल")),
    ("Salt", "Groceries", "pack", 1700, 2200, 11000, 3000, None, ("உப்பு", "ഉപ്പ്", "ఉప్పు", "ಉಪ್ಪು", "नमक")),
    ("Toor dal", "Pulses", "kg", 11800, 14500, 4750, 5000, None, ("துவரம் பருப்பு", "തുവരപ്പരിപ്പ്", "కందిపప్పు", "ತೊಗರಿಬೇಳೆ", "अरहर दाल")),
    ("Tea powder", "Beverages", "g", 44, 55, 620000, 120000, None, ("தேயிலைத் தூள்", "തേയിലപ്പൊടി", "టీ పొడి", "ಚಹಾ ಪುಡಿ", "चाय पत्ती")),
    ("Onion", "Produce", "kg", 2700, 3500, 12750, 5000, 8, ("வெங்காயம்", "സവാള", "ఉల్లిపాయ", "ಈರುಳ್ಳಿ", "प्याज़")),
    ("Potato", "Produce", "kg", 2500, 3200, 18500, 7000, 10, ("உருளைக்கிழங்கு", "ഉരുളക്കിഴങ്ങ്", "బంగాళాదుంప", "ಆಲೂಗಡ್ಡೆ", "आलू")),
    ("Tomato", "Produce", "kg", 2200, 3000, 2250, 4000, 3, ("தக்காளி", "തക്കാളി", "టమాటా", "ಟೊಮೇಟೊ", "टमाटर")),
    ("Wheat flour", "Grains", "kg", 3400, 4400, 10750, 3500, None, ("கோதுமை மாவு", "ഗോതമ്പുപൊടി", "గోధుమ పిండి", "ಗೋಧಿ ಹಿಟ್ಟು", "गेहूँ का आटा")),
    ("Soap", "Household", "pcs", 2200, 2800, 16000, 4000, None, ("சோப்பு", "സോപ്പ്", "సబ్బు", "ಸಾಬೂನು", "साबुन")),
)
TRANSLITERATIONS = {"Milk": ("Paal",), "Rice": ("Arisi",), "Sugar": ("Seeni",), "Cooking oil": ("Ennai",)}


def add_demo_shop(conn: sqlite3.Connection, name: str, owner: str, language: str, legacy_name: str) -> int:
    existing = conn.execute(
        "SELECT id FROM shops WHERE is_demo = 1 AND shop_name IN (?, ?) ORDER BY shop_name = ? DESC LIMIT 1",
        (name, legacy_name, name),
    ).fetchone()
    if existing:
        shop_id = existing["id"]
        conn.execute(
            "UPDATE shops SET shop_name = ?, owner_name = ?, location = ?, preferred_language = ? WHERE id = ?",
            (name, owner, NEIGHBOURHOOD, language, shop_id),
        )
    else:
        shop_id = conn.execute(
            """INSERT INTO shops (shop_name, owner_name, business_category, location, preferred_language, is_demo)
               VALUES (?, ?, 'Kirana & Grocery', ?, ?, 1)""",
            (name, owner, NEIGHBOURHOOD, language),
        ).lastrowid
    conn.execute("INSERT OR IGNORE INTO demo_shop_preferences VALUES (?, ?)", (shop_id, language))
    return shop_id


def seed_demo_history(conn, shop, catalog, today, shop_index):
    """Add completed counter sales and balanced batch movements to a new fixture."""
    for days_ago in range(14, 0, -1):
        day = today - timedelta(days=days_ago)
        stamp = business_stamp(day, 11)
        sale = conn.execute(
            """INSERT INTO sales (shop_id, occurred_at, description, payment_method)
               VALUES (?, ?, 'Simulated historical counter sale', ?)""",
            (shop, stamp, "upi" if days_ago % 3 == 0 else "cash"),
        ).lastrowid
        for name, quantity in (("Milk", 2000), ("Rice", 2000 if days_ago <= 7 else 1000)):
            product, unit, cost, price, *_ = catalog[name]
            batch = conn.execute(
                """INSERT INTO inventory_batches
                   (shop_id,product_id,quantity_milli,purchase_date,expiry_date,purchase_price_paise)
                   VALUES (?,?,0,?,?,?)""",
                (shop, product, day.isoformat(), day.isoformat() if name == "Milk" else None, cost),
            ).lastrowid
            conn.execute(
                """INSERT INTO sale_items
                   (sale_id,shop_id,product_id,quantity_milli,unit_price_paise,product_name,unit)
                   VALUES (?,?,?,?,?,?,?)""",
                (sale, shop, product, quantity, price, name, unit),
            )
            conn.executemany(
                """INSERT INTO stock_movements
                   (shop_id,product_id,batch_id,sale_id,occurred_at,kind,quantity_delta_milli)
                   VALUES (?,?,?,?,?,?,?)""",
                ((shop, product, batch, None, business_stamp(day, 8), "purchase", quantity),
                 (shop, product, batch, sale, stamp, "sale", -quantity)),
            )
        if days_ago in {3, 8, 14}:
            conn.execute(
                """INSERT INTO expenses (shop_id,occurred_at,amount_paise,category,description,payment_method)
                   VALUES (?, ?, ?, 'transport', 'Simulated freight', 'cash')""",
                (shop, stamp, 3500 + 500 * shop_index),
            )
        if days_ago in {7, 12}:
            conn.execute(
                """INSERT INTO other_income (shop_id,occurred_at,amount_paise,description,payment_method)
                   VALUES (?, ?, ?, 'Simulated crate return', 'upi')""", (shop, stamp, 2500),
            )


def seed_database(conn: sqlite3.Connection) -> None:
    """Install the demo once, preserving any older simulated or owned stock."""
    conn.execute("BEGIN IMMEDIATE")
    step = "demo_neighbourhood_v1"
    if conn.execute("SELECT 1 FROM initialization_steps WHERE name = ?", (step,)).fetchone():
        return

    seeded_at = datetime.now(KOLKATA)
    today = seeded_at.date()
    receipt_day = today - timedelta(days=3)
    now = utc_stamp(seeded_at)
    fresh = not conn.execute("SELECT 1 FROM shops LIMIT 1").fetchone()
    legacy_preferences = conn.execute("SELECT * FROM preferences WHERE id = 1").fetchone()
    catalog = {}
    for name, category, unit, purchase, price, stock, threshold, shelf_life, translations in PRODUCTS:
        product_id = conn.execute(
            "INSERT INTO catalog_products (name, category, unit) VALUES (?, ?, ?)", (name, category, unit)
        ).lastrowid
        catalog[name] = (product_id, unit, purchase, price, stock, threshold, shelf_life)
        aliases = [("en", name), *zip(LANGUAGES, translations),
                   *(("ta", alias) for alias in TRANSLITERATIONS.get(name, ()))]
        conn.executemany(
            "INSERT INTO product_aliases (product_id, language, alias, normalized_alias) VALUES (?, ?, ?, ?)",
            ((product_id, locale, alias, normalize("NFKC", alias).casefold().strip()) for locale, alias in aliases),
        )

    for index, (name, owner, language, legacy, milk_packets) in enumerate(DEMO_SHOPS):
        shop = add_demo_shop(conn, name, owner, language, legacy)
        conn.execute(
            """INSERT OR IGNORE INTO preferences (id, active_shop_id, preferred_language, onboarding_completed)
               VALUES (1, ?, ?, 0)""",
            (shop, language),
        )
        if (legacy_preferences and legacy_preferences["active_shop_id"] == shop
                and (legacy_preferences["onboarding_completed"] or legacy_preferences["preferred_language"] != "ta")):
            conn.execute("UPDATE demo_shop_preferences SET preferred_language = ? WHERE shop_id = ?",
                         (legacy_preferences["preferred_language"], shop))
        events = (
            (business_stamp(today - timedelta(days=2), 10), {"Rice": 1500, "Biscuits": 2000}),
            (now, {"Milk": 2000, "Eggs": 3000}),
        )
        batches = {}
        for product_name, (product_id, _unit, purchase, price, stock, threshold, shelf_life) in catalog.items():
            remaining = milk_packets * 1000 if product_name == "Milk" else stock + index * 1000
            sold = sum(items.get(product_name, 0) for _, items in events)
            conn.execute(
                """INSERT INTO shop_inventory
                   (shop_id, product_id, purchase_price_paise, selling_price_paise, low_stock_threshold_milli)
                   VALUES (?, ?, ?, ?, ?)""",
                (shop, product_id, purchase, price, threshold),
            )
            if fresh and index == 0 and product_name == "Bread":
                remaining, shelf_life = 5000, 1
            expiry = (today + timedelta(days=shelf_life)).isoformat() if shelf_life is not None else None
            purchased = today - timedelta(days=14) if fresh and not expiry else receipt_day
            batch = conn.execute(
                """INSERT INTO inventory_batches
                   (shop_id, product_id, quantity_milli, purchase_date, expiry_date, purchase_price_paise)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (shop, product_id, remaining, purchased.isoformat(), expiry, purchase if fresh else None),
            ).lastrowid
            batches[product_name] = batch
            conn.execute(
                """INSERT INTO stock_movements
                   (shop_id, product_id, batch_id, occurred_at, kind, quantity_delta_milli)
                   VALUES (?, ?, ?, ?, 'purchase', ?)""",
                (shop, product_id, batch, business_stamp(purchased), remaining + sold),
            )

        for occurred_at, items in events:
            sale = conn.execute(
                "INSERT INTO sales (shop_id, occurred_at, description) VALUES (?, ?, 'Simulated counter sale')",
                (shop, occurred_at),
            ).lastrowid
            for product_name, quantity in items.items():
                product_id, unit, _, price, *_ = catalog[product_name]
                conn.execute(
                    """INSERT INTO sale_items
                       (sale_id, shop_id, product_id, quantity_milli, unit_price_paise, product_name, unit)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (sale, shop, product_id, quantity, price, product_name, unit),
                )
                conn.execute(
                    """INSERT INTO stock_movements
                       (shop_id, product_id, batch_id, sale_id, occurred_at, kind, quantity_delta_milli)
                       VALUES (?, ?, ?, ?, ?, 'sale', ?)""",
                    (shop, product_id, batches[product_name], sale, occurred_at, -quantity),
                )
        conn.executemany(
            """INSERT INTO expenses (shop_id, occurred_at, amount_paise, category, description)
               VALUES (?, ?, ?, 'Transport', 'Simulated delivery expense')""",
            [(shop, timestamp, amount + index * 250) for (timestamp, _), amount in zip(events, (18500, 4200))],
        )
        if fresh:
            seed_demo_history(conn, shop, catalog, today, index)
            product, _, cost, *_ = catalog["Tomato"]
            expired = today - timedelta(days=1)
            batch = conn.execute(
                """INSERT INTO inventory_batches
                   (shop_id,product_id,quantity_milli,purchase_date,expiry_date,purchase_price_paise)
                   VALUES (?,?,500,?,?,?)""", (shop, product, receipt_day.isoformat(), expired.isoformat(), cost),
            ).lastrowid
            conn.execute(
                """INSERT INTO stock_movements
                   (shop_id,product_id,batch_id,occurred_at,kind,quantity_delta_milli)
                   VALUES (?,?,?,?,'purchase',500)""", (shop, product, batch, business_stamp(receipt_day)),
            )

    conn.execute("INSERT INTO initialization_steps(name) VALUES (?)", (step,))
