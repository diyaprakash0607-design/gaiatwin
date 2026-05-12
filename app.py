import json
import os
import random
import requests
import time
from dotenv import load_dotenv
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from flask import Flask, render_template, request, jsonify, redirect, session
from authlib.integrations.flask_client import OAuth
from flask import session, redirect
ward_cache = {
    "data": None,
    "timestamp": 0
}
load_dotenv()
WARDS = [
    {"id": 1, "name": "Koramangala", "lat": 12.9352, "lng": 77.6245},
    {"id": 2, "name": "Indiranagar", "lat": 12.9784, "lng": 77.6408},
    {"id": 3, "name": "Whitefield", "lat": 12.9698, "lng": 77.7500},
    {"id": 4, "name": "HSR Layout", "lat": 12.9116, "lng": 77.6389},
    {"id": 5, "name": "Jayanagar", "lat": 12.9250, "lng": 77.5938},
    {"id": 6, "name": "BTM Layout", "lat": 12.9166, "lng": 77.6101},
    {"id": 7, "name": "MG Road", "lat": 12.9756, "lng": 77.6070},
    {"id": 8, "name": "Electronic City", "lat": 12.8440, "lng": 77.6593},
    {"id": 9, "name": "Marathahalli", "lat": 12.9591, "lng": 77.6974},
    {"id": 10, "name": "Rajajinagar", "lat": 12.9870, "lng": 77.5533},
    {"id": 11, "name": "Basavanagudi", "lat": 12.9400, "lng": 77.5700},
    {"id": 12, "name": "Malleshwaram", "lat": 13.0028, "lng": 77.5711},
    {"id": 13, "name": "Yelahanka", "lat": 13.1007, "lng": 77.5963},
    {"id": 14, "name": "Hebbal", "lat": 13.0358, "lng": 77.5970},
    {"id": 15, "name": "Bannerghatta Road", "lat": 12.8880, "lng": 77.5970},
    {"id": 16, "name": "JP Nagar", "lat": 12.9080, "lng": 77.5850},
    {"id": 17, "name": "Banashankari", "lat": 12.9280, "lng": 77.5500},
    {"id": 18, "name": "Hennur", "lat": 13.0285, "lng": 77.6275},
    {"id": 19, "name": "KR Puram", "lat": 12.9988, "lng": 77.6908},
    {"id": 20, "name": "Padmanabhanagar", "lat": 12.9150, "lng": 77.5450},
    {"id": 21, "name": "Sadashivanagar", "lat": 13.0060, "lng": 77.5750},
    {"id": 22, "name": "Domlur", "lat": 12.9610, "lng": 77.6360},
    {"id": 23, "name": "Sarjapur Road", "lat": 12.9100, "lng": 77.6850},
    {"id": 24, "name": "Bellandur", "lat": 12.9300, "lng": 77.6800}
]

print("WEATHER KEY:", os.getenv("WEATHER_API_KEY"))
print("SECRET_KEY =", os.getenv("SECRET_KEY"))
def generate_metrics():
    return {
        "aqi": random.randint(60, 160),
        "temp": round(random.uniform(25, 31), 1),
        "rainfall": random.randint(20, 80),
        "humidity": random.randint(60, 85),
        "floodRisk": random.randint(10, 60),
        "noise": random.randint(50, 90),
        "waterQuality": random.randint(55, 90)
    }

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///gaiatwin.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = os.getenv("SECRET_KEY")

oauth = OAuth(app)
db = SQLAlchemy(app)
def get_weather(lat, lon):
    API_KEY = os.getenv("WEATHER_API_KEY")

    try:
        url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={API_KEY}&units=metric"
        res = requests.get(url, timeout=5)

        if res.status_code != 200:
            print("Weather API error:", res.text)
            return {"temp": 0, "humidity": 0, "rainfall": 0}

        data = res.json()

        return {
            "temp": data.get("main", {}).get("temp", 0),
            "humidity": data.get("main", {}).get("humidity", 0),
            "rainfall": data.get("rain", {}).get("1h", 0)
        }

    except Exception as e:
        print("Weather API error:", e)
        return {"temp": 0, "humidity": 0, "rainfall": 0}
