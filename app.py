import sqlite3
from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    session,
    redirect,
    url_for,
    flash,
)
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import pickle
import os
import hashlib
from functools import wraps

# Initialize Flask App
app = Flask(__name__)
# A secret key is required for Flask sessions
app.secret_key = "your_super_secret_key_here"  # CHANGE THIS TO A RANDOM, SECURE KEY


# --- User Authentication Functions and Decorators ---
def login_required(f):
    """Decorator to protect routes that require a logged-in user."""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("You need to be logged in to view this page.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return decorated_function


def admin_required(f):
    """Decorator to protect routes that require an admin user."""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session or not session.get("is_admin"):
            flash("You do not have permission to view this page.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return decorated_function


# --- Database Setup (SQLite) ---
def get_db_connection():
    """Establishes a connection to the SQLite database."""
    conn = sqlite3.connect("hotel_db.sqlite")
    conn.row_factory = sqlite3.Row  # This allows accessing columns by name
    return conn


def init_db():
    """Initializes the database schema."""
    conn = get_db_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS rooms (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            image TEXT NOT NULL,
            description TEXT NOT NULL
        )
    """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS menu (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            image TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL
        )
    """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY,
            check_in TEXT NOT NULL,
            check_out TEXT NOT NULL,
            room_type TEXT NOT NULL,
            guests INTEGER NOT NULL,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT NOT NULL,
            total_price REAL NOT NULL
        )
    """
    )
    # --- New User Table for Authentication ---
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            is_admin BOOLEAN NOT NULL CHECK (is_admin IN (0, 1))
        )
    """
    )
    conn.commit()
    conn.close()
    print("Database schema initialized successfully.")


def insert_sample_data():
    """Inserts sample data into the database if tables are empty."""
    conn = get_db_connection()

    menu_count = conn.execute("SELECT COUNT(*) FROM menu").fetchone()[0]
    if menu_count == 0:
        print("Inserting sample menu data...")
        menu_items = [
            (
                1,
                "Paneer Tikka",
                250,
                "paneer_tikka.jpg",
                "starters",
                "Cubes of cottage cheese marinated in spices and grilled to perfection.",
            ),
            (
                2,
                "Tandoori Mushroom",
                220,
                "tandoori_mushroom.jpg",
                "starters",
                "Button mushrooms marinated in a creamy spice blend and cooked in a tandoor.",
            ),
            (
                3,
                "Dal Makhani",
                300,
                "dal_makhani.jpg",
                "main-course",
                "A rich, creamy lentil dish cooked with butter, cream, and spices.",
            ),
            (
                4,
                "Shahi Paneer",
                350,
                "shahi_paneer.jpg",
                "main-course",
                "A royal curry with cottage cheese in a rich, creamy, and tomato-based gravy.",
            ),
            (
                5,
                "Gulab Jamun",
                120,
                "gulab_jamun.jpg",
                "desserts",
                "Fried milk-solid balls soaked in a sweet, rose-scented syrup.",
            ),
            (
                6,
                "Virgin Mojito",
                150,
                "virgin_mojito.jpg",
                "beverages",
                "A refreshing mix of mint, lime, sugar, and sparkling water.",
            ),
            (
                7,
                "Veg Biryani",
                320,
                "Veg_biryani.jpg",
                "main-course",
                "Aromatic rice cooked with assorted vegetables and traditional spices.",
            ),
            (
                8,
                "Masala Dosa",
                180,
                "masala_dosa.jpg",
                "main-course",
                "A crispy crepe filled with a spicy potato mash.",
            ),
            (
                9,
                "Rasamalai",
                140,
                "rasamalai.jpg",
                "desserts",
                "Soft cheese patties soaked in a rich, saffron-flavored milk sauce.",
            ),
            (
                10,
                "Fresh Lime Soda",
                80,
                "fresh_lime_soda.jpg",
                "beverages",
                "A zesty and fizzy drink made with fresh lime juice.",
            ),
            (
                11,
                "Gobi Manchurian",
                210,
                "gobi_manchurian.jpg",
                "starters",
                "Crispy fried cauliflower florets tossed in a spicy, tangy Indo-Chinese sauce.",
            ),
            (
                12,
                "Idli Sambhar",
                150,
                "idli_sambhar.jpg",
                "main-course",
                "Soft, fluffy steamed rice cakes served with a vegetable lentil stew.",
            ),
            (
                13,
                "Chocolate Brownie",
                180,
                "chocolate_brownie.jpg",
                "desserts",
                "A rich, dense, and fudgy chocolate brownie with a scoop of vanilla ice cream.",
            ),
            (
                14,
                "Mango Lassi",
                160,
                "mango_lassi.jpg",
                "beverages",
                "A refreshing yogurt-based drink blended with ripe mangoes.",
            ),
            (
                15,
                "Samosa Chaat",
                190,
                "samosa_chaat.jpg",
                "starters",
                "Crushed samosas topped with yogurt, chutneys, and savory spices.",
            ),
            (
                16,
                "Malai Kofta",
                380,
                "malai_kofta.jpg",
                "main-course",
                "Creamy balls of cottage cheese and vegetables in a rich, velvety gravy.",
            ),
            (
                17,
                "Jalebi",
                100,
                "jalebi.jpg",
                "desserts",
                "Crispy, pretzel-like sweets soaked in sugary syrup.",
            ),
            (
                18,
                "Masala Chai",
                60,
                "masala_chai.jpg",
                "beverages",
                "A classic Indian tea brewed with aromatic spices.",
            ),
        ]
        conn.executemany("INSERT INTO menu VALUES (?, ?, ?, ?, ?, ?)", menu_items)
        conn.commit()

    rooms_count = conn.execute("SELECT COUNT(*) FROM rooms").fetchone()[0]
    if rooms_count == 0:
        print("Inserting sample rooms data...")
        rooms_data = [
            (
                1,
                "Deluxe Suite",
                4500,
                "deluxe_suite.jpg",
                "Spacious and elegantly furnished with a private balcony offering city views.",
            ),
            (
                2,
                "Executive Room",
                3200,
                "executive_room.jpg",
                "A perfect blend of comfort and style, equipped with modern amenities and a king-size bed.",
            ),
            (
                3,
                "Serenity Room",
                2800,
                "serenity_room.jpg",
                "Cozy and tranquil, ideal for a peaceful stay. Features a comfortable queen-size bed and a well-appointed workspace.",
            ),
            (
                4,
                "Family Suite",
                6000,
                "family_suite.jpg",
                "Two interconnected rooms with ample space for the whole family, ensuring a comfortable and enjoyable stay.",
            ),
        ]
        conn.executemany("INSERT INTO rooms VALUES (?, ?, ?, ?, ?)", rooms_data)
        conn.commit()

    # --- New: Insert a default admin user if one doesn't exist ---
    admin_count = conn.execute(
        "SELECT COUNT(*) FROM users WHERE is_admin = 1"
    ).fetchone()[0]
    if admin_count == 0:
        print("Creating default admin user...")
        # Hash the password 'admin123'
        hashed_password = hashlib.sha256("admin123".encode()).hexdigest()
        conn.execute(
            "INSERT INTO users (username, email, password, is_admin) VALUES (?, ?, ?, ?)",
            ("admin", "admin@hotelge.com", hashed_password, 1),
        )
        conn.commit()

    conn.close()
    print("Sample data inserted successfully.")


