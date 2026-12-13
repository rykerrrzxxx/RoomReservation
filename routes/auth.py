
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from models.user import create_user, get_user_by_email
from utils.security import hash_password, verify_password

auth = Blueprint("auth", __name__)


# =====================================
# USER REGISTRATION
# =====================================
@auth.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        fullname = request.form.get("fullname", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not fullname or not email or not password:
            flash("Please fill in all fields.", "error")
            return redirect(url_for("auth.register"))

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
            return redirect(url_for("auth.register"))

        try:
            existing_user = get_user_by_email(email)

            if existing_user:
                flash("Email already registered.", "error")
                return redirect(url_for("auth.register"))

            hashed_password = hash_password(password)

            create_user(fullname, email, hashed_password)

            flash("Registration successful! Please login.", "success")
            return redirect(url_for("auth.login"))

        except Exception as e:
            print("REGISTRATION ERROR:", e)
            flash("Unable to register. Please try again.", "error")
            return redirect(url_for("auth.register"))

    return render_template("register.html")


# =====================================
# USER LOGIN
# =====================================
@auth.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        try:
            user = get_user_by_email(email)

            if user and verify_password(password, user["password"]):

                # Get the actual user role
                user_role = str(user["role"]).strip().lower()

                # Debugging information
                print("================================")
                print("LOGIN USER:", user["fullname"])
                print("DATABASE ROLE:", repr(user["role"]))
                print("PROCESSED ROLE:", repr(user_role))
                print("================================")

                # Clear previous session
                session.clear()

                # Save user information
                session["user_id"] = user["id"]
                session["fullname"] = user["fullname"]
                session["role"] = user_role

                flash("Login successful!", "success")

                # Redirect based on role
                if user_role == "admin":
                    return redirect(url_for("admin.dashboard"))

                elif user_role == "customer":
                    return redirect(url_for("customer.dashboard"))

                else:
                    session.clear()
                    flash("Invalid account role. Please contact the administrator.", "error")
                    return redirect(url_for("auth.login"))

            flash("Invalid email or password.", "error")
            return redirect(url_for("auth.login"))

        except Exception as e:
            print("LOGIN ERROR:", e)
            flash("Something went wrong during login.", "error")
            return redirect(url_for("auth.login"))

    return render_template("login.html")


# =====================================
# USER LOGOUT
# =====================================
@auth.route("/logout")
def logout():

    session.clear()

    flash("You have successfully logged out.", "success")

    return redirect(url_for("auth.login"))
