from flask import Flask, render_template, request, redirect, flash, session
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_
from dotenv import load_dotenv
import os
from urllib.parse import quote_plus

from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    jwt_required,
    get_jwt_identity
)


app = Flask(__name__)


# Load environment variables
load_dotenv()


app.secret_key = os.getenv('SECRET_KEY')

app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY')


jwt = JWTManager(app)


password = quote_plus(os.getenv('MYSQL_PASSWORD'))


app.config['SQLALCHEMY_DATABASE_URI'] = (
    f'mysql+mysqlconnector://root:{password}@localhost/employee_portal'
)


db = SQLAlchemy(app)


# =========================================================
# User Model
# =========================================================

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


# =========================================================
# Employee Model
# =========================================================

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


# =========================================================
# Normal Website Login
# =========================================================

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


# =========================================================
# JWT Login API
# =========================================================

@app.route('/api/login', methods=['POST'])
def api_login():

    data = request.get_json()

    username = data.get('username')
    password = data.get('password')

    user = User.query.filter_by(
        username=username
    ).first()

    if user and user.password == password:

        # Create session also
        session['user_id'] = user.id
        session['username'] = user.username

        # Create JWT token
        access_token = create_access_token(
            identity=str(user.id)
        )

        return {
            'message': 'Login successful',
            'access_token': access_token
        }, 200

    return {
        'message': 'Invalid username or password'
    }, 401


# =========================================================
# JWT Protected Profile API
# =========================================================

@app.route('/api/profile', methods=['GET'])
@jwt_required()
def profile():

    user_id = get_jwt_identity()

    user = User.query.get(int(user_id))

    if not user:

        return {
            'message': 'User not found'
        }, 404

    return {
        'id': user.id,
        'username': user.username
    }, 200


# =========================================================
# JWT - Get Employees
# =========================================================

@app.route('/api/employees', methods=['GET'])
@jwt_required()
def get_employees():

    employees = Employee.query.all()

    employee_list = []

    for employee in employees:

        employee_list.append({

            'id': employee.id,
            'name': employee.name,
            'email': employee.email,
            'department': employee.department

        })

    return {
        'employees': employee_list
    }, 200


# =========================================================
# JWT - Add Employee
# =========================================================

@app.route('/api/employees', methods=['POST'])
@jwt_required()
def add_employee_api():

    data = request.get_json()

    name = data.get('name')
    email = data.get('email')
    department = data.get('department')

    employee = Employee(

        name=name,
        email=email,
        department=department

    )

    db.session.add(employee)
    db.session.commit()

    return {

        'message': 'Employee added successfully',

        'employee': {

            'id': employee.id,
            'name': employee.name,
            'email': employee.email,
            'department': employee.department

        }

    }, 201


# =========================================================
# JWT - Update Employee
# =========================================================

@app.route('/api/employees/<int:id>', methods=['PUT'])
@jwt_required()
def update_employee_api(id):

    employee = Employee.query.get(id)

    if not employee:

        return {
            'message': 'Employee not found'
        }, 404

    data = request.get_json()

    employee.name = data.get('name')
    employee.email = data.get('email')
    employee.department = data.get('department')

    db.session.commit()

    return {

        'message': 'Employee updated successfully',

        'employee': {

            'id': employee.id,
            'name': employee.name,
            'email': employee.email,
            'department': employee.department

        }

    }, 200


# =========================================================
# JWT - Delete Employee
# =========================================================

@app.route('/api/employees/<int:id>', methods=['DELETE'])
@jwt_required()
def delete_employee_api(id):

    employee = Employee.query.get(id)

    if not employee:

        return {
            'message': 'Employee not found'
        }, 404

    db.session.delete(employee)
    db.session.commit()

    return {

        'message': 'Employee deleted successfully'

    }, 200


# =========================================================
# Logout
# =========================================================

@app.route('/logout')
def logout():

    session.clear()

    return redirect('/login')


# =========================================================
# Home Page
# =========================================================

@app.route('/')
def home():

    if 'user_id' not in session:

        return redirect('/login')

    search = request.args.get(
        'search',
        ''
    )

    if search:

        employees = Employee.query.filter(

            or_(

                Employee.name.ilike(
                    f'%{search}%'
                ),

                Employee.email.ilike(
                    f'%{search}%'
                ),

                Employee.department.ilike(
                    f'%{search}%'
                )

            )

        ).all()

    else:

        employees = Employee.query.all()

    return render_template(

        'index.html',

        employees=employees,

        search=search

    )


# =========================================================
# Normal Add Employee
# =========================================================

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


# =========================================================
# Edit Employee Page
# =========================================================

@app.route('/edit_employee/<int:id>')
def edit_employee(id):

    if 'user_id' not in session:

        return redirect('/login')

    employee = Employee.query.get_or_404(id)

    return render_template(

        'edit_employee.html',

        employee=employee

    )


# =========================================================
# Normal Update Employee
# =========================================================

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


# =========================================================
# Normal Delete Employee
# =========================================================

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


# =========================================================
# Create Database Tables
# =========================================================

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


# =========================================================
# Run Application
# =========================================================

if __name__ == '__main__':

    app.run(debug=True)