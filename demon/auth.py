from flask import Flask, render_template, jsonify, session, redirect, url_for, flash
from auth import auth_bp, bcrypt
from flask_session import Session  # to manage server-side sessions
from flask import Blueprint
from flask_bcrypt import Bcrypt
from pymongo import MongoClient
from bson.objectid import ObjectId

bcrypt = Bcrypt()
auth_bp = Blueprint("auth", __name__)
# simple test route
@auth_bp.route("/hello")
def hello():
    return "Hello from auth blueprint!"

# Mongo setup (adjust to your Mongo URI)
client = MongoClient("mongodb://localhost:27017/")
db = client["iot_dashboard"]
users_collection = db["users"]

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        # Check if user exists
        if users_collection.find_one({"email": email}):
            flash("Email already registered!", "danger")
            return redirect(url_for("auth.register"))

        hashed_pw = bcrypt.generate_password_hash(password).decode("utf-8")
        users_collection.insert_one({"email": email, "password": hashed_pw})
        flash("✅ Registration successful. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html")

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        user = users_collection.find_one({"email": email})
        if user and bcrypt.check_password_hash(user["password"], password):
            session["user_id"] = str(user["_id"])
            session["email"] = user["email"]
            flash("✅ Logged in successfully.", "success")
            return redirect(url_for("index"))
        else:
            flash("❌ Invalid email or password", "danger")
            return redirect(url_for("auth.login"))

    return render_template("login.html")

@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("👋 Logged out successfully.", "info")
    return redirect(url_for("auth.login"))