google = oauth.register(
    name='google',
    client_id=os.getenv("GOOGLE_CLIENT_ID"),
    client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={
        'scope': 'openid email profile'
    }
)
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=True)

    name = db.Column(db.String(100), default="User")
    avatar = db.Column(db.String(10), default="GT")
@app.route('/create-db')
def create_db():
    db.create_all()
    return "Database created!"
@app.route('/api/profile', methods=['GET'])
def get_profile():
    if "user" not in session:
        return jsonify({"error": "Not logged in"}), 401

    user = User.query.filter_by(email=session["user"]).first()

    return jsonify({
        "email": user.email,
        "name": user.name,
        "avatar": user.avatar
    })
@app.route('/api/profile', methods=['PUT'])
def update_profile():
    if "user" not in session:
        return jsonify({"error": "Not logged in"}), 401

    data = request.get_json()
    user = User.query.filter_by(email=session["user"]).first()

    user.name = data.get("name", user.name)
    user.avatar = data.get("avatar", user.avatar)

    db.session.commit()

    return jsonify({"success": True})
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()

    email = data.get("email")
    password = data.get("password")

    user = User.query.filter_by(email=email).first()

    if user and user.password and check_password_hash(user.password, password):
        session["user"] = email
        return jsonify({"success": True})

    return jsonify({
        "success": False,
        "message": "Invalid credentials"
    })
@app.route('/api/signup', methods=['POST'])
def signup():
    data = request.get_json()

    email = data.get("email")
    password = data.get("password")

    existing_user = User.query.filter_by(email=email).first()

    if existing_user:
        return jsonify({
            "success": False,
            "message": "User already exists"
        })

    hashed_password = generate_password_hash(password)

    new_user = User(
        email=email,
        password=hashed_password
    )

    db.session.add(new_user)
    db.session.commit()

    session["user"] = email

    return jsonify({"success": True})
@app.route('/login/google')
def login_google():
    redirect_uri = "http://127.0.0.1:5000/auth/callback"
    return google.authorize_redirect(redirect_uri)
@app.route('/auth/callback')
def auth_callback():
    token = google.authorize_access_token()
    user_info = token['userinfo']

    email = user_info["email"]

    existing_user = User.query.filter_by(email=email).first()

    if not existing_user:
        google_user = User(
            email=email,
            password=None
        )

        db.session.add(google_user)
        db.session.commit()

    session["user"] = email

    return redirect("/dashboard")
@app.route('/test')
def test():
    return "Flask is working!"
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')
@app.route('/dashboard')
def dashboard():
    if "user" not in session:
        return redirect("/login")

    return render_template("dashboard.html")
@app.route('/api/wards')
def get_wards():
    global ward_cache

    if ward_cache["data"] and (time.time() - ward_cache["timestamp"] < 600):
        return jsonify(ward_cache["data"])

    result = []

    for ward in WARDS:
      weather = get_weather(ward["lat"], ward["lng"])

    # ✅ compute FIRST (outside dictionary)
      aqi_raw = weather["humidity"] * 0.8 + weather["temp"] * 2.5
      aqi = min(300, max(20, int(aqi_raw)))

      result.append({
          "id": ward["id"],
          "name": ward["name"],
          "lat": ward["lat"],
          "lng": ward["lng"],

          "aqi": aqi,
          "temp": weather["temp"],
          "rainfall": weather["rainfall"],
          "humidity": weather["humidity"],

          "floodRisk": min(100, int(weather["rainfall"] * 1.8 + weather["humidity"] * 0.6)),
          "noise": int(60 + (weather["temp"] - 25) * 2),
          "waterQuality": max(40, 100 - int(weather["rainfall"] * 0.8))
      })

    ward_cache["data"] = result
    ward_cache["timestamp"] = time.time()

    return jsonify(result)
@app.route('/userinfo')
def userinfo():
    if "user" not in session:
        return redirect("/login")

    return render_template('userinfo.html')
@app.route('/whatif')
def whatif():
    return render_template('whatifsim.html')
@app.route('/missions')
def missions():
    return render_template('missions.html')
with app.app_context():
    db.create_all()
@app.route('/check')
def check():
    return "CHECK ROUTE WORKING"
if __name__ == "__main__":
    app.run(debug=True)
