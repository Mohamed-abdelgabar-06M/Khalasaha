from flask import Flask, render_template, request, redirect, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import os
app = Flask(__name__)
app.secret_key = "secret123"

ADMIN_USERNAME = "mohamed abdelgabar"
ADMIN_PASSWORD = "063589"

def init_db():
    conn = sqlite3.connect("db.sqlite3")
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        username TEXT UNIQUE,
        password TEXT,
        streak INTEGER DEFAULT 1
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY,
        user_id INTEGER,
        text TEXT,
        done INTEGER DEFAULT 0
    )
    """)

    conn.commit()
    conn.close()

init_db()

@app.route("/", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["user_id"] = "admin"
            return redirect("/dashboard")

        conn = sqlite3.connect("db.sqlite3")
        cur = conn.cursor()

        cur.execute("SELECT * FROM users WHERE username=?", (username,))
        user = cur.fetchone()

        if user:
            if check_password_hash(user[2], password):
                session["user_id"] = user[0]
                return redirect("/dashboard")
        else:
            hashed = generate_password_hash(password)
            cur.execute("INSERT INTO users (username,password) VALUES (?,?)",(username,hashed))
            conn.commit()
            return redirect("/")

    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/")

    conn = sqlite3.connect("db.sqlite3")
    cur = conn.cursor()

    cur.execute("SELECT username,streak FROM users ORDER BY streak DESC")
    leaderboard = cur.fetchall()

    is_admin = session["user_id"] == "admin"

    return render_template("dashboard.html", leaderboard=leaderboard, is_admin=is_admin)

@app.route("/tasks")
def tasks():
    if "user_id" not in session:
        return redirect("/")

    conn = sqlite3.connect("db.sqlite3")
    cur = conn.cursor()

    if session["user_id"] == "admin":
        cur.execute("SELECT id FROM users WHERE username=?", (ADMIN_USERNAME,))
        user = cur.fetchone()
        if not user:
            cur.execute("INSERT INTO users (username,password) VALUES (?,?)",(ADMIN_USERNAME,"admin"))
            conn.commit()
            user_id = cur.lastrowid
        else:
            user_id = user[0]
    else:
        user_id = session["user_id"]

    cur.execute("SELECT text,id,done FROM tasks WHERE user_id=?", (user_id,))
    tasks = cur.fetchall()

    return render_template("tasks.html", tasks=tasks)

@app.route("/add", methods=["POST"])
def add():
    text = request.form["task"]

    if session["user_id"] == "admin":
        conn = sqlite3.connect("db.sqlite3")
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE username=?", (ADMIN_USERNAME,))
        user_id = cur.fetchone()[0]
    else:
        user_id = session["user_id"]

    conn = sqlite3.connect("db.sqlite3")
    cur = conn.cursor()
    cur.execute("INSERT INTO tasks (user_id,text) VALUES (?,?)",(user_id,text))
    conn.commit()

    return redirect("/tasks")

@app.route("/delete/<int:id>")
def delete(id):
    conn = sqlite3.connect("db.sqlite3")
    cur = conn.cursor()
    cur.execute("DELETE FROM tasks WHERE id=?", (id,))
    conn.commit()
    return redirect("/tasks")

@app.route("/clear")
def clear():
    conn = sqlite3.connect("db.sqlite3")
    cur = conn.cursor()

    if session["user_id"] == "admin":
        cur.execute("DELETE FROM tasks")
    else:
        cur.execute("DELETE FROM tasks WHERE user_id=?", (session["user_id"],))

    conn.commit()
    return redirect("/tasks")

@app.route("/complete/<int:id>")
def complete(id):
    conn = sqlite3.connect("db.sqlite3")
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET done = 1 WHERE id=?", (id,))
    conn.commit()
    return redirect("/tasks")

@app.route("/reset")
def reset():
    if session["user_id"] == "admin":
        conn = sqlite3.connect("db.sqlite3")
        cur = conn.cursor()
        cur.execute("DELETE FROM users")
        cur.execute("DELETE FROM tasks")
        conn.commit()
    return redirect("/dashboard")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))