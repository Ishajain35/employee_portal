from flask import (
    Flask,
    render_template,
    request,
    redirect,
    flash,
    session,
    make_response
)

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_

from urllib.parse import quote_plus


app = Flask(__name__)

app.secret_key = 'secret123'


# MySQL password
password = quote_plus('REMOVED_PASSWORD')


# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = (
    f'mysql+mysqlconnector://root:{password}@localhost/employee_portal'
)

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False


# Initialize database
db = SQLAlchemy(app)


# --------------------------------------------------
# User Model
# --------------------------------------------------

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


# --------------------------------------------------
# Employee Model
# --------------------------------------------------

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


# --------------------------------------------------
# Login
# --------------------------------------------------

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

    response = make_response(
        render_template('login.html')
    )

    # Prevent browser from caching login page
    response.headers['Cache-Control'] = (
        'no-cache, no-store, must-revalidate'
    )
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'

    return response


# --------------------------------------------------
# Logout
# --------------------------------------------------

@app.route('/logout')
def logout():

    # Clear login session
    session.clear()

    response = redirect('/login')

    # Prevent browser from showing old cached page
    response.headers['Cache-Control'] = (
        'no-cache, no-store, must-revalidate'
    )
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'

    return response


# --------------------------------------------------
# Home Page
# --------------------------------------------------

@app.route('/')
def home():

    # Check whether user is logged in
    if 'user_id' not in session:
        return redirect('/login')

    search = request.args.get('search', '')

    # Search employees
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

    response = make_response(
        render_template(
            'index.html',
            employees=employees,
            search=search
        )
    )

    # IMPORTANT:
    # Do not allow browser to cache employee page
    response.headers['Cache-Control'] = (
        'no-cache, no-store, must-revalidate'
    )
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'

    return response


# --------------------------------------------------
# Add Employee
# --------------------------------------------------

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


# --------------------------------------------------
# Edit Employee
# --------------------------------------------------

@app.route('/edit_employee/<int:id>')
def edit_employee(id):

    if 'user_id' not in session:
        return redirect('/login')

    employee = Employee.query.get_or_404(id)

    response = make_response(
        render_template(
            'edit_employee.html',
            employee=employee
        )
    )

    # Prevent browser caching
    response.headers['Cache-Control'] = (
        'no-cache, no-store, must-revalidate'
    )
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'

    return response


# --------------------------------------------------
# Update Employee
# --------------------------------------------------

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


# --------------------------------------------------
# Delete Employee
# --------------------------------------------------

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


# --------------------------------------------------
# Create Database Tables
# --------------------------------------------------

with app.app_context():

    db.create_all()

    # Create default admin user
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


# --------------------------------------------------
# Run Flask Application
# --------------------------------------------------

if __name__ == '__main__':

    app.run(debug=True)