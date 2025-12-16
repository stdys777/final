from flask import Flask, request, session, jsonify
from flask_cors import CORS
from models import db, User
import os
from dotenv import load_dotenv

# load_dotenv() # Uncomment this line if you use .env file for local development

app = Flask(__name__)

# CORS configuration for Vercel deployment
app.config['CORS_HEADERS'] = 'Content-Type'
ENVIRONMENT = os.environ.get('ENVIRONMENT', 'development')
FRONTEND_URL = os.environ.get('FRONTEND_URL')
FRONTEND_URL = FRONTEND_URL.rstrip("/") if FRONTEND_URL else 'https://final-ashen-six.vercel.app' # Use frontend URL if available

# ... (Rest of your app.config setup for database, secret key, and sessions remains the same) ...

# Ensure db is initialized (assuming models.py and db setup are correct)
db.init_app(app)

# Health check endpoint for Vercel
@app.route("/api/health")
def health():
    return jsonify({"status": "ok"})

# Basic root endpoint (optional, usually handled by frontend)
@app.route("/")
def home():
    return jsonify({"status": "Maze Game Backend", "version": "1.0"})

# ===== AUTH ROUTES (NOW PREFIXED WITH /API) =====

@app.route("/api/signup", methods=["POST", "OPTIONS"]) # <-- CORRECTED
def signup():
    if request.method == "POST":
        data = request.get_json()
        
        username = data.get("username")
        password = data.get("password")

        if not username or not password:
            return jsonify({"error": "Username and password required"}), 400

        if User.query.filter_by(username=username).first():
            return jsonify({"error": "Username already exists"}), 400

        user = User(username=username)
        user.set_password(password)
        user.inventory = "jack_o_lantern"
        user.character = "jack_o_lantern"
        db.session.add(user)
        db.session.commit()

        session["user_id"] = user.id
        
        # Return JSON response for React
        return jsonify({"status": "success", "message": "Account created"})

@app.route("/api/login", methods=["POST", "OPTIONS"]) # <-- CORRECTED
def login():
    if request.method == "POST":
        data = request.get_json()
        
        username = data.get("username")
        password = data.get("password")

        if not username or not password:
            return jsonify({"error": "Username and password required"}), 400

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            session["user_id"] = user.id
            return jsonify({"status": "success", "message": "Logged in"})

        return jsonify({"error": "Invalid username or password"}), 401

@app.route("/api/logout", methods=["POST", "OPTIONS"]) # <-- CORRECTED
def logout():
    session.clear()
    return jsonify({"status": "success", "message": "Logged out"}), 200

# The redirect-style routes that conflict with Vercel routing have been removed.
# The user-facing endpoints (like /game, /store) should be handled by the React Router.

# ===== API ENDPOINTS FOR FRONTEND (These were already mostly correct) =====

@app.route("/api/user", methods=["GET"])
def api_get_user():
    # ... (content remains the same)
    if "user_id" not in session:
        return jsonify({"error": "Not logged in"}), 401
    
    user = User.query.get(session["user_id"])
    return jsonify({
        "id": user.id,
        "username": user.username,
        "tokens": user.tokens,
        "inventory": user.inventory.split(",") if user.inventory else [],
        "character": user.character if user.character else "jack_o_lantern"
    })

@app.route("/api/complete-maze", methods=["POST"])
def api_complete_maze():
    """Complete a maze and earn tokens"""
    if "user_id" not in session:
        return jsonify({"error": "Not logged in"}), 401
    
    data = request.get_json()
    maze_type = data.get("maze", "fall")
    tokens_earned = data.get("tokens", 10)
    
    user = User.query.get(session["user_id"])
    user.tokens += tokens_earned
    db.session.commit()
    
    return jsonify({
        "status": "success",
        "tokens": user.tokens,
        "message": f"Completed {maze_type} maze! Earned {tokens_earned} tokens"
    })

@app.route("/api/user/character", methods=["POST"])
def api_set_character():
    """Set user's active character"""
    if "user_id" not in session:
        return jsonify({"error": "Not logged in"}), 401
    
    data = request.get_json()
    character_id = data.get("character")
    
    user = User.query.get(session["user_id"])
    
    # Check if user owns this character
    owned_items = user.inventory.split(",") if user.inventory else []
    if character_id != "jack_o_lantern" and character_id not in owned_items:
        return jsonify({"error": "Character not owned"}), 400
    
    user.character = character_id
    db.session.commit()
    
    return jsonify({
        "status": "success",
        "character": user.character
    })

@app.route("/api/store/items", methods=["GET"])
def api_get_store_items():
    """Get all store items including characters"""
    items = [
        # Characters (IDs must match texture keys from preload)
        {"id": "jack_o_lantern", "name": "jack_o_lantern", "price": 0, "type": "character", "image": "jack_o_lantern.png"},
        {"id": "snowman", "name": "Snowman", "price": 100, "type": "character", "image": "snowman.png"},
        {"id": "santa_claus", "name": "Santa", "price": 50, "type": "character", "image": "santa_claus.png"},
        {"id": "reindeer", "name": "Reindeer", "price": 75, "type": "character", "image": "reindeer.png"},
        {"id": "scarecrow", "name": "Scarecrow", "price": 100, "type": "character", "image": "scarecrow.png"},
        {"id": "orange_ghost", "name": "Ghost", "price": 100, "type": "character", "image": "orange_ghost.png"},
        # Other items
    ]
    return jsonify(items)

@app.route("/api/store/buy", methods=["POST"])
def api_store_buy():
    """Buy an item from the store"""
    if "user_id" not in session:
        return jsonify({"error": "Not logged in"}), 401
    
    data = request.get_json()
    item_name = data.get("item")
    price = int(data.get("price"))
    
    user = User.query.get(session["user_id"])
    
    if user.tokens < price:
        return jsonify({"error": "Not enough tokens"}), 400
    
    user.tokens -= price
    
    if user.inventory:
        user.inventory += f",{item_name}"
    else:
        user.inventory = item_name
    
    db.session.commit()
    
    return jsonify({
        "status": "success",
        "tokens": user.tokens,
        "inventory": user.inventory.split(","),
        "message": f"Purchased {item_name}!"
    })


if __name__ == "__main__":
    app.run()
