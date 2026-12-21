from datetime import date, datetime, timedelta
from flask import Flask, flash, redirect, render_template, request, session, url_for
from peewee import *
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)

#Secret key required for session handling
app.config["SECRET_KEY"] = "dev-secret-shifts-key-2026"

# SQLite database
db = SqliteDatabase("shiftelle.db")

ALLOWED_POSITIONS = ["Barista", "Cashier", "Waiter", "Cook"]
ALLOWED_ROLES = ["employee", "manager", "admin"]
MANAGER_ROLES = ["manager", "admin"]

class User(Model):
  username = CharField(unique=True)
  email = CharField(unique=True)
  password_hash = CharField()
  position = CharField()
  role = CharField(default="employee")

  class Meta:
    database = db

class Shift(Model):
  employee = ForeignKeyField(User, backref="shifts", on_delete="CASCADE")
  shift_date = DateField()
  start_time = TimeField()
  end_time = TimeField()
  position = CharField(default="")
  note = CharField(default="")

  class Meta:
    database = db

def create_tables_and_data():
  db.connect(reuse_if_open=True)
  db.create_tables([User, Shift])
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

def get_current_user():
  if "user_id" in session:
    return User.get_or_none(User.id == session["user_id"])
  return None


def can_manage_shifts(user):
  return user is not None and user.role in MANAGER_ROLES


def get_week_days(week_param=None):
  base_date = date.today()
  if week_param:
    try:
      base_date = datetime.strptime(week_param, "%Y-%m-%d").date()
    except ValueError:
      base_date = date.today()

  monday = base_date - timedelta(days=base_date.weekday())
  return [monday + timedelta(days=i) for i in range(7)]

#Form validation
def parse_shift_form(form):
  employee_id = form.get("employee_id", "")
  shift_date_str = form.get("shift_date", "")
  start_time_str = form.get("start_time", "")
  end_time_str = form.get("end_time", "")
  selected_position = form.get("position", "")
  note = form.get("note", "").strip()

  if (
      not employee_id
      or not shift_date_str
      or not start_time_str
      or not end_time_str
  ):
    return None, "Enter the date and shift hours, and select an employee."

  employee = User.get_or_none(User.id == employee_id)
  if employee is None:
    return None, "The selected employee does not exist."

  try:
    shift_date = datetime.strptime(shift_date_str, "%Y-%m-%d").date()
    start_time = datetime.strptime(start_time_str, "%H:%M").time()
    end_time = datetime.strptime(end_time_str, "%H:%M").time()
  except ValueError:
    return None, "Incorrect date or time format."

  if end_time <= start_time:
    return None, "The shift end time must be later than the start time."

  if selected_position:
    if selected_position not in ALLOWED_POSITIONS:
      return None, "Select the correct position."
    shift_position = selected_position
  else:
    shift_position = employee.position

  return {
      "employee": employee,
      "shift_date": shift_date,
      "start_time": start_time,
      "end_time": end_time,
      "position": shift_position,
      "note": note,
  }, None

#No overlaping shifts
def has_overlapping_shift(
    employee, shift_date, start_time, end_time, exclude_shift_id=None
):
  query = Shift.select().where(
      (Shift.employee == employee)
      & (Shift.shift_date == shift_date)
      & (Shift.start_time < end_time)
      & (Shift.end_time > start_time)
  )
  if exclude_shift_id is not None:
    query = query.where(Shift.id != exclude_shift_id)

  return query.exists()

#Redirect to home page template
@app.route('/')
def index():
    return redirect(url_for('home_template'))

@app.route("/home.html")
def home_template():
  current_user = get_current_user()
  return render_template(
      "home.html",
      user=current_user,
      can_manage=can_manage_shifts(current_user),
  )

@app.route("/shift")
def shift_template():
  current_user = get_current_user()
  if current_user is None:
    flash("Log in to view the shift schedule.", "error")
    return redirect(url_for("login_template"))

  week_param = request.args.get("week")
  week_days = get_week_days(week_param)
  week_start = week_days[0]
  week_end = week_days[-1]

  prev_week = (week_start - timedelta(days=7)).strftime("%Y-%m-%d")
  next_week = (week_start + timedelta(days=7)).strftime("%Y-%m-%d")

  employees = list(User.select().order_by(User.username.asc()))

  week_shifts = (
      Shift.select(Shift, User)
      .join(User)
      .where((Shift.shift_date >= week_start) & (Shift.shift_date <= week_end))
      .order_by(Shift.start_time.asc())
  )

  schedule = {
      employee.id: {day: [] for day in week_days} for employee in employees
    }
  daily_employees = {day: set() for day in week_days}

  for s in week_shifts:
      if s.employee.id in schedule and s.shift_date in schedule[s.employee.id]:
          schedule[s.employee.id][s.shift_date].append(s)
          daily_employees[s.shift_date].add(s.employee.id)

  daily_coverage = {day: len(ids) for day, ids in daily_employees.items()}

  return render_template(
      "shift.html",
      user=current_user,
      employees=employees,
      week_days=week_days,
      week_start=week_start,
      week_end=week_end,
      prev_week=prev_week,
      next_week=next_week,
      schedule=schedule,
      daily_coverage=daily_coverage,
      can_manage=can_manage_shifts(current_user),
  )


