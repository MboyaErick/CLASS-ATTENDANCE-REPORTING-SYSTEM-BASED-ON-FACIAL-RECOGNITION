#----------------File and Data Handling--------------
import os #Provides a way to interact with the operating system.
import io #for handling I/O services
import csv #For reading from and writing to CSV files
#------------
import cv2 #openCv for face detection
import ssl#Used to create a secure, encrypted connection to the SMTP server
from flask import session, flash#Used to send temporary, one-time messages to the user, often to confirm an action or show an error
#session:It's used for keeping users logged in and storing user preferences
from werkzeug.security import check_password_hash #is a comprehensive  Web Server Gateway Interface utility library for Python.
#compares the plain password entered by a user and the hashed password in the database
import secrets #Used for generating cryptographically strong random numbers
import smtplib #The standard Python library for communicating with an SMTP server to send emails
from email.mime.text import MIMEText #MIMEText: A class used to create the body of an email message
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for #Used to generate HTML responses by combining HTML templates with Python data
#request: An object that contains all the data sent by the client's browser
#redirect: Used to send the user's browser to a different URL
#url_for: A function that generates a URL for a given Flask view function.it updates automatically for any route changes
from flask_sqlalchemy import SQLAlchemy#An Object-Relational Mapper (ORM). It allows you to interact with your database 
from flask import send_file
#Sends a file (like a PDF or image) from the server's filesystem back to the user's browser for download or display.
from reportlab.pdfgen import canvas
from flask import make_response
from functools import wraps#This imports the wraps function from Python's functools module, a library of tools for working with functions
import logging #Used to record messages about what the application is doing like error messages
logging.basicConfig(level=logging.DEBUG)#line sets the logging level to show all debug messages 



from flask import (
    Flask, render_template, request, redirect, url_for,
    send_file, session, flash
)
from flask_sqlalchemy import SQLAlchemy
from reportlab.pdfgen import canvas
from werkzeug.security import generate_password_hash, check_password_hash

# ─────────────── Flask & MySQL Configuration ───────────────
app = Flask(__name__)#special variable that tells Flask the name of the current module i.e app.py
app.secret_key = os.environ.get('FLASK_SECRET', 'replace_this_with_a_real_secret')#The secret_key is used to cryptographically sign the cookies that Flask uses for the session object
app.jinja_env.auto_reload = True #enable automatic reloading of Jinja2 HTML templates
app.config['TEMPLATES_AUTO_RELOAD'] = True#TEMPLATES_AUTO_RELOAD is key inside app config dictionary
# change your HTML template files (.html),"durinf debugging"
#save them, and just refresh your browser to see the changes without needing to restart the Flask server
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root@localhost/facial_attendance'#pymsql is the driver package that communicates with the database
#app.config is a configuration dictionary...store all sorts of settings that control how your app behaves.
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False#This disables a feature in SQLAlchemy that tracks changes to objects it saves on memory
db = SQLAlchemy(app)#This line creates the db object by initializing the SQLAlchemy class with your Flask app instance.

# Email Configuration
app.config['MAIL_SERVER'] = os.environ.get('MAIL_SERVER')#environment variable
app.config['MAIL_PORT'] = os.environ.get('MAIL_PORT')
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME') # Read from env var
app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD') # Read from env var
app.config['MAIL_DEFAULT_SENDER'] = os.environ.get('MAIL_USERNAME') # Use the same email

# ─────────────── Models ───────────────
student_unit = db.Table('student_unit',#student_unit =: This is a variable assignment. 
    #We are creating a Python variable named student_unit to represent our database table.
    db.Column('student_id', db.String(10), db.ForeignKey('students.id'), primary_key=True),
    db.Column('unit_id', db.Integer, db.ForeignKey('units.id'), primary_key=True)
    #db.Table(: This is a class constructor. 
    # We are calling the Table class provided by Flask-SQLAlchemy (db) to create a new table object.
    #  The parentheses () are used to call the function/constructor and pass arguments to it
    #Everything indented under db.Table(... is part of the arguments being passed to it
    #db.Column(: Another constructor, this time for defining a column in the table
    #primary_key=True: It tells SQLAlchemy that this column is part of the primary key for this table
)

lecturer_units = db.Table('lecturer_units',#b.Table: This is a function from SQLAlchemy used to define a database table without creating a corresponding model class. 
    db.Column('lecturer_id', db.String(10), db.ForeignKey('lecturers.staff_id'), primary_key=True),
    db.Column('unit_id', db.Integer, db.ForeignKey('units.id'), primary_key=True)
)

lecturer_course = db.Table('lecturer_course',
    db.Column('lecturer_id', db.String(10), db.ForeignKey('lecturers.staff_id'), primary_key=True),
    db.Column('course_id', db.Integer, db.ForeignKey('courses.id'), primary_key=True)
)

