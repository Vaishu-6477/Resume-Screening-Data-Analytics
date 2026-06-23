from flask import Flask, render_template, request, redirect
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required
import pdfplumber
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import os

# CREATE FLASK APP
app = Flask(__name__)

# CONFIGURATION
app.config['SECRET_KEY'] = 'resumeproject'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['UPLOAD_FOLDER'] = 'uploads'

# DATABASE
db = SQLAlchemy(app)

# LOGIN MANAGER
login_manager = LoginManager()
login_manager.init_app(app)

# USER MODEL
class User(UserMixin, db.Model):

    id = db.Column(db.Integer, primary_key=True)

    username = db.Column(db.String(100), unique=True)

    password = db.Column(db.String(100))

# LOAD USER
@login_manager.user_loader
def load_user(user_id):

    return User.query.get(int(user_id))

# PDF TEXT EXTRACTION
def extract_text(pdf_path):

    text = ""

    with pdfplumber.open(pdf_path) as pdf:

        for page in pdf.pages:

            page_text = page.extract_text()

            if page_text:
                text += page_text

    return text

# HOME PAGE
@app.route('/')
def home():

    return render_template('login.html')

# REGISTER
@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        username = request.form['username']

        password = request.form['password']

        existing_user = User.query.filter_by(username=username).first()

        if existing_user:

            return "Username already exists"

        user = User(username=username, password=password)

        db.session.add(user)

        db.session.commit()

        return redirect('/')

    return render_template('register.html')

# LOGIN
@app.route('/login', methods=['POST'])
def login():

    username = request.form['username']

    password = request.form['password']

    user = User.query.filter_by(
        username=username,
        password=password
    ).first()

    if user:

        login_user(user)

        return redirect('/dashboard')

    return "Invalid Login"

# DASHBOARD
@app.route('/dashboard')
@login_required
def dashboard():

    return render_template('dashboard.html')

# ANALYZE RESUME
@app.route('/analyze', methods=['POST'])
@login_required
def analyze():

    job_desc = request.form['job_desc']

    file = request.files['resume']

    if file.filename == '':

        return "Please upload PDF"

    filepath = os.path.join(
        app.config['UPLOAD_FOLDER'],
        file.filename
    )

    file.save(filepath)

    resume_text = extract_text(filepath)

    tfidf = TfidfVectorizer()

    vectors = tfidf.fit_transform([
        resume_text,
        job_desc
    ])

    similarity = cosine_similarity(
        vectors[0:1],
        vectors[1:2]
    )

    score = round(similarity[0][0] * 100, 2)

    job_skills = job_desc.lower().split(',')

    matched = []

    missing = []

    for skill in job_skills:

        skill = skill.strip()

        if skill in resume_text.lower():

            matched.append(skill)

        else:

            missing.append(skill)

    return render_template(
        'result.html',
        score=score,
        matched=matched,
        missing=missing
    )

# LOGOUT
@app.route('/logout')
@login_required
def logout():

    logout_user()

    return redirect('/')

# RUN APP
if __name__ == '__main__':

    if not os.path.exists('uploads'):

        os.makedirs('uploads')

    with app.app_context():

        db.create_all()

    app.run(debug=True)