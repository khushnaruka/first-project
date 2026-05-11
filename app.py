import os
import uuid
from flask import Flask, render_template, request, redirect, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_bcrypt import Bcrypt
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret123'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'

# Upload folder
UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Ensure folder exists
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

db = SQLAlchemy(app)
login_manager = LoginManager(app)
bcrypt = Bcrypt(app)

# ---------------- MODELS ----------------

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(200))
    role = db.Column(db.String(20))

class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100))
    description = db.Column(db.String(200))
    progress = db.Column(db.Integer)
    mentor = db.Column(db.String(100))
    filename = db.Column(db.String(200))
    user_id = db.Column(db.Integer)

# ---------------- LOGIN ----------------

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---------------- HOME ----------------

@app.route('/', methods=['GET', 'POST'])
def home():
    if request.method == 'POST':

        action = request.form.get('action')

        # LOGIN
        if action == 'login':
            username = request.form['username']
            password = request.form['password']
            role = request.form['role']

            # Admin login
            if role == 'admin' and username == 'admin' and password == 'admin123':
                user = User.query.filter_by(username='admin').first()
                if not user:
                    user = User(
                        username='admin',
                        password=bcrypt.generate_password_hash(password).decode('utf-8'),
                        role='admin'
                    )
                    db.session.add(user)
                    db.session.commit()

                login_user(user)
                return redirect('/dashboard')

            # Normal login
            user = User.query.filter_by(username=username).first()
            if user and bcrypt.check_password_hash(user.password, password) and user.role == role:
                login_user(user)
                return redirect('/dashboard')

            return "Invalid login"

        # REGISTER
        elif action == 'register':
            username = request.form['username']
            password = request.form['password']
            role = request.form['role']

            if User.query.filter_by(username=username).first():
                return "User already exists"

            hashed = bcrypt.generate_password_hash(password).decode('utf-8')

            user = User(username=username, password=hashed, role=role)
            db.session.add(user)
            db.session.commit()

            return "Registered! Please login."

    return render_template('index.html')

# ---------------- DASHBOARD ----------------
@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.role in ['admin', 'mentor']:
        projects = Project.query.all()
    else:
        projects = Project.query.filter_by(user_id=current_user.id).all()

    total = len(projects)
    completed = len([p for p in projects if p.progress == 100])
    pending = total - completed

    return render_template('dashboard.html',
                           total=total,
                           completed=completed,
                           pending=pending)

    total = len(projects)
    completed = len([p for p in projects if p.progress == 100])
    pending = total - completed

    return render_template('dashboard.html',
                           total=total,
                           completed=completed,
                           pending=pending)

# ---------------- ADD PROJECT ----------------

@app.route('/add_project', methods=['GET', 'POST'])
@login_required
def add_project():
    if request.method == 'POST':

        file = request.files.get('file')
        filename = None

        # Handle file safely
        if file and file.filename != '':
            original_name = secure_filename(file.filename)
            filename = str(uuid.uuid4()) + "_" + original_name
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        project = Project(
            title=request.form.get('title'),
            description=request.form.get('description'),
            progress=int(request.form.get('progress') or 0),
            mentor=request.form.get('mentor'),
            filename=filename,
            user_id=current_user.id
        )

        db.session.add(project)
        db.session.commit()

        return redirect('/projects')

    return render_template('add_project.html')

# ---------------- PROJECTS ----------------

@app.route('/projects')
@login_required
def projects():
    if current_user.role in ['admin', 'mentor']:
        projects = Project.query.all()
    else:
        projects = Project.query.filter_by(user_id=current_user.id).all()

    return render_template('projects.html', projects=projects)

# ---------------- FILE VIEW ----------------

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    if not filename:
        return "No file"

    path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if not os.path.exists(path):
        return "File not found"

    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# ---------------- DELETE ----------------

@app.route('/delete/<int:id>')
@login_required
def delete_project(id):
    project = Project.query.get(id)

    if project and (current_user.role == 'admin' or project.user_id == current_user.id):
        db.session.delete(project)
        db.session.commit()

    return redirect('/projects')

# ---------------- LOGOUT ----------------

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect('/')

# ---------------- RUN ----------------

if __name__ == '__main__':
    with app.app_context():
        db.create_all()

    app.run(debug=True)