# --- Machine Learning Logic: Recommendation Systems ---
def train_recommendation_models():
    """Trains the food and room recommendation models."""
    print("Training recommendation models...")
    conn = get_db_connection()
    food_data = pd.read_sql_query("SELECT * FROM menu", conn)
    food_data["combined_features"] = (
        food_data["name"] + " " + food_data["category"] + " " + food_data["description"]
    )
    food_vectorizer = TfidfVectorizer(stop_words="english")
    food_matrix = food_vectorizer.fit_transform(food_data["combined_features"])
    food_similarity = cosine_similarity(food_matrix)

    room_data = pd.read_sql_query("SELECT * FROM rooms", conn)
    room_data["combined_features"] = room_data["name"] + " " + room_data["description"]
    room_vectorizer = TfidfVectorizer(stop_words="english")
    room_matrix = room_vectorizer.fit_transform(room_data["combined_features"])
    room_similarity = cosine_similarity(room_matrix)

    # **Crucial Fix:** Ensure the ml_model directory exists
    if not os.path.exists("ml_model"):
        os.makedirs("ml_model")

    # **Crucial Fix:** Ensure file is opened in 'wb' (write binary) mode
    try:
        with open("ml_model/food_model.pkl", "wb") as f:
            pickle.dump({"data": food_data, "similarity": food_similarity}, f)

        # **Crucial Fix:** Ensure file is opened in 'wb' (write binary) mode
        with open("ml_model/room_model.pkl", "wb") as f:
            pickle.dump({"data": room_data, "similarity": room_similarity}, f)

        print("Recommendation models trained and saved.")
    except Exception as e:
        print(f"Error saving models: {e}")
        print("Please check file permissions for the 'ml_model' directory.")
        raise


def load_recommendation_models():
    """Loads the pre-trained recommendation models."""
    try:
        with open("ml_model/food_model.pkl", "rb") as f:
            food_model = pickle.load(f)
            app.config["FOOD_DATA"] = food_model["data"]
            app.config["FOOD_SIMILARITY"] = food_model["similarity"]

        with open("ml_model/room_model.pkl", "rb") as f:
            room_model = pickle.load(f)
            app.config["ROOM_DATA"] = room_model["data"]
            app.config["ROOM_SIMILARITY"] = room_model["similarity"]
        print("Recommendation models loaded.")
    except FileNotFoundError:
        print(
            "Warning: Recommendation models not found. Please run the app to generate them."
        )


