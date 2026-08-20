from flask import Flask, render_template, request, redirect, flash, session
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_
from dotenv import load_dotenv
import os
from urllib.parse import quote_plus


app = Flask(__name__)

app.secret_key = 'secret123'


# Load environment variables
load_dotenv()

password = quote_plus(os.getenv('MYSQL_PASSWORD'))

app.config['SQLALCHEMY_DATABASE_URI'] = (
    f'mysql+mysqlconnector://root:{password}@localhost/employee_portal'
)

db = SQLAlchemy(app)


# User model
class User(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    username = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    password = db.Column(
        db.String(100),
        nullable=False
    )


# Employee model
class Employee(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    name = db.Column(
        db.String(100),
        nullable=False
    )

    email = db.Column(
        db.String(120),
        unique=True,
        nullable=False
    )

    department = db.Column(
        db.String(100),
        nullable=False
    )


# Login
@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        username = request.form.get('username')
        password = request.form.get('password')

        user = User.query.filter_by(
            username=username
        ).first()

        if user and user.password == password:

            session['user_id'] = user.id
            session['username'] = user.username

            return redirect('/')

        else:

            flash(
                'Invalid username or password',
                'danger'
            )

    return render_template('login.html')


# Logout
@app.route('/logout')
def logout():

    session.clear()

    return redirect('/login')


# Home page
@app.route('/')
def home():

    if 'user_id' not in session:
        return redirect('/login')

    search = request.args.get('search', '')

    if search:

        employees = Employee.query.filter(
            or_(
                Employee.name.ilike(f'%{search}%'),
                Employee.email.ilike(f'%{search}%'),
                Employee.department.ilike(f'%{search}%')
            )
        ).all()

    else:

        employees = Employee.query.all()

    return render_template(
        'index.html',
        employees=employees,
        search=search
    )


# Add employee
@app.route('/add_employee', methods=['POST'])
def add_employee():

    if 'user_id' not in session:
        return redirect('/login')

    name = request.form.get('name')
    email = request.form.get('email')
    department = request.form.get('department')

    employee = Employee(
        name=name,
        email=email,
        department=department
    )

    db.session.add(employee)
    db.session.commit()

    flash(
        'Employee added successfully!',
        'success'
    )

    return redirect('/')


# Edit employee
@app.route('/edit_employee/<int:id>')
def edit_employee(id):

    if 'user_id' not in session:
        return redirect('/login')

    employee = Employee.query.get_or_404(id)

    return render_template(
        'edit_employee.html',
        employee=employee
    )


# Update employee
@app.route('/update_employee/<int:id>', methods=['POST'])
def update_employee(id):

    if 'user_id' not in session:
        return redirect('/login')

    employee = Employee.query.get_or_404(id)

    employee.name = request.form.get('name')
    employee.email = request.form.get('email')
    employee.department = request.form.get('department')

    db.session.commit()

    flash(
        'Employee updated successfully!',
        'success'
    )

    return redirect('/')


# Delete employee
@app.route('/delete_employee/<int:id>', methods=['POST'])
def delete_employee(id):

    if 'user_id' not in session:
        return redirect('/login')

    employee = Employee.query.get_or_404(id)

    db.session.delete(employee)
    db.session.commit()

    flash(
        'Employee deleted successfully!',
        'success'
    )

    return redirect('/')


# Create database tables
# Create admin user if it doesn't exist

with app.app_context():

    db.create_all()

    user = User.query.filter_by(
        username='admin'
    ).first()

    if not user:

        user = User(
            username='admin',
            password='admin123'
        )

        db.session.add(user)
        db.session.commit()

        print('Admin user created!')


if __name__ == '__main__':

    app.run(debug=True)