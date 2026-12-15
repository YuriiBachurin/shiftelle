from flask import Flask, flash, redirect, render_template, request, session, url_for
from peewee import *
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)

#Secret key required for session handling
app.config["SECRET_KEY"] = "dev-secret-shifts-key-2026"

# SQLite database
db = SqliteDatabase("shiftelle.db")

ALLOWED_POSITIONS = ["Barista", "Cashier", "Waiter", "Cook"]

class User(Model):
  username = CharField(unique=True)
  email = CharField(unique=True)
  password_hash = CharField()
  position = CharField()
  role = CharField(default="employee")

  class Meta:
    database = db

def create_tables_and_data():
  db.connect(reuse_if_open=True)
  db.create_tables([User])
  db.close()

@app.before_request
def before_request():
  if db.is_closed():
    db.connect()

@app.after_request
def after_request(response):
  if not db.is_closed():
    db.close()
  return response

#Redirect to home page template
@app.route('/')
def index():
    return redirect(url_for('home_template'))

@app.route('/home.html')
def home_template():
    current_user = None
    if "user_id" in session:
        current_user = User.get_or_none(User.id == session["user_id"])
    return render_template("home.html", user=current_user)

@app.route('/registration.html', methods=["GET", "POST"])
def registration_template():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        password_confirmation = request.form.get("password_confirmation", "")
        position = request.form.get("position", "").strip()
        terms = request.form.get("terms")

        if (
            not username
            or not email
            or not password
            or not password_confirmation
            or not position
        ):
            flash("Fill in all required fields.", "error")
            return redirect(url_for("registration_template"))

        if not terms:
            flash("Accept the Terms & Conditions.", "error")
            return redirect(url_for("registration_template"))

        if password != password_confirmation:
            flash("The passwords are not the same.", "error")
            return redirect(url_for("registration_template"))

        if position not in ALLOWED_POSITIONS:
            flash("Select the correct position.", "error")
            return redirect(url_for("registration_template"))

        if User.get_or_none(User.username == username):
            flash("This username is already taken.", "error")
            return redirect(url_for("registration_template"))

        if User.get_or_none(User.email == email):
            flash("An account with this email address already exists.", "error")
            return redirect(url_for("registration_template"))

        User.create(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            position=position,
        )

        flash("The account has been created. You can log in.", "success")
        return redirect(url_for("login_template"))

    return render_template("registration.html")


@app.route('/login.html', methods=["GET", "POST"])
def login_template():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.get_or_none(User.email == email)

        if user and check_password_hash(user.password_hash, password):
            session["user_id"] = user.id
            flash(f"Logged in as {user.username} ({user.position}).", "success")
            return redirect(url_for("home_template"))

        flash("Incorrect email or password.", "error")
        return redirect(url_for("login_template"))

    return render_template("login.html")

@app.route("/logout")
def logout():
  session.pop("user_id", None)
  flash("Logged out.", "info")
  return redirect(url_for("login_template"))


if __name__ == '__main__':
    create_tables_and_data()
    app.run(debug=True, port=80)