def get_recommendations(item_id, model_type):
    """Generates recommendations based on the item ID and model type."""
    # Check if models are loaded before accessing them
    if model_type == "food" and "FOOD_DATA" in app.config:
        data = app.config["FOOD_DATA"]
        similarity = app.config["FOOD_SIMILARITY"]
    elif model_type == "room" and "ROOM_DATA" in app.config:
        data = app.config["ROOM_DATA"]
        similarity = app.config["ROOM_SIMILARITY"]
    else:
        return []  # Return empty list if model not loaded

    # Handle case where item_id is not in data index
    if item_id not in data["id"].values:
        return []

    idx = data[data["id"] == item_id].index[0]
    sim_scores = list(enumerate(similarity[idx]))
    sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)
    sim_scores = sim_scores[1:4]  # Get top 3 similar items (skip item itself)
    item_indices = [i[0] for i in sim_scores]
    return data.iloc[item_indices].to_dict("records")


# --- Flask Routes ---
@app.route("/")
def index():
    # Passed to the header template for conditional display of login/logout buttons
    is_logged_in = "user_id" in session
    # --- ADDED: Pass username ---
    username = session.get("username")
    # ---------------------------
    return render_template("index.html", is_logged_in=is_logged_in, username=username)


@app.route("/restaurant")
def restaurant():
    conn = get_db_connection()
    menu_items = conn.execute("SELECT * FROM menu").fetchall()
    conn.close()
    # FIX: Pass the 'is_logged_in' variable to the template
    is_logged_in = "user_id" in session
    # --- ADDED: Pass username ---
    username = session.get("username")
    # ---------------------------
    return render_template(
        "restaurant.html",
        menu_items=menu_items,
        is_logged_in=is_logged_in,
        username=username,
    )


@app.route("/rooms")
def rooms():
    conn = get_db_connection()
    rooms_data = conn.execute("SELECT * FROM rooms").fetchall()
    conn.close()
    # FIX: Pass the 'is_logged_in' variable to the template for a consistent header
    is_logged_in = "user_id" in session
    # --- ADDED: Pass username ---
    username = session.get("username")
    # ---------------------------
    return render_template(
        "rooms.html",
        rooms_data=rooms_data,
        is_logged_in=is_logged_in,
        username=username,
    )


@app.route("/booking")
@login_required
def booking():
    is_logged_in = "user_id" in session
    # --- ADDED: Pass username ---
    username = session.get("username")
    # ---------------------------
    return render_template("booking.html", is_logged_in=is_logged_in, username=username)


@app.route("/checkout")
@login_required
def checkout():
    is_logged_in = "user_id" in session
    # --- ADDED: Pass username ---
    username = session.get("username")
    # ---------------------------
    return render_template(
        "checkout.html", is_logged_in=is_logged_in, username=username
    )


@app.route("/about-us")
def about_us():
    is_logged_in = "user_id" in session
    # --- ADDED: Pass username ---
    username = session.get("username")
    # ---------------------------
    return render_template(
        "about_us.html", is_logged_in=is_logged_in, username=username
    )


@app.route("/contact-us")
def contact_us():
    is_logged_in = "user_id" in session
    # --- ADDED: Pass username ---
    username = session.get("username")
    # ---------------------------
    return render_template(
        "contact_us.html", is_logged_in=is_logged_in, username=username
    )


