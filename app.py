from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "maryam_secret_key"

DB_NAME = "database.db"


# =========================
# DATABASE INIT
# =========================
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    # USERS TABLE
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            balance REAL DEFAULT 0
        )
    """)

    # TRANSACTIONS TABLE
    c.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            type TEXT,
            amount REAL,
            details TEXT,
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


init_db()


# =========================
# HOME
# =========================
@app.route("/")
def index():
    return render_template("index.html")


# =========================
# SIGNUP
# =========================
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()

        try:
            c.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (name, email, password)
            )
            conn.commit()
            flash("Account Created Successfully ✅", "success")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("Email Already Exists ❌", "danger")

        conn.close()

    return render_template("signup.html")


# =========================
# LOGIN
# =========================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()

        c.execute("SELECT * FROM users WHERE email=?", (email,))
        user = c.fetchone()
        conn.close()

        if user and check_password_hash(user[3], password):
            session["user_id"] = user[0]
            session["user_name"] = user[1]

            flash("Login Successful ✅", "success")
            return redirect(url_for("dashboard"))

        else:
            flash("Invalid Email or Password ❌", "danger")

    return render_template("login.html")


# =========================
# DASHBOARD
# =========================
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        flash("Please Login First!", "warning")
        return redirect(url_for("login"))

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    # Balance
    c.execute("SELECT balance FROM users WHERE id=?", (session["user_id"],))
    balance = c.fetchone()[0]

    # Last Transactions
    c.execute("""
        SELECT type, amount, date
        FROM transactions
        WHERE user_id=?
        ORDER BY date DESC
        LIMIT 5
    """, (session["user_id"],))

    transactions = c.fetchall()
    conn.close()

    return render_template(
        "dashboard.html",
        user_name=session["user_name"],
        balance=balance,
        transactions=transactions
    )


# =========================
# DEPOSIT
# =========================
@app.route("/deposit", methods=["GET", "POST"])
def deposit():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        amount = float(request.form["amount"])

        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()

        c.execute("UPDATE users SET balance = balance + ? WHERE id=?",
                  (amount, session["user_id"]))

        c.execute("INSERT INTO transactions (user_id, type, amount, details) VALUES (?, ?, ?, ?)",
                  (session["user_id"], "Deposit", amount, "Money Added"))

        conn.commit()
        conn.close()

        flash("Deposit Successful 💰", "success")
        return redirect(url_for("dashboard"))

    return render_template("deposit.html")


# =========================
# WITHDRAW
# =========================
@app.route("/withdraw", methods=["GET", "POST"])
def withdraw():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        amount = float(request.form["amount"])

        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()

        # Check Balance
        c.execute("SELECT balance FROM users WHERE id=?", (session["user_id"],))
        balance = c.fetchone()[0]

        if amount > balance:
            flash("Not Enough Balance ❌", "danger")
            return redirect(url_for("withdraw"))

        # Deduct Balance
        c.execute("UPDATE users SET balance = balance - ? WHERE id=?",
                  (amount, session["user_id"]))

        # Save Transaction
        c.execute("INSERT INTO transactions (user_id, type, amount, details) VALUES (?, ?, ?, ?)",
                  (session["user_id"], "Withdraw", amount, "Money Withdrawn"))

        conn.commit()
        conn.close()

        flash("Withdraw Successful 💸", "success")
        return redirect(url_for("dashboard"))

    return render_template("withdraw.html")


# =========================
# HISTORY PAGE
# =========================
@app.route("/history")
def history():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()

    c.execute("""
        SELECT type, amount, details, date
        FROM transactions
        WHERE user_id=?
        ORDER BY date DESC
    """, (session["user_id"],))

    transactions = c.fetchall()
    conn.close()

    return render_template("history.html", transactions=transactions)


# =========================
# LOGOUT
# =========================
@app.route("/logout")
def logout():
    session.clear()
    flash("Logged Out Successfully 👋", "success")
    return redirect(url_for("login"))


# =========================
# RUN
# =========================
if __name__ == "__main__":
    app.run(debug=True)