@app.route("/add-shift", methods=["GET", "POST"])
def add_shift_template():
  current_user = get_current_user()
  if current_user is None:
    flash("Log in to proceed with adding changes.", "error")
    return redirect(url_for("login_template"))

  if not can_manage_shifts(current_user):
    flash("Only an admin or manager can add shifts.", "error")
    return redirect(url_for("shift_template"))

  if request.method == "POST":
    data, error = parse_shift_form(request.form)
    if error:
      flash(error, "error")
      return redirect(url_for("add_shift_template"))

    if has_overlapping_shift(
        data["employee"],
        data["shift_date"],
        data["start_time"],
        data["end_time"],
    ):
      flash(
          f"{data['employee'].username} already has an overlapping shift on"
          f" {data['shift_date']}.",
          "error",
      )
      return redirect(url_for("add_shift_template"))

    Shift.create(
        employee=data["employee"],
        shift_date=data["shift_date"],
        start_time=data["start_time"],
        end_time=data["end_time"],
        position=data["position"],
        note=data["note"],
    )

    flash(
        f"Added a shift for {data['employee'].username} ({data['position']},"
        f" {data['shift_date']}).",
        "success",
    )
    return redirect(
        url_for("shift_template", week=data["shift_date"].strftime("%Y-%m-%d"))
    )

  employees = User.select().order_by(User.username.asc())
  return render_template(
      "add-shift.html",
      user=current_user,
      employees=employees,
      positions=ALLOWED_POSITIONS,
      can_manage=can_manage_shifts(current_user),
  )

@app.route("/edit-shift/<int:shift_id>", methods=["GET", "POST"])
def edit_shift_template(shift_id):
  current_user = get_current_user()
  if current_user is None:
    flash("Log in to edit shifts.", "error")
    return redirect(url_for("login_template"))

  if not can_manage_shifts(current_user):
    flash("Only an admin or manager can edit shifts.", "error")
    return redirect(url_for("shift_template"))

  shift = Shift.get_or_none(Shift.id == shift_id)
  if shift is None:
    flash("Shift not found.", "error")
    return redirect(url_for("shift_template"))

  if request.method == "POST":
    data, error = parse_shift_form(request.form)
    if error:
      flash(error, "error")
      return redirect(url_for("edit_shift_template", shift_id=shift.id))

    if has_overlapping_shift(
        data["employee"],
        data["shift_date"],
        data["start_time"],
        data["end_time"],
        exclude_shift_id=shift.id,
    ):
      flash(
          f"{data['employee'].username} already has an overlapping shift on"
          f" {data['shift_date']}.",
          "error",
      )
      return redirect(url_for("edit_shift_template", shift_id=shift.id))

    shift.employee = data["employee"]
    shift.shift_date = data["shift_date"]
    shift.start_time = data["start_time"]
    shift.end_time = data["end_time"]
    shift.position = data["position"]
    shift.note = data["note"]
    shift.save()

    flash("Shift updated.", "success")
    return redirect(
        url_for("shift_template", week=shift.shift_date.strftime("%Y-%m-%d"))
    )

  employees = User.select().order_by(User.username.asc())
  return render_template(
      "edit-shift.html",
      user=current_user,
      shift=shift,
      employees=employees,
      positions=ALLOWED_POSITIONS,
      can_manage=can_manage_shifts(current_user),
  )


@app.route("/delete-shift/<int:shift_id>", methods=["POST"])
def delete_shift(shift_id):
  current_user = get_current_user()
  if current_user is None:
    flash("Log in to delete shifts.", "error")
    return redirect(url_for("login_template"))

  if not can_manage_shifts(current_user):
    flash("Only an admin or manager can delete shifts.", "error")
    return redirect(url_for("shift_template"))

  shift = Shift.get_or_none(Shift.id == shift_id)
  if shift is None:
    flash("Shift not found.", "error")
    return redirect(url_for("shift_template"))

  week_param = shift.shift_date.strftime("%Y-%m-%d")
  shift.delete_instance()
  flash("Shift deleted.", "info")
  return redirect(url_for("shift_template", week=week_param))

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