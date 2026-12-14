from flask import Flask, redirect, url_for, render_template

app = Flask(__name__)

#Redirect to home page template
@app.route('/')
def index():
    return redirect(url_for('home_template'))

@app.route('/home.html')
def home_template():
    return render_template('home.html')

@app.route('/login.html')
def login_template():
    return render_template('login.html')

@app.route('/registration.html')
def registration_template():
    return render_template('registration.html')

if __name__ == '__main__':
    app.run(debug=True, port=80)