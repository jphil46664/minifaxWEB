import os
import hmac
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from threading import Lock
from flask import Flask, abort, redirect, render_template, request, url_for
from printer import print_message, simulation

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8192
DB = Path(os.getenv("FAX_DB", str(Path(__file__).with_name("messages.db"))))
lock = Lock()
last_print = float("-inf")

def init_db():
    with sqlite3.connect(DB) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY, sender TEXT NOT NULL,
            message TEXT NOT NULL, created TEXT NOT NULL,
            status TEXT NOT NULL)""")

def clean(value):
    return "".join(c for c in value if c.isprintable() or c == "\n").strip()

def authorize():
    pin = os.getenv("FAX_PIN", "")
    if not pin:
        abort(503, "Configure FAX_PIN before sending.")
    if not hmac.compare_digest(request.form.get("pin", "").encode(), pin.encode()):
        abort(403, "Incorrect access code.")

def cooldown():
    global last_print
    now = time.monotonic()
    if now - last_print < 10:
        abort(429, "Wait ten seconds before printing again.")
    last_print = now

def deliver(row):
    try:
        status = print_message(row[1], row[2], row[3])
    except Exception as exc:
        app.logger.error("Printer error: %s", exc)
        status = "failed"
    with sqlite3.connect(DB) as db:
        db.execute("UPDATE messages SET status=? WHERE id=?", (status, row[0]))

@app.after_request
def headers(response):
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response

@app.get("/")
def index():
    with sqlite3.connect(DB) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute("SELECT * FROM messages ORDER BY id DESC LIMIT 50").fetchall()
    return render_template("index.html", messages=rows, simulation=simulation())

@app.route("/send", methods=["GET", "POST"])
def send():
    if request.method == "GET":
        return render_template("send.html")
    authorize()
    sender = clean(request.form.get("sender", "")).replace("\n", " ")
    message = clean(request.form.get("message", ""))
    if not sender or len(sender) > 40 or not message or len(message) > 500:
        abort(400, "Name: 1-40 characters; message: 1-500 characters.")
    with lock:
        cooldown()
        created = datetime.now().strftime("%d.%m.%Y %H:%M")
        with sqlite3.connect(DB) as db:
            cursor = db.execute("INSERT INTO messages(sender,message,created,status) VALUES(?,?,?,?)",
                                (sender, message, created, "pending"))
            row = (cursor.lastrowid, sender, message, created)
        deliver(row)
    return redirect(url_for("index"), code=303)

@app.post("/reprint/<int:message_id>")
def reprint(message_id):
    authorize()
    with lock:
        with sqlite3.connect(DB) as db:
            row = db.execute("SELECT id,sender,message,created FROM messages WHERE id=?",
                             (message_id,)).fetchone()
        if row is None:
            abort(404)
        cooldown()
        deliver(row)
    return redirect(url_for("index"), code=303)

init_db()
