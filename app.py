"""IS211 • Classroom Corner"""
import os
import secrets
import sqlite3
from pathlib import Path

import bleach
from flask import (Flask, abort, flash, g, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
folder = Path(os.getenv("BLOG_DIR", app.instance_path))
folder.mkdir(parents=True, exist_ok=True)
key = folder / "secret"
if not key.exists():
    key.write_text(secrets.token_hex(32))
app.config.update(SECRET_KEY=key.read_text(), MAX_CONTENT_LENGTH=256000,
                  SESSION_COOKIE_SAMESITE="Lax")


def db():
    if "db" not in g:
        g.db = sqlite3.connect(folder / "blog.sqlite")
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


@app.teardown_appcontext
def close(error):
    if "db" in g:
        g.db.close()


def initialize():
    connection = db()
    connection.executescript("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY, username TEXT UNIQUE, name TEXT, password TEXT);
    CREATE TABLE IF NOT EXISTS categories(
        id INTEGER PRIMARY KEY, name TEXT UNIQUE COLLATE NOCASE);
    CREATE TABLE IF NOT EXISTS posts(
        id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, body TEXT NOT NULL,
        author INTEGER NOT NULL REFERENCES users(id),
        category INTEGER NOT NULL REFERENCES categories(id),
        published INTEGER NOT NULL DEFAULT 1,
        posted TEXT DEFAULT CURRENT_TIMESTAMP);
    """)
    if connection.execute("SELECT 1 FROM users").fetchone():
        return
    with connection:
        for username, name, password in [
            ("chantel", "Ms. Chantel", "Blocks!211"),
            ("teacher", "Guest Teacher", "Paint!211")]:
            connection.execute("INSERT INTO users(username,name,password) VALUES(?,?,?)",
                               (username, name, generate_password_hash(password, method="pbkdf2:sha256:1000000")))
        connection.executemany("INSERT INTO categories(name) VALUES(?)",
                               [("STEAM",), ("Creative play",), ("Feelings",)])
        connection.executemany("""
            INSERT INTO posts(title,body,author,category,posted)
            VALUES(?,?,?,?,datetime('now',?))""", [
            ("A breath like a bear", "We put our hands on our bellies and took slow breaths. <strong>What helps you feel calm?</strong>", 2, 3, "-2 days"),
            ("The coffee shop is open", "A phone, a pencil and a pad turned our dramatic play area into a café. Taking orders gave us a reason to write before we knew how to spell every word.", 1, 2, "-1 day"),
            ("How far can a car roll?", "We propped a ramp on one block and marked where the car stopped. Then we added a second block.\n\n<strong>Try it together</strong>\nWhat could you change to make the car travel farther?", 1, 1, "0 days")])


with app.app_context():
    initialize()


@app.cli.command("password")
def change_password():
    """Reset a demo password from the terminal."""
    import click
    user = click.prompt("Username", type=click.Choice(["chantel", "teacher"]))
    password = click.prompt("New password", hide_input=True, confirmation_prompt=True)
    with db():
        db().execute("UPDATE users SET password=? WHERE username=?",
                     (generate_password_hash(password, method="pbkdf2:sha256:1000000"), user))


@app.before_request
def identify():
    session.setdefault("token", secrets.token_urlsafe())
    if request.method == "POST" and request.form.get("token") != session["token"]:
        abort(400)
    g.user = db().execute("SELECT * FROM users WHERE id=?", (session.get("uid"),)).fetchone()
    if request.path.startswith("/dashboard") and not g.user:
        return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = db().execute("SELECT * FROM users WHERE username=?",
                            (request.form["username"].strip(),)).fetchone()
        if user and check_password_hash(user["password"], request.form["password"]):
            session.clear()
            session["uid"] = user["id"]
            return redirect("/dashboard")
        flash("Check your username and password.")
    return render_template("page.html", mode="login")


@app.post("/logout")
def logout():
    session.clear()
    return redirect("/")


QUERY = """SELECT posts.*, users.name AS writer, categories.name AS topic
           FROM posts JOIN users ON author=users.id JOIN categories ON category=categories.id """
ORDER = " ORDER BY posted DESC, posts.id DESC"


@app.get("/")
@app.get("/category/<int:category>")
@app.get("/post/<int:post>")
def feed(category=None, post=None):
    sql = QUERY + " WHERE published=1"
    args = ()
    if post is not None:
        sql += " AND posts.id=?"
        args = (post,)
    elif category is not None:
        sql += " AND category=?"
        args = (category,)
    rows = db().execute(sql + ORDER, args).fetchall()
    if post is not None and not rows:
        abort(404)
    return render_template("page.html", mode="feed", posts=rows, active=category,
                           categories=db().execute("SELECT * FROM categories ORDER BY name"))


@app.get("/dashboard")
def dashboard():
    rows = db().execute(QUERY + " WHERE author=?" + ORDER, (g.user["id"],))
    return render_template("page.html", mode="dashboard", posts=rows)


def owned(number):
    row = db().execute("SELECT * FROM posts WHERE id=? AND author=?",
                       (number, g.user["id"])).fetchone()
    return row or abort(404)


@app.route("/dashboard/new", methods=["GET", "POST"])
@app.route("/dashboard/edit/<int:number>", methods=["GET", "POST"])
def editor(number=None):
    post = owned(number) if number is not None else {}
    if request.method == "POST":
        title = request.form["title"].strip()
        topic = request.form["new"].strip() or request.form["topic"]
        body = bleach.clean(request.form["body"].strip(), strip=True, attributes={},
                            tags={"strong", "em", "br", "p", "ul", "li", "b", "i"})
        if not (0 < len(title) <= 140 and 0 < len(topic) <= 40
                and bleach.clean(body, tags=[], strip=True).strip()):
            flash("Enter a title, a category and some text.")
        else:
            with db():
                db().execute("INSERT OR IGNORE INTO categories(name) VALUES(?)", (topic,))
                cat = db().execute("SELECT id FROM categories WHERE name=?", (topic,)).fetchone()[0]
                if post:
                    db().execute("UPDATE posts SET title=?,body=?,category=? WHERE id=?",
                                 (title, body, cat, number))
                else:
                    db().execute("INSERT INTO posts(title,body,category,author,published) VALUES(?,?,?,?,?)",
                                 (title, body, cat, g.user["id"], int("draft" not in request.form)))
            flash("Post saved.")
            return redirect("/dashboard")
    return render_template("page.html", mode="editor", post=post,
                           categories=db().execute("SELECT * FROM categories ORDER BY name"))


@app.post("/dashboard/<int:number>/<action>")
def manage(number, action):
    owned(number)
    commands = {"delete": "DELETE FROM posts WHERE id=?",
                "publish": "UPDATE posts SET published=1 WHERE id=?",
                "unpublish": "UPDATE posts SET published=0 WHERE id=?"}
    if action not in commands:
        abort(404)
    with db():
        db().execute(commands[action], (number,))
    flash({"delete": "Post deleted.", "publish": "Post published.",
           "unpublish": "Post moved to drafts."}[action])
    return redirect("/dashboard")


if __name__ == "__main__":
    app.run(port=int(os.getenv("PORT", "5000")))