# --- New Routes for Authentication (Login, Register, Logout) ---
@app.route("/register", methods=["GET", "POST"])
def register():
    # Pass 'is_logged_in' for the header template
    is_logged_in = "user_id" in session
    # The 'username' is not relevant here as the user isn't logged in, but we pass it for consistency.
    username = session.get("username")
    if request.method == "POST":
        username_form = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")

        # Hash the password for security
        hashed_password = hashlib.sha256(password.encode()).hexdigest()

        conn = get_db_connection()
        try:
            conn.execute(
                "INSERT INTO users (username, email, password, is_admin) VALUES (?, ?, ?, ?)",
                (username_form, email, hashed_password, 0),
            )
            conn.commit()
            flash("Registration successful! You can now log in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash(
                "This email or username is already registered. Please use a different one.",
                "error",
            )
            return render_template(
                "register.html", is_logged_in=is_logged_in, username=username
            )
        finally:
            conn.close()
    return render_template(
        "register.html", is_logged_in=is_logged_in, username=username
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    is_logged_in = "user_id" in session
    username = session.get("username")
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        # Hash the input password to compare with the stored hash
        hashed_password = hashlib.sha256(password.encode()).hexdigest()

        conn = get_db_connection()
        user = conn.execute(
            "SELECT * FROM users WHERE email = ? AND password = ?",
            (email, hashed_password),
        ).fetchone()
        conn.close()

        if user:
            # Store user info in the session
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["is_admin"] = user["is_admin"]
            flash("Login successful!", "success")

            # Redirect to admin dashboard if admin, otherwise to home
            if user["is_admin"]:
                return redirect(url_for("admin_dashboard"))
            else:
                return redirect(url_for("index"))
        else:
            flash("Invalid email or password. Please try again.", "error")

    return render_template("login.html", is_logged_in=is_logged_in, username=username)


@app.route("/logout")
def logout():
    session.pop("user_id", None)
    session.pop("username", None)
    session.pop("is_admin", None)
    # Clear the cart from the session as well
    session.pop("cart", None)
    flash("You have been logged out successfully.", "info")
    return redirect(url_for("index"))


@app.route("/admin")
@admin_required
def admin_dashboard():
    # Pass is_logged_in, is_admin, and username for header and dashboard content
    is_logged_in = "user_id" in session
    username = session.get("username")
    return render_template(
        "admin.html",
        is_logged_in=is_logged_in,
        is_admin=session.get("is_admin"),
        username=username,
    )


# --- New API Endpoints for Cart Functionality ---
@app.route("/api/add_to_cart", methods=["POST"])
@login_required
def add_to_cart():
    """Endpoint to add an item to the user's cart."""
    item_data = request.json

    if "cart" not in session:
        session["cart"] = []

    item_id = item_data["id"]
    item_found = False
    for item in session["cart"]:
        if item["id"] == item_id:
            item["quantity"] += 1
            item_found = True
            break

    if not item_found:
        # Ensure new items always start with quantity 1
        item_data["quantity"] = 1
        session["cart"].append(item_data)

    session.modified = True
    return jsonify({"success": True, "message": "Item added to cart!"})


@app.route("/api/get_cart")
@login_required
def get_cart():
    """Endpoint to get the user's cart contents."""
    return jsonify(session.get("cart", []))


@app.route("/api/update_cart", methods=["POST"])
@login_required
def update_cart():
    """Endpoint to update an item's quantity in the cart."""
    data = request.json
    item_id = data.get("id")
    new_quantity = data.get("quantity")

    cart = session.get("cart", [])
    for item in cart:
        if item["id"] == item_id:
            item["quantity"] = new_quantity
            break

    session["cart"] = cart
    session.modified = True
    return jsonify({"success": True, "message": "Cart updated."})


@app.route("/api/remove_from_cart", methods=["POST"])
@login_required
def remove_from_cart():
    """Endpoint to remove an item from the cart."""
    data = request.json
    # Ensure item_id is treated as integer for comparison
    item_id = int(data.get("id"))

    # Correctly remove the item by filtering the list
    cart = session.get("cart", [])
    # Filter the list, keeping only items where the id does NOT match the item_id to be removed
    session["cart"] = [item for item in cart if item.get("id") != item_id]
    session.modified = True
    return jsonify({"success": True, "message": "Item removed from cart."})


# --- Other API Endpoints ---
@app.route("/api/recommend/food/<int:item_id>")
def recommend_food(item_id):
    recommendations = get_recommendations(item_id, "food")
    # Your recommendation logic is fine; returning the list of dictionaries
    return jsonify(recommendations)


@app.route("/api/recommend/room/<int:item_id>")
def recommend_room(item_id):
    recommendations = get_recommendations(item_id, "room")
    return jsonify(recommendations)


@app.route("/api/menu")
def get_menu():
    conn = get_db_connection()
    menu_items = conn.execute("SELECT * FROM menu").fetchall()
    conn.close()
    return jsonify([dict(item) for item in menu_items])


@app.route("/api/rooms")
def get_rooms():
    conn = get_db_connection()
    rooms_data = conn.execute("SELECT * FROM rooms").fetchall()
    conn.close()
    return jsonify([dict(room) for room in rooms_data])


@app.route("/submit_booking", methods=["POST"])
def submit_booking():
    data = request.json
    conn = get_db_connection()
    conn.execute(
        "INSERT INTO bookings (check_in, check_out, room_type, guests, full_name, email, phone, total_price) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            data["checkIn"],
            data["checkOut"],
            data["roomType"],
            data["guests"],
            data["name"],
            data["email"],
            data["phone"],
            data["total_price"],
        ),
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": "Booking confirmed!", "data": data})


if __name__ == "__main__":
    init_db()
    insert_sample_data()

    # **Crucial: Always train before loading, and handle potential errors**
    try:
        train_recommendation_models()
        load_recommendation_models()
    except Exception as e:
        print(f"Skipping model loading due to error: {e}")

    app.run(debug=True)