class Admin(db.Model):#This defines a new Python class named Admin
    #The Admin class inherits all the capabilities of SQLAlchemy's Model class.
    __tablename__ = 'admins'
    id = db.Column(db.Integer, primary_key=True)# Creates a class attribute named id
    #db.Column(: The function that defines a database column.
    #dB.Integer(:The data type of the column
    #primary_key=True:marks this column as the primary key
    email = db.Column(db.String(150), unique=True, nullable=False)
    #unique=True: This ensures that no two rows in the admins table can have the same email address.
    #nullable=Falase:can not be false
    full_name = db.Column(db.String(100), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    must_change_password = db.Column(db.Boolean, default=True)
    created_on = db.Column(db.DateTime, default=datetime.utcnow)
    reset_token = db.Column(db.String(100))
    reset_token_expiry = db.Column(db.DateTime)

class Course(db.Model):
    __tablename__ = 'courses'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    created_on = db.Column(db.DateTime, default=datetime.utcnow)
    units = db.relationship('Unit', backref='course', cascade='all, delete-orphan')
    #db.relationship(): This does not create a database column. 
    # It creates a high-level Python property that allows you to navigate between related objects.
    #backref='course' It adds a course property to every Unit object.
    #cascade='all, delete-orphan':  defines the behavior when a parent object is deleted

class Lecturer(db.Model):
    __tablename__ = 'lecturers'
    staff_id = db.Column(db.String(10), primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=True)
    full_name = db.Column(db.String(100), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    must_change_password = db.Column(db.Boolean, default=True)
    registered_on = db.Column(db.DateTime, default=datetime.utcnow)
    courses = db.relationship('Course', secondary=lecturer_course, backref='lecturers')
    units = db.relationship('Unit', secondary=lecturer_units, backref='lecturers')
    reset_token = db.Column(db.String(100))
    reset_token_expiry = db.Column(db.DateTime)

class Student(db.Model):
    __tablename__ = 'students'
    id = db.Column(db.String(10), primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=True)
    username = db.Column(db.String(10), unique=True, nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    must_change_password = db.Column(db.Boolean, default=True)
    registered_on = db.Column(db.DateTime, default=datetime.utcnow)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'))
    course = db.relationship('Course', backref='students')#Many-to-One Relationship
    units = db.relationship('Unit', secondary=student_unit, backref='students')#Many-to-Many Relationship
    reset_token = db.Column(db.String(100))
    reset_token_expiry = db.Column(db.DateTime)

class Unit(db.Model):
    __tablename__ = 'units'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    created_on = db.Column(db.DateTime, default=datetime.utcnow)
    day_of_week = db.Column(db.String(10))
    time_slot = db.Column(db.String(20))

class Attendance(db.Model):
    __tablename__ = 'attendance'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(10), db.ForeignKey('students.id'), nullable=False)
    unit_id = db.Column(db.Integer, db.ForeignKey('units.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    student = db.relationship('Student', backref='attendances')
    unit = db.relationship('Unit', backref='attendances')

class AdminAttendance(db.Model):
    __tablename__ = 'admin_attendance'
    id = db.Column(db.Integer, primary_key=True)
    unit_id = db.Column(db.Integer, db.ForeignKey('units.id'), nullable=False)
    student_id = db.Column(db.String(10), db.ForeignKey('students.id'), nullable=False)
    time = db.Column(db.String(10))  # e.g., '14:05'
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    unit = db.relationship('Unit')
    student = db.relationship('Student')

class ActiveSession(db.Model):
    __tablename__ = 'active_sessions'
    id = db.Column(db.Integer, primary_key=True)
    unit_id = db.Column(db.Integer, db.ForeignKey('units.id'), unique=True)
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    unit = db.relationship('Unit', backref=db.backref('active_session', uselist=False))


class SystemSettings(db.Model):
    __tablename__ = 'system_settings'
    id = db.Column(db.Integer, primary_key=True)
    registration_open = db.Column(db.Boolean, default=False)

# ─────────────── Helpers ───────────────reusable blocks of code that handle specific tasks like sending emails and capturing images.
def student_name_map():#This function creates a Python dictionary that maps a student's ID to their full name. 
    return {s.id: s.full_name for s in Student.query.all()}

def send_welcome_email(recipient_email, recipient_name, role, temp_password=None):
    """
    Sends a welcome email with login instructions
    """
    SMTP_SERVER = os.environ.get('MAIL_SERVER')
    SMTP_PORT = os.environ.get('MAIL_PORT')
    SMTP_USERNAME = os.environ.get('SMTP_USERNAME')  
    SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD') 
    
    # Email content
    login_url = url_for('login', _external=True)#This Flask function generates the URL for the login route
    #_external true: show an absolute url for login instead of /login
    subject = f"Welcome to Facial Attendance System ({role.capitalize()})"
    
    body = f"""Dear {recipient_name},
    

Your {role} account has been successfully created in our Facial Recognition Attendance System.

Account Details:
- Username:your {role} ID
- Temporary Password: Your {role} ID

Please login using this link: {login_url}

For security reasons, you will be required to change your password on first login.

Best regards,
The Attendance System Team
"""

    # Create message
    msg = MIMEText(body)#Creates an email message object from the email.mime.text module, using the body text.
    msg['Subject'] = subject
    msg['From'] = SMTP_USERNAME
    msg['To'] = recipient_email

    try:
        # Send email
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.send_message(msg)
        print(f"Email sent to {recipient_email}")
        return True
    except Exception as e:
        print(f"Failed to send email to {recipient_email}: {str(e)}")
        return False
    #error handling
    
def send_password_reset_email(recipient_email, recipient_name, token, role):
    """
    Sends a password reset email with the reset link
    """
    SMTP_SERVER = os.environ.get('MAIL_SERVER')
    SMTP_PORT = os.environ.get('MAIL_PORT')
    SMTP_USERNAME = os.environ.get('SMTP_USERNAME')  
    SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD') 
    
    # Email content
    reset_url = url_for('reset_password', token=token, _external=True)
    subject = "Password Reset Request - Facial Attendance System"
    
    body = f"""Dear {recipient_name},

You have requested to reset your password for the {role.capitalize()} account in our Facial Recognition Attendance System.

Please click the following link to reset your password:
{reset_url}

This link will expire in 1 hour for security reasons.

If you did not request this password reset, please ignore this email.

Best regards,
The Attendance System Team
"""

    # Create message
    msg = MIMEText(body)
    msg['Subject'] = subject
    msg['From'] = SMTP_USERNAME
    msg['To'] = recipient_email

    try:
        # Send email
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.send_message(msg)
        print(f"Password reset email sent to {recipient_email}")
        return True
    except Exception as e:
        print(f"Failed to send password reset email to {recipient_email}: {str(e)}")
        return False
    
def capture_student_photos(student_id, num_samples=20):#It needs the student_id to create a folder with that name
    #num_samples=20:  it will try to capture 20 images by default,
    face_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')# loads a pre-trained Haar Cascade classifier from OpenCV
    #
    cam = cv2.VideoCapture(0)

    dataset_path = os.path.join('dataset', student_id)# It will create a cross platform path like dataset/"student_id"
    os.makedirs(dataset_path, exist_ok=True)#creates the directory # exist_ok=True: prevents an error if the directory already exists.

    count = 0
    while count < num_samples:
        ret, frame = cam.read()#loop until 20 images are captured
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)#Converts the image from color  to grayscale.
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.3, minNeighbors=5)

        for (x, y, w, h) in faces:#Loops over each detected face
            count += 1
            face_img = gray[y:y+h, x:x+w]#This extracts just the region of the image containing the face
            cv2.imwrite(os.path.join(dataset_path, f"{count}.jpg"), face_img)#Saves the cropped face image to a file in the student's folder

            cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)
            cv2.putText(frame, f"{count}/{num_samples}", (x, y-10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)

        cv2.imshow('Capturing Student Face – Press Q to Quit', frame)#Displays the current video frame in a window, with the face rectangles drawn on it
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cam.release()
    cv2.destroyAllWindows()

# ─────────────── Authentication helpers ───────────────

def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session or 'role' not in session:
                flash("Please log in to access this page.", "warning")
                return redirect(url_for('login'))
            if role and session.get('role') != role:
                flash("You don't have permission to access this page.", "danger")
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def login_user(role, user_id):
    session.clear()
    session['role'] = role
    session['user_id'] = user_id

def logout_user():
    session.clear()

def current_user():
    role = session.get('role')
    uid = session.get('user_id')
    if not role or not uid:
        return None
    if role == 'admin':
        return Admin.query.get(uid)
    if role == 'lecturer':
        return Lecturer.query.get(uid)
    if role == 'student':
        return Student.query.get(uid)
    return None

# ─────────────── Routes ───────────────
@app.route('/')
def index():
    # Always show the login option, regardless of session
    return render_template('index.html')

@app.route('/logout')
def logout():
    logout_user()
    session.clear()#It wipes all data stored in the user's session cookie, effectively logging them out.
    flash('You have been logged out', 'info')
    return redirect(url_for('login'))  # Always redirect to login page

# Password Recovery Routes#route is a method
@app.route('/forgot-password', methods=['GET', 'POST'])#post sending data to the server
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        role = request.form.get('role')
        
        user = None
        if role == 'admin':
            user = Admin.query.filter_by(email=email).first()
        elif role == 'lecturer':
            user = Lecturer.query.filter_by(email=email).first()
        elif role == 'student':
            user = Student.query.filter_by(email=email).first()
        
        if user:
            # Generate token (valid for 1 hour)
            token = secrets.token_urlsafe(32)
            user.reset_token = token
            user.reset_token_expiry = datetime.utcnow() + timedelta(hours=1)
            db.session.commit()
            
            # Send email with reset link
            if send_password_reset_email(email, user.full_name, token, role):
                flash('Password reset link has been sent to your email', 'info')
            else:
                flash('Failed to send email. Please try again later.', 'danger')
            
            return redirect(url_for('login'))
        
        flash('No account found with that email address', 'danger')
    
    return render_template('forgot_password.html')

@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    # Find user with valid token
    user = None
    user_types = [Admin, Lecturer, Student]
    
    for user_type in user_types:
        user = user_type.query.filter_by(reset_token=token).first()
        if user:
            break
    
    if not user or user.reset_token_expiry < datetime.utcnow():
        flash('Invalid or expired token', 'danger')
        return redirect(url_for('forgot_password'))
    
    if request.method == 'POST':
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        if new_password != confirm_password:
            flash('Passwords do not match', 'danger')
            return redirect(request.url)
        
        # Validate password length
        if len(new_password) < 8:
            flash('Password must be at least 8 characters', 'danger')
            return redirect(request.url)
        
        # Update password
        user.password_hash = generate_password_hash(new_password)
        user.reset_token = None
        user.reset_token_expiry = None
        user.must_change_password = False
        db.session.commit()
        
        flash('Password updated successfully. Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('reset_password.html', token=token)

@app.route('/change-password', methods=['GET', 'POST'])
def change_password():
    user = current_user()
    if not user:
        flash("You must be logged in to change password", "warning")
        return redirect(url_for('login'))

    if request.method == 'POST':
        old_password = request.form.get('old_password', '').strip()
        new_password = request.form.get('new_password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()

        # Validate all fields are present
        if not all([old_password, new_password, confirm_password]):
            flash('All fields are required', 'danger')
            return redirect(url_for('change_password'))

        # Validate old password
        if not check_password_hash(user.password_hash, old_password):
            flash('Current password is incorrect', 'danger')
            return redirect(url_for('change_password'))

        # Validate new password
        if len(new_password) < 8:
            flash('Password must be at least 8 characters', 'danger')
            return redirect(url_for('change_password'))

        if new_password != confirm_password:
            flash('New passwords do not match', 'danger')
            return redirect(url_for('change_password'))

        try:
            # Ensure new_password is not empty or None
            if new_password:
                user.password_hash = generate_password_hash(new_password)
                user.must_change_password = False
                db.session.commit()
                flash('Password updated successfully!', 'success')
                
                # Redirect based on role
                role = session.get('role')
                if role == 'admin':
                    return redirect(url_for('admin'))
                elif role == 'lecturer':
                    return redirect(url_for('lecturer'))
                return redirect(url_for('student'))
            else:
                flash('Invalid password', 'danger')
        except Exception as e:
            db.session.rollback()
            flash('Error updating password. Please try again.', 'danger')
            app.logger.error(f"Password change error: {str(e)}")
        
        return redirect(url_for('change_password'))

    return render_template('change_password.html')
# ---------- Admin pages ----------




@app.route('/admin')
@login_required(role='admin')
def admin():
    admin_user = Admin.query.get_or_404(session['user_id'])
    student_count = Student.query.count()
    lecturer_count = Lecturer.query.count()
    settings = SystemSettings.query.first()
    
    if not settings:
        settings = SystemSettings(registration_open=False)
        db.session.add(settings)
        db.session.commit()

    return render_template(
        'admin.html',
        admin=admin_user,
        student_count=student_count,
        lecturer_count=lecturer_count,
        registration_open=settings.registration_open
    )

@app.route('/admin/toggle-registration', methods=['POST'])
def toggle_registration():
    if 'user_id' not in session or session.get('role') != 'admin':
        flash("Unauthorized action.", "danger")
        return redirect(url_for('unified_login'))

    settings = SystemSettings.query.first()
    if settings:
        settings.registration_open = not settings.registration_open
    else:
        settings = SystemSettings(registration_open=True)
        db.session.add(settings)
    db.session.commit()

    flash(
        f"Registration period is now {'OPEN' if settings.registration_open else 'CLOSED'}.",
        "success"
    )
    return redirect(url_for('admin'))

@app.route('/admin/users')
def admin_users():
    return render_template('admin_users.html')

# Create student route , accepts email and sends welcome email 
@app.route('/admin/students', methods=['GET', 'POST'])
def admin_students():
    if request.method == 'POST':
        student_id = request.form['student_id']
        full_name = request.form['full_name']
        email = request.form.get('email')
        course_id = request.form['course_id']

        # Create student
        password_hash = generate_password_hash(student_id)  # Temp password = ID
        student = Student(
            id=student_id,
            email=email,
            username=student_id,
            full_name=full_name,
            password_hash=password_hash,
            must_change_password=True,
            course_id=course_id
        )
        
        try:
            db.session.add(student)
            db.session.commit()
            
            # Send welcome email if email provided
            if email:
                if send_welcome_email(email, full_name, 'student'):
                    flash('Student created and email sent', 'success')
                else:
                    flash('Student created but email failed to send', 'warning')
            else:
                flash('Student created (no email provided)', 'info')
                
            return redirect(url_for('admin_students'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating student: {str(e)}', 'danger')
    
    students = Student.query.all()
    courses = Course.query.all()
    return render_template('admin_student.html', students=students, courses=courses)

@app.route('/admin/delete-student/<string:student_id>', methods=['POST'])
def delete_student(student_id):
    try:#try is used for error handling
        student = Student.query.get_or_404(student_id)
        
        # First delete all attendance records for this student
        Attendance.query.filter_by(student_id=student_id).delete()
        AdminAttendance.query.filter_by(student_id=student_id).delete()
        
        # Remove student from all units (many-to-many relationship)
        student.units = []
        
        # Now delete the student
        db.session.delete(student)
        db.session.commit()
        
        flash(f'Student {student_id} deleted successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting student: {str(e)}', 'danger')
    
    return redirect(url_for('admin_students'))
#form is a property
@app.route('/admin/students/<string:student_id>/units', methods=['GET', 'POST'])
def assign_units_to_student(student_id):
    student = Student.query.get_or_404(student_id)
    if request.method == 'POST':
        selected_unit_ids = request.form.getlist('unit_ids')
        student.units = []
        for uid in selected_unit_ids:
            unit = Unit.query.get(int(uid))
            if unit and unit.course_id == student.course_id:
                student.units.append(unit)
        db.session.commit()
        flash('Units updated', 'success')
        return redirect(url_for('admin_students'))

    units = Unit.query.filter_by(course_id=student.course_id).all()
    return render_template('assign_units.html', student=student, units=units)

@app.route('/capture-images/<student_id>')
def capture_images(student_id):
    # existing capture route (keeps working)
    face_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')
    cam = cv2.VideoCapture(0)
    count = 0
    student_folder = os.path.join('dataset', str(student_id))
    os.makedirs(student_folder, exist_ok=True)

    while True:
        ret, frame = cam.read()
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5)

        for (x, y, w, h) in faces:
            count += 1
            face_img = gray[y:y + h, x:x + w]
            filename = os.path.join(student_folder, f"{student_id}_{count}.jpg")
            cv2.imwrite(filename, face_img)
            cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 0, 0), 2)

        cv2.imshow("Capturing Images – press Q to stop", frame)
        if cv2.waitKey(1) & 0xFF == ord('q') or count >= 20:
            break

    cam.release()
    cv2.destroyAllWindows()
    return f"✅ {count} images captured for student {student_id}"

# Lecturer creation with email + welcome
@app.route('/admin/lecturers', methods=['GET', 'POST'])
def admin_lecturers():
    if request.method == 'POST':
        staff_id = request.form['staff_id']
        full_name = request.form['full_name']
        email = request.form.get('email')
        course_ids = request.form.getlist('course_ids')
        unit_ids = request.form.getlist('unit_ids')

        # Create lecturer
        password_hash = generate_password_hash(staff_id)  # Temp password = staff ID
        lecturer = Lecturer(
            staff_id=staff_id,
            email=email,
            full_name=full_name,
            password_hash=password_hash,
            must_change_password=True
        )

        try:
            db.session.add(lecturer)
            
            # Add courses and units
            for cid in course_ids:
                course = Course.query.get(int(cid))
                if course:
                    lecturer.courses.append(course)
            
            for uid in unit_ids:
                unit = Unit.query.get(int(uid))
                if unit:
                    lecturer.units.append(unit)
            
            db.session.commit()
            
            # Send welcome email if email provided
            if email:
                if send_welcome_email(email, full_name, 'lecturer'):
                    flash('Lecturer created and email sent', 'success')
                else:
                    flash('Lecturer created but email failed to send', 'warning')
            else:
                flash('Lecturer created (no email provided)', 'info')
                
            return redirect(url_for('admin_lecturers'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating lecturer: {str(e)}', 'danger')
    
    lecturers = Lecturer.query.all()
    courses = Course.query.all()
    units = Unit.query.all()
    return render_template('admin_lecturer.html', lecturers=lecturers, courses=courses, units=units)

@app.route('/admin/edit-lecturer-units/<staff_id>', methods=['POST'])
def edit_lecturer_units(staff_id):
    lecturer = Lecturer.query.get_or_404(staff_id)
    selected_unit_ids = list(map(int, request.form.getlist('unit_ids')))

    valid_unit_ids = []
    for course in lecturer.courses:
        valid_unit_ids += [unit.id for unit in course.units]

    new_units = [Unit.query.get(uid) for uid in selected_unit_ids if uid in valid_unit_ids]

    if not new_units:
        flash("Lecturer must teach at least one unit.", "danger")
        return redirect(url_for('admin_lecturers'))

    lecturer.units = new_units
    db.session.commit()
    flash("Lecturer units updated.", "success")
    return redirect(url_for('admin_lecturers'))

@app.route('/admin/edit-lecturer-courses/<staff_id>', methods=['POST'])
def edit_lecturer_courses(staff_id):
    lecturer = Lecturer.query.get_or_404(staff_id)
    selected_courses = request.form.getlist('course_ids')

    if not selected_courses:
        flash("Lecturer must be assigned to at least one course.", "danger")
        return redirect(url_for('admin_lecturers'))

    lecturer.courses = []
    for cid in selected_courses:
        course = Course.query.get(int(cid))
        if course:
            lecturer.courses.append(course)

    db.session.commit()
    flash("Lecturer courses updated.", "success")
    return redirect(url_for('admin_lecturers'))

@app.route('/admin/delete-lecturer/<staff_id>', methods=['POST'])
def delete_lecturer(staff_id):
    lecturer = Lecturer.query.get_or_404(staff_id)
    db.session.delete(lecturer)
    db.session.commit()
    flash('Lecturer deleted', 'info')
    return redirect(url_for('admin_lecturers'))



# Courses / Units management 
@app.route('/admin/courses')
def admin_courses():
    courses = Course.query.all()
    return render_template('add_course.html', courses=courses)

@app.route('/admin/add_course', methods=['POST'])
def add_course():
    name = request.form['course_name']
    if name:
        db.session.add(Course(name=name))
        db.session.commit()
        flash('Course added', 'success')
    return redirect(url_for('admin_courses'))

@app.route('/admin/delete-course/<int:course_id>')
def delete_course(course_id):
    course = Course.query.get_or_404(course_id)
    db.session.delete(course)
    db.session.commit()
    flash('Course deleted', 'info')
    return redirect(url_for('admin_courses'))

@app.route('/admin/add-unit/<int:course_id>', methods=['POST'])
def add_unit(course_id):
    name = request.form['unit_name']
    day = request.form['day_of_week']
    time_slot = request.form['time_slot']

    conflict = Unit.query.filter_by(course_id=course_id, day_of_week=day, time_slot=time_slot).first()
    if conflict:
        flash("Conflict: Another unit is scheduled for this time.", "danger")
        return redirect(url_for('admin_courses'))

    if name:
        db.session.add(Unit(name=name, course_id=course_id, day_of_week=day, time_slot=time_slot))
        db.session.commit()
        flash("Unit added", "success")

    return redirect(url_for('admin_courses'))

@app.route('/admin/delete-unit/<int:unit_id>')
def delete_unit(unit_id):
    unit = Unit.query.get_or_404(unit_id)
    db.session.delete(unit)
    db.session.commit()
    flash('Unit deleted', 'info')
    return redirect(url_for('admin_courses'))

# Reports (admin)
@app.route('/admin/reports')
def admin_reports():
    attendance_records = AdminAttendance.query.order_by(AdminAttendance.unit_id, AdminAttendance.timestamp).all()
    attendance_data = {}
    for record in attendance_records:
        attendance_data.setdefault(record.unit_id, []).append(record)
    return render_template('admin_reports.html', attendance_data=attendance_data)

@app.route('/admin/download-pdf/<int:unit_id>')#<int:unit_id> part is a dynamic converter. It captures a part of the URL, converts it to an integer, and passes it as the unit_id argument to the function
def download_admin_attendance_pdf(unit_id):
    from io import BytesIO#This is a crucial class. It creates an in-memory bytes buffer that behaves like a file
    unit = Unit.query.get_or_404(unit_id)
    records = AdminAttendance.query.filter_by(unit_id=unit_id).order_by(AdminAttendance.timestamp).all()#Gets only the attendance records for the specific unit we're interested in.
    #.all(): Executes the query and returns all results as a list.
    buffer = BytesIO()#Creates the in-memory buffer we'll write the PDF to
    p = canvas.Canvas(buffer)# Creates a ReportLab Canvas object, which is your drawing surface for the PDF.
    p.setFont("Helvetica", 12)

    p.drawString(200, 800, f"Attendance Report for {unit.name}")#core function for putting text on the PDF
    y = 770
    p.setFont("Helvetica", 10)

    p.drawString(50, y, "Student ID")
    p.drawString(200, y, "Full Name")
    p.drawString(400, y, "Time")
    y -= 20

    for r in records:#Loops through each attendance record fetched from the database
        if y < 50:#pagination check. If the current y position is too close to the bottom of the page (less than 50 points), it's time to create a new page.
            p.showPage()#finalizes the current page and starts a new, blank one
            y = 800#Resets the y coordinate to the top of the new page
        p.drawString(50, y, r.student.id)
        p.drawString(200, y, r.student.full_name)
        p.drawString(400, y, r.time)
        y -= 20

    p.save()#Finalizes the PDF document and writes the complete data to the buffer
    buffer.seek(0)#rewinds the cursor to the beginning of the buffer so that send_file can read all the data from the start

    return send_file(buffer, mimetype='application/pdf',#It takes the in-memory buffer and sends it to the user's browser with the correct headers to trigger a download
                     download_name=f'{unit.name}_attendance.pdf',
                     as_attachment=True)

# ---------- Lecturer side ----------
@app.route('/lecturer')
@login_required(role='lecturer')
def lecturer():
    lecturer = Lecturer.query.get_or_404(session['user_id'])
    return render_template('lecturer.html', lecturer=lecturer)

@app.route('/lecturer/records')
def lecturer_records():
    staff_id = session.get('user_id') if session.get('role') == 'lecturer' else None
    lecturer = Lecturer.query.get(staff_id) if staff_id else Lecturer.query.first()
    attendance_data = {}
    if lecturer:
        for unit in lecturer.units:
            records = Attendance.query.filter_by(unit_id=unit.id).order_by(Attendance.timestamp.desc()).all()
            formatted = [
                {
                    'date': r.timestamp.strftime('%Y-%m-%d'),
                    'time': r.timestamp.strftime('%H:%M'),
                    'student_id': r.student.id,
                    'full_name': r.student.full_name
                }
                for r in records
            ]
            attendance_data[unit.id] = formatted

    return render_template('lecturer_records.html',
                           lecturer=lecturer,
                           attendance_data=attendance_data)

@app.route('/lecturer/download-attendance/<int:unit_id>')
def download_attendance(unit_id):
    unit = Unit.query.get_or_404(unit_id)
    records = Attendance.query.filter_by(unit_id=unit_id).order_by(Attendance.timestamp.desc()).all()
    #Gets all attendance records for the specified unit
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Student ID', 'Full Name', 'Date', 'Time'])

    for record in records:
        student = Student.query.get(record.student_id)
        name = student.full_name if student else 'Unknown'
        date = record.timestamp.strftime('%Y-%m-%d')
        time = record.timestamp.strftime('%H:%M:%S')
        writer.writerow([record.student_id, name, date, time])

    output.seek(0)
    filename = f"attendance_unit_{unit_id}.csv"
    return send_file(io.BytesIO(output.getvalue().encode('utf-8')),
                     mimetype='text/csv',
                     as_attachment=True,
                     download_name=filename)

@app.route('/lecturer/forward-attendance/<int:unit_id>', methods=['POST'])
def forward_attendance(unit_id):
    # Get the current lecturer
    lecturer = Lecturer.query.get_or_404(session['user_id'])
    
    # Check if the lecturer teaches this unit
    if not any(unit.id == unit_id for unit in lecturer.units):
        flash("You don't have permission to forward attendance for this unit.", "danger")
        return redirect(url_for('lecturer_records'))
    
    # Get today's date for the filename - FIXED: use datetime.now() instead of datetime.datetime.now()
    date_str = datetime.now().strftime('%Y-%m-%d')
    file_path = f'attendance/attendance_{unit_id}_{date_str}.csv'
    
    # Check if file exists
    if not os.path.exists(file_path):
        flash("Attendance file not found for today.", "danger")
        return redirect(url_for('lecturer_records'))
    
    try:
        # Read and process the CSV file
        with open(file_path, 'r') as f:
            reader = csv.DictReader(f)
            
            # Handle different possible column names in CSV
            attendance_records = []
            for row in reader:
                # Try different possible column names
                student_id = (row.get('StudentID') or 
                             row.get('Student Id') or 
                             row.get('student_id') or 
                             row.get('StudentID'))
                
                time_str = (row.get('Time') or 
                           row.get('timestamp') or 
                           row.get('Time'))
                
                if student_id and time_str:
                    # Check if student exists
                    student = Student.query.get(student_id)
                    if student:
                        # Create attendance record
                        record = AdminAttendance(
                            unit_id=unit_id,
                            student_id=student_id,
                            time=time_str,
                            timestamp=datetime.now()  # FIXED: use datetime.now()
                        )
                        db.session.add(record)
                        attendance_records.append(f"{student_id} - {student.full_name}")
            
            if attendance_records:
                db.session.commit()
                flash(f"✅ Attendance forwarded for {len(attendance_records)} students: {', '.join(attendance_records)}", "success")
            else:
                flash("No valid attendance records found to forward.", "warning")
                
    except Exception as e:
        db.session.rollback()
        flash(f"Error forwarding attendance: {str(e)}", "danger")
    
    return redirect(url_for('lecturer_records'))


@app.route('/lecturer/sessions')
def lecturer_sessions():
    staff_id = session.get('user_id') if session.get('role') == 'lecturer' else "1002"
    lecturer = Lecturer.query.get_or_404(staff_id)
    return render_template('lecturer_sessions.html', lecturer=lecturer)

@app.route('/lecturer/start-session/<int:unit_id>', methods=['POST'])
def start_session(unit_id):
    unit = Unit.query.get_or_404(unit_id)
    if unit.active_session:
        flash("Session already active for this unit.", "warning")
        return redirect(url_for('lecturer_sessions'))

    session_rec = ActiveSession(unit_id=unit_id)
    db.session.add(session_rec)
    db.session.commit()

    # Start recognition loop (blocking) — keeps your previous behavior
    face_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.read('trainer/trainer.yml')

    cam = cv2.VideoCapture(0)
    font = cv2.FONT_HERSHEY_SIMPLEX
    detected_ids = set()

    while True:
        ret, frame = cam.read()
        if not ret:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5)
        for (x, y, w, h) in faces:
            face_id, conf = recognizer.predict(gray[y:y+h, x:x+w])
            if conf < 80:
                detected_ids.add(str(face_id))
                label_txt = f"ID {face_id} ({round(100-conf)}%)"
                color = (0, 255, 0)
            else:
                label_txt = "Unknown"
                color = (0, 0, 255)
            cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
            cv2.putText(frame, label_txt, (x, y-10), font, 0.8, color, 2)

        cv2.imshow("Recognition – press Q to quit", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cam.release()
    cv2.destroyAllWindows()

    # Save CSV and DB attendance
    os.makedirs('attendance', exist_ok=True)
    date_str = datetime.now().strftime('%Y-%m-%d')
    with open(f'attendance/attendance_{unit_id}_{date_str}.csv', 'a') as f:
        if f.tell() == 0:
            f.write('StudentID,Time\n')
        time_str = datetime.now().strftime('%H:%M:%S')
        for sid in detected_ids:
            f.write(f'{sid},{time_str}\n')
            student = Student.query.get(sid)
            if student:
                attendance = Attendance(student_id=sid, unit_id=unit_id)
                db.session.add(attendance)

    db.session.commit()
    flash(f"Session completed — {len(detected_ids)} faces recorded.", "success")
    return redirect(url_for('lecturer_sessions'))

@app.route('/lecturer/stop-session/<int:unit_id>', methods=['POST'])
def stop_session(unit_id):
    session_obj = ActiveSession.query.filter_by(unit_id=unit_id).first()
    if session_obj:
        db.session.delete(session_obj)
        db.session.commit()
        flash("Session stopped", "info")
    return redirect(url_for('lecturer_sessions'))

@app.route('/lecturer/units')
def lecturer_units():
    staff_id = session.get('user_id') if session.get('role') == 'lecturer' else "1002"
    lecturer = Lecturer.query.get_or_404(staff_id)
    return render_template('lecturer_units.html', lecturer=lecturer)

# ---------- Student pages ----------
@app.route('/student')
@login_required(role='student')
def student():
    student = Student.query.get_or_404(session['user_id'])
    return render_template('student.html', student=student)

@app.route('/student/attendance')
def student_attendance():
    student_id = session.get('user_id') if session.get('role') == 'student' else "10404"
    student = Student.query.get_or_404(student_id)

    attendance_data = {}
    for unit in student.units:
        records = Attendance.query.filter_by(student_id=student.id, unit_id=unit.id).order_by(Attendance.timestamp.desc()).all()
        attendance_data[unit.id] = {
            'unit': unit,
            'records': records
        }

    return render_template('student_attendance.html', student=student, attendance_data=attendance_data)

@app.route('/student/attendance/download/<int:unit_id>')
def download_student_attendance_pdf(unit_id):
    student_id = session.get('user_id') if session.get('role') == 'student' else "10404"
    student = Student.query.get_or_404(student_id)
    unit = Unit.query.get_or_404(unit_id)
    records = Attendance.query.filter_by(student_id=student.id, unit_id=unit.id).order_by(Attendance.timestamp).all()

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer)
    p.setFont("Helvetica", 12)
    p.drawString(100, 800, f"Attendance Report for {student.full_name} - {unit.name}")
    y = 770
    for r in records:
        line = f"{r.timestamp.strftime('%Y-%m-%d')} at {r.timestamp.strftime('%H:%M:%S')}"
        p.drawString(100, y, line)
        y -= 20
        if y < 50:
            p.showPage()
            y = 800
    p.save()
    buffer.seek(0)
    filename = f"{student.username}_{unit.name}_attendance.pdf"
    return send_file(buffer, as_attachment=True, download_name=filename, mimetype='application/pdf')

@app.route('/student/register', methods=['GET', 'POST'])
def student_register():
    if 'user_id' not in session or session.get('role') != 'student':
        flash("Please log in as a student to access this page.", "warning")
        return redirect(url_for('unified_login'))

    student_id = session['user_id']
    student = Student.query.get_or_404(student_id)

    # Fetch registration status from SystemSettings
    settings = SystemSettings.query.first()
    registration_open = settings.registration_open if settings else False

    course_units = Unit.query.filter_by(course_id=student.course_id).all()

    if request.method == 'POST':
        if not registration_open:
            flash("⚠️ Registration period is closed. You cannot register units now.", "danger")
            return redirect(url_for('student_register'))

        selected_units = request.form.getlist('unit_ids')
        student.units = [Unit.query.get(int(uid)) for uid in selected_units]
        db.session.commit()
        flash("✅ Units registered successfully.", "success")
        return redirect(url_for('student_register'))

    return render_template(
        'student_register.html',
        student=student,
        registration_open=registration_open,
        course_units=course_units
    )


@app.route('/student/notifications')
def student_notifications():
    student_id = session.get('user_id') if session.get('role') == 'student' else "10404"
    student = Student.query.get_or_404(student_id)
    notifications = Attendance.query.filter_by(student_id=student.id).order_by(Attendance.timestamp.desc()).limit(10).all()
    return render_template('student_notifications.html',
                           student=student,
                           attendance_notifications=notifications)

@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        admin = Admin.query.filter_by(email=email).first()

        if admin and check_password_hash(admin.password_hash, password):
            session.clear()
            session["admin_id"] = admin.id
            session["role"] = "admin"
            flash("Welcome, Admin!", "success")
            return redirect(url_for("admin_dashboard"))

        flash("Invalid admin email or password", "error")
        return redirect(url_for("admin_login"))

    return render_template("admin_login.html")

@app.route('/login', methods=['GET', 'POST'])
def login():
    # If user is already logged in, log them out first
    if 'user_id' in session:
        logout_user()
    
    if request.method == 'POST':
        role = request.form.get('role')
        username = request.form.get('username')
        password = request.form.get('password')

        user = None
        if role == 'admin':
            user = Admin.query.filter_by(email=username).first()
        elif role == 'lecturer':
            user = Lecturer.query.filter_by(staff_id=username).first()
        elif role == 'student':
            user = Student.query.filter_by(id=username).first()
        else:
            flash("Please select a valid role", "danger")
            return redirect(url_for('login'))

        if user and check_password_hash(user.password_hash, password):
            login_user(role, user.id if role == 'admin' else (user.staff_id if role == 'lecturer' else user.id))
            
            if getattr(user, 'must_change_password', False):
                flash('Please change your password (first login).', 'info')
                return redirect(url_for('change_password'))
            
            # Redirect to appropriate dashboard
            if role == 'admin':
                return redirect(url_for('admin'))
            elif role == 'lecturer':
                return redirect(url_for('lecturer'))
            else:
                return redirect(url_for('student'))
        else:
            flash('Invalid credentials', 'danger')
    
    return render_template('login.html')

@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    pending = session.get('pending_otp')
    if not pending:
        flash("No OTP request found.", "warning")
        return redirect(url_for('login'))

    if request.method == 'POST':
        entered_otp = request.form.get('otp')
        if entered_otp == pending['otp']:
            # OTP matches → log in user
            role = pending['role']
            username = pending['username']

            if role == 'admin':
                user = Admin.query.filter_by(email=username).first()
                login_user('admin', user.id)
            elif role == 'lecturer':
                user = Lecturer.query.filter_by(staff_id=username).first()
                login_user('lecturer', user.staff_id)
            else:
                user = Student.query.filter_by(id=username).first()
                login_user('student', user.id)

            session.pop('pending_otp', None)

            # If must change password
            if getattr(user, 'must_change_password', False):
                flash('Please change your password (first login).', 'info')
                return redirect(url_for('change_password'))

            # Redirect to dashboard
            return redirect(url_for(role))

        else:
            flash("Invalid OTP. Try again.", "danger")

    return render_template('verify_otp.html')
# ---------- Enhanced Reporting Routes ----------

@app.route('/admin/attendance-summary')
@login_required(role='admin')
def attendance_summary():

    # Get date range from request or default to current month
    start_date = request.args.get('start_date', datetime.now().replace(day=1).strftime('%Y-%m-%d'))
    end_date = request.args.get('end_date', datetime.now().strftime('%Y-%m-%d'))
    
    # Convert to datetime objects
    start_dt = datetime.strptime(start_date, '%Y-%m-%d')
    end_dt = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)  # Include end date
    
    # Get all units and their attendance data
    units = Unit.query.all()
    unit_attendance = {}
    
    for unit in units:
        # Get total students enrolled in this unit
        total_students = len(unit.students)
        
        # Get attendance records for date range
        records = Attendance.query.filter(
            Attendance.unit_id == unit.id,
            Attendance.timestamp >= start_dt,
            Attendance.timestamp < end_dt
        ).all()
        
        # Count unique students who attended
        unique_attendees = len(set([r.student_id for r in records]))
        
        # Calculate attendance rate
        attendance_rate = (unique_attendees / total_students * 100) if total_students > 0 else 0
        
        unit_attendance[unit.id] = {
            'unit': unit,
            'total_students': total_students,
            'unique_attendees': unique_attendees,
            'attendance_rate': round(attendance_rate, 2),
            'total_records': len(records)
        }
    
    return render_template('attendance_summary.html', 
                         unit_attendance=unit_attendance,
                         start_date=start_date,
                         end_date=end_date)

@app.route('/admin/student-performance', endpoint='student_performance')
def student_performance():
    try:
        student_id = request.args.get('student_id')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        if student_id:
            # Check if student exists
            student = Student.query.filter_by(id=student_id).first()  # Changed from student_id to id
            if not student:
                return render_template('student_performance.html', 
                                    error="Student not found",
                                    start_date=start_date,
                                    end_date=end_date)
            
            # Get all attendance records for this student - use AdminAttendance instead
            query = Attendance.query.filter_by(student_id=student_id)
            
            if start_date:
                start_dt = datetime.strptime(start_date, '%Y-%m-%d')
                query = query.filter(Attendance.timestamp >= start_dt)
            if end_date:
                end_dt = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)
                query = query.filter(Attendance.timestamp < end_dt)
            
            records = query.all()
            
            # Group records by unit
            unit_data = {}
            for record in records:
                unit_id = record.unit_id
                if unit_id not in unit_data:
                    unit = Unit.query.get(unit_id)
                    unit_data[unit_id] = {
                        'unit_name': unit.name if unit else 'Unknown Unit',
                        'total_classes': 0,
                        'classes_attended': 0
                    }
                
                unit_data[unit_id]['total_classes'] += 1
                unit_data[unit_id]['classes_attended'] += 1  # Attendance implies attendance
            
            # Format the results
            formatted_data = []
            for unit_id, data in unit_data.items():
                attendance_rate = (data['classes_attended'] / data['total_classes'] * 100) if data['total_classes'] > 0 else 0
                
                formatted_data.append({
                    'unit_name': data['unit_name'],
                    'classes_attended': data['classes_attended'],
                    'total_classes': data['total_classes'],
                    'attendance_rate': round(attendance_rate, 2),
                    'average_score': 0  # Add score functionality if needed
                })
            
            return render_template('student_performance.html',
                                student_performance={
                                    'student_id': student_id,
                                    'student_name': f"{student.full_name}",
                                    'performance_data': formatted_data
                                },
                                start_date=start_date,
                                end_date=end_date)
        
        return render_template('student_performance.html',
                            start_date=start_date,
                            end_date=end_date)
    
    except Exception as e:
        print(f"Error in student_performance_report: {e}")
        return render_template('student_performance.html',
                            error=f"An error occurred: {str(e)}",
                            start_date=start_date,
                            end_date=end_date)


@app.route('/admin/unit-statistics')
@login_required(role='admin')
def unit_statistics():
    units = Unit.query.all()
    unit_stats = []
    
    for unit in units:
        # Get enrollment count
        enrollment = len(unit.students)
        
        # Get attendance records
        records = Attendance.query.filter_by(unit_id=unit.id).all()
        
        # Calculate average attendance
        unique_attendees = len(set([r.student_id for r in records]))
        attendance_rate = (unique_attendees / enrollment * 100) if enrollment > 0 else 0
        
        # Get time slot information
        time_slot = unit.time_slot
        day_of_week = unit.day_of_week
        
        unit_stats.append({
            'unit': unit,
            'enrollment': enrollment,
            'attendance_rate': round(attendance_rate, 2),
            'time_slot': time_slot,
            'day_of_week': day_of_week,
            'total_sessions': len(set([r.timestamp.date() for r in records]))
        })
    
    return render_template('unit_statistics.html', unit_stats=unit_stats)

@app.route('/admin/lecturer-performance')
@login_required(role='admin')
def lecturer_performance():
    lecturers = Lecturer.query.all()
    lecturer_data = []
    
    for lecturer in lecturers:
        lecturer_units = {}
        total_attendance_rate = 0
        unit_count = 0
        
        for unit in lecturer.units:
            # Get attendance data for this unit
            records = Attendance.query.filter_by(unit_id=unit.id).all()
            
            # Calculate metrics
            enrollment = len(unit.students)
            unique_attendees = len(set([r.student_id for r in records]))
            attendance_rate = (unique_attendees / enrollment * 100) if enrollment > 0 else 0
            
            lecturer_units[unit.name] = {
                'enrollment': enrollment,
                'attendance_rate': round(attendance_rate, 2),
                'total_sessions': len(set([r.timestamp.date() for r in records]))
            }
            
            total_attendance_rate += attendance_rate
            unit_count += 1
        
        # Calculate overall performance
        overall_rate = total_attendance_rate / unit_count if unit_count > 0 else 0
        
        lecturer_data.append({
            'lecturer': lecturer,
            'units': lecturer_units,
            'overall_performance': round(overall_rate, 2),
            'unit_count': unit_count
        })
    
    return render_template('lecturer_performance.html', lecturers=lecturer_data)

@app.route('/admin/system-usage')
@login_required(role='admin')
def system_usage():
    # This would require additional logging in your system
    # For now, we'll generate some basic stats
    
    # User counts
    student_count = Student.query.count()
    lecturer_count = Lecturer.query.count()
    admin_count = Admin.query.count()
    
    # Attendance records count
    attendance_count = Attendance.query.count()
    
    # Course and unit counts
    course_count = Course.query.count()
    unit_count = Unit.query.count()
    
    # Recent activity (last 7 days)
    week_ago = datetime.now() - timedelta(days=7)
    recent_attendance = Attendance.query.filter(
        Attendance.timestamp >= week_ago
    ).count()
    
    return render_template('system_usage.html',
                         student_count=student_count,
                         lecturer_count=lecturer_count,
                         admin_count=admin_count,
                         attendance_count=attendance_count,
                         course_count=course_count,
                         unit_count=unit_count,
                         recent_attendance=recent_attendance)

@app.route('/admin/export-report/<report_type>')
@login_required(role='admin')
def export_report(report_type):
    if report_type == 'attendance-summary':
        # Implementation for exporting attendance summary
        buffer = io.BytesIO()
        p = canvas.Canvas(buffer)
        p.setFont("Helvetica", 12)
        p.drawString(100, 800, "Attendance Summary Report")
        # Add more content based on your data
        p.save()
        buffer.seek(0)
        return send_file(buffer, as_attachment=True, 
                        download_name='attendance_summary.pdf', 
                        mimetype='application/pdf')
    
    # Add other export types here
    return redirect(url_for('admin_reports'))

# Face recognition general endpoint (keeps working)
@app.route('/recognize')
def recognize_faces():
    face_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.read('trainer/trainer.yml')

    cam = cv2.VideoCapture(0)
    font = cv2.FONT_HERSHEY_SIMPLEX
    detected_ids = set()

    while True:
        ret, frame = cam.read()
        if not ret:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5)
        for (x, y, w, h) in faces:
            face_id, conf = recognizer.predict(gray[y:y+h, x:x+w])
            if conf < 80:
                detected_ids.add(str(face_id))
                label_txt = f"ID {face_id} ({round(100-conf)}%)"
                color = (0, 255, 0)
            else:
                label_txt = "Unknown"
                color = (0, 0, 255)
            cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
            cv2.putText(frame, label_txt, (x, y-10), font, 0.8, color, 2)
        cv2.imshow("Recognition – press Q to quit", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cam.release()
    cv2.destroyAllWindows()

    now = datetime.now()
    date_str = now.strftime('%Y-%m-%d')
    time_str = now.strftime('%H:%M:%S')
    os.makedirs('attendance', exist_ok=True)
    with open(f'attendance/attendance_{date_str}.csv', 'a') as f:
        if f.tell() == 0:
            f.write('StudentID,Time\n')
        for sid in detected_ids:
            f.write(f'{sid},{time_str}\n')

    id_name = student_name_map()
    names = [id_name.get(sid, f'ID {sid}') for sid in detected_ids]
    msg = "✅ Attendance captured for: " + ', '.join(names) if names else "No faces recognised"
    return msg

  


# ─────────────── Start App ───────────────
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        if not Admin.query.filter_by(email="admin@example.com").first():
            hashed_pw = generate_password_hash("admin123")
            admin = Admin(
                email="admin@example.com",
                full_name="Default Admin",
                password_hash=hashed_pw
            )  # <-- Make sure this parenthesis is properly aligned
            db.session.add(admin)
            db.session.commit()
            print("✅ Default admin account created.")
    app.run(debug=True)
