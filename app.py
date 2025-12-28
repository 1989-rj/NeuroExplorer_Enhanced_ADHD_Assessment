#!/usr/bin/env python3
# NeuroExplorer ADHD Assessment Platform - Consolidated, Production-Ready app.py

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, jsonify, flash, send_file
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import sqlite3, json, datetime, io, base64, os, secrets
import logging

# Charts/Reports
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.lib.colors import HexColor

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)
app.config['UPLOAD_FOLDER'] = 'uploads'

# Production session cookie hardening (enable in production)
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
# app.config['SESSION_COOKIE_SECURE'] = True  # enable under HTTPS

# Basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("neuroexplorer")

# ---------------------------
# Database Initialization
# ---------------------------
def init_db():
    conn = sqlite3.connect('adhd_assessment.db')
    c = conn.cursor()
    # Users
    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        age INTEGER NOT NULL,
        parent_contact TEXT,
        grade_level TEXT,
        school_name TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        last_login TIMESTAMP
    )
    """)
    # Sessions
    c.execute("""
    CREATE TABLE IF NOT EXISTS test_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        session_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        memory_score INTEGER DEFAULT 0,
        attention_score INTEGER DEFAULT 0,
        perception_score INTEGER DEFAULT 0,
        logic_score INTEGER DEFAULT 0,
        total_score INTEGER DEFAULT 0,
        assessment_level TEXT,
        completed BOOLEAN DEFAULT 0,
        session_duration INTEGER DEFAULT 0,
        average_response_time REAL DEFAULT 0,
        difficulty_level TEXT DEFAULT 'Adaptive',
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)
    # Results
    c.execute("""
    CREATE TABLE IF NOT EXISTS test_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER NOT NULL,
        test_type TEXT NOT NULL,
        question_number INTEGER,
        response_time REAL,
        correct_answer BOOLEAN,
        user_response TEXT,
        expected_answer TEXT,
        difficulty_level INTEGER DEFAULT 1,
        hint_used BOOLEAN DEFAULT 0,
        attempts INTEGER DEFAULT 1,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (session_id) REFERENCES test_sessions(id)
    )
    """)
    # Optional metrics
    c.execute("""
    CREATE TABLE IF NOT EXISTS performance_metrics (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        test_type TEXT NOT NULL,
        metric_name TEXT NOT NULL,
        metric_value REAL NOT NULL,
        calculation_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """)
    conn.commit()
    conn.close()

init_db()

# ---------------------------
# Assessment helpers
# ---------------------------
def calculate_assessment_level(total_score):
    if total_score >= 90:
        return ("Exceptional Cognitive Performance", "#2E8B57", "Outstanding development - Continue to challenge and enrich learning")
    elif total_score >= 80:
        return ("Above Average Performance", "#4CAF50", "Strong cognitive abilities - Consider advanced learning opportunities")
    elif total_score >= 70:
        return ("Average Performance", "#8BC34A", "Typical development - Continue regular monitoring and support")
    elif total_score >= 60:
        return ("Below Average - Mild Concerns", "#FFC107", "Some areas may benefit from additional support - Consult with educators")
    elif total_score >= 45:
        return ("Moderate Concerns", "#FF9800", "Professional evaluation recommended - Multiple areas need attention")
    elif total_score >= 30:
        return ("Significant Concerns", "#FF6347", "Professional assessment strongly recommended - Comprehensive support needed")
    else:
        return ("Severe Concerns", "#DC143C", "Immediate professional consultation required - Intensive intervention recommended")

def get_detailed_recommendations(memory_score, attention_score, perception_score, logic_score, total_score):
    recs = {'immediate_actions': [], 'educational_strategies': [], 'home_activities': [], 'professional_referrals': []}
    if memory_score < 15:
        recs['educational_strategies'] += [
            "Implement visual memory aids and mnemonics",
            "Break information into smaller, manageable chunks",
            "Use repetition and practice sessions",
            "Incorporate multi-sensory learning approaches"
        ]
        recs['home_activities'] += [
            "Memory card games and matching activities",
            "Story recall exercises",
            "Sequential pattern games"
        ]
    if attention_score < 15:
        recs['educational_strategies'] += [
            "Provide frequent breaks during tasks",
            "Use focus timers and structured work periods",
            "Minimize environmental distractions",
            "Implement attention-training exercises"
        ]
        recs['home_activities'] += [
            "Mindfulness and breathing exercises",
            "Focused attention games",
            "Structured routine activities"
        ]
    if perception_score < 15:
        recs['educational_strategies'] += [
            "Use visual organizers and graphic tools",
            "Provide additional time for visual processing",
            "Incorporate hands-on learning materials",
            "Use color coding and visual cues"
        ]
        recs['home_activities'] += [
            "Visual puzzle games",
            "Art and drawing activities",
            "Pattern recognition exercises"
        ]
    if logic_score < 15:
        recs['educational_strategies'] += [
            "Use step-by-step problem-solving approaches",
            "Provide concrete examples before abstract concepts",
            "Implement logical thinking games",
            "Use cause-and-effect teaching methods"
        ]
        recs['home_activities'] += [
            "Logic puzzles and brain teasers",
            "Strategy board games",
            "Building and construction activities"
        ]
    if total_score < 30:
        recs['professional_referrals'] += [
            "Child Psychiatrist - Immediate consultation for comprehensive evaluation",
            "Developmental Pediatrician - Specialized assessment of neurodevelopmental concerns",
            "Educational Psychologist - Academic assessment and intervention planning"
        ]
        recs['immediate_actions'] += [
            "Schedule professional evaluation within 2 weeks",
            "Document specific behaviors and incidents",
            "Coordinate with school counselors and teachers"
        ]
    elif total_score < 60:
        recs['professional_referrals'] += [
            "Clinical Psychologist - Cognitive and behavioral assessment",
            "School Psychologist - Educational evaluation and support planning",
            "Pediatrician - Medical evaluation to rule out other conditions"
        ]
        recs['immediate_actions'] += [
            "Schedule professional consultation within 4-6 weeks",
            "Begin implementing recommended strategies",
            "Monitor progress and document changes"
        ]
    return recs

def create_enhanced_assessment_charts(memory_score, attention_score, perception_score, logic_score, total_score):
    plt.style.use('seaborn-v0_8')
    fig = plt.figure(figsize=(16, 12))
    fig.suptitle('NeuroExplorer Professional ADHD Assessment Report', fontsize=20, fontweight='bold', y=0.98)

    gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)
    ax1 = fig.add_subplot(gs[0, 0])
    colors_list = ['#E91E63', '#2196F3', '#FF9800', '#4CAF50']
    scores = [memory_score, attention_score, perception_score, logic_score]
    categories = ['Memory', 'Attention', 'Perception', 'Logic']
    bars = ax1.bar(categories, scores, color=colors_list, alpha=0.8, edgecolor='white', linewidth=2)
    ax1.set_title('Individual Assessment Scores', fontweight='bold', fontsize=14)
    ax1.set_ylabel('Score (out of 25)', fontweight='bold')
    ax1.set_ylim(0, 25)
    ax1.grid(True, alpha=0.3, linestyle='--')
    for bar, score in zip(bars, scores):
        ax1.text(bar.get_x() + bar.get_width()/2., bar.get_height() + 0.5,
                 f'{score}/25', ha='center', va='bottom', fontweight='bold', fontsize=11)

    ax2 = fig.add_subplot(gs[0, 1], projection='polar')
    angles = np.linspace(0, 2*np.pi, len(categories), endpoint=False).tolist()
    angles += angles[:1]
    scores_norm = [(s/25)*100 for s in scores] + [(scores[0]/25)*100]
    ax2.plot(angles, scores_norm, 'o-', linewidth=2, color='#1f77b4', alpha=0.8)
    ax2.fill(angles, scores_norm, alpha=0.25, color='#1f77b4')
    ax2.set_xticks(angles[:-1])
    ax2.set_xticklabels(categories)
    ax2.set_ylim(0, 100)
    ax2.set_title('Cognitive Profile Radar', fontweight='bold', fontsize=14, pad=20)
    ax2.grid(True)

    ax3 = fig.add_subplot(gs[0, 2])
    theta = np.linspace(0, np.pi, 100)
    ax3.plot(theta, np.ones_like(theta), 'lightgray', linewidth=15, alpha=0.3)
    performance_theta = np.linspace(0, (total_score/100) * np.pi, 50)
    gauge_color = '#4CAF50' if total_score >= 80 else ('#FF9800' if total_score >= 60 else '#f44336')
    ax3.plot(performance_theta, np.ones_like(performance_theta), color=gauge_color, linewidth=15, alpha=0.8)
    ax3.text(np.pi/2, 0.5, f'{total_score}%', ha='center', va='center', fontsize=24, fontweight='bold', color=gauge_color)
    ax3.text(np.pi/2, 0.2, 'Overall Score', ha='center', va='center', fontsize=12, fontweight='bold')
    ax3.set_xlim(0, np.pi); ax3.set_ylim(0, 1.2); ax3.set_aspect('equal'); ax3.axis('off')
    ax3.set_title('Overall Performance', fontweight='bold', fontsize=14)

    ax4 = fig.add_subplot(gs[1, 0])
    ax4.pie(scores, labels=categories, colors=colors_list, autopct='%1.1f%%', startangle=90, explode=(0.05,)*4)
    ax4.set_title('Score Distribution', fontweight='bold', fontsize=14)

    ax5 = fig.add_subplot(gs[1, 1])
    benchmark = [20, 20, 20, 20]
    x = np.arange(len(categories)); width = 0.35
    ax5.bar(x - width/2, scores, width, label='Scores', color=colors_list, alpha=0.8)
    ax5.bar(x + width/2, benchmark, width, label='Expected', color='gray', alpha=0.6, hatch='///')
    ax5.set_title('Performance vs Expected', fontweight='bold', fontsize=14)
    ax5.set_ylabel('Score'); ax5.set_xticks(x); ax5.set_xticklabels(categories, rotation=45, ha='right'); ax5.legend(); ax5.grid(True, alpha=0.3)

    ax6 = fig.add_subplot(gs[1, 2])
    ax6.plot(['Current'], [total_score], 'o-', linewidth=3, markersize=10, color='#2196F3')
    ax6.set_title('Score Progression', fontweight='bold', fontsize=14); ax6.set_ylabel('Total Score'); ax6.set_ylim(0, 100); ax6.grid(True, alpha=0.3)

    ax7 = fig.add_subplot(gs[2, :]); ax7.axis('off')
    score_dict = dict(zip(categories, scores))
    strengths = [k for k,v in score_dict.items() if v >= 20]
    improvements = [k for k,v in score_dict.items() if v < 15]
    summary_text = "ASSESSMENT SUMMARY\n\n"
    if strengths: summary_text += f"STRENGTHS: {', '.join(strengths)}\n"
    if improvements: summary_text += f"AREAS FOR IMPROVEMENT: {', '.join(improvements)}\n"
    summary_text += f"\nOVERALL PERFORMANCE: {calculate_assessment_level(total_score)[0]}"
    ax7.text(0.5, 0.5, summary_text, ha='center', va='center', fontsize=14,
             bbox=dict(boxstyle="round,pad=0.3", facecolor="lightblue", alpha=0.5), transform=ax7.transAxes)
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')
    buf.seek(0); plt.close()
    return buf

# ---------------------------
# Doctor Recommendation Engine
# ---------------------------
REFERRAL_THRESHOLDS = {
    "exceptional": 90,
    "above_average": 80,
    "average": 70,
    "mild": 60,
    "moderate": 45,
    "significant": 30
}
DOMAIN_LOW_THRESHOLD = 15

REFERRAL_DIRECTORY_LINKS = [
    {"label": "American Academy of Pediatrics (Developmental Pediatrics)", "url": "https://www.aap.org"},
    {"label": "American Academy of Child & Adolescent Psychiatry", "url": "https://www.aacap.org"},
    {"label": "American Psychological Association (Find a Psychologist)", "url": "https://locator.apa.org"},
    {"label": "Talk to School Psychologist/Counselor", "url": "#"}
]

def triage_severity(total_score: int) -> str:
    t = REFERRAL_THRESHOLDS
    if total_score >= t["exceptional"]: return "exceptional"
    if total_score >= t["above_average"]: return "above_average"
    if total_score >= t["average"]: return "average"
    if total_score >= t["mild"]: return "mild"
    if total_score >= t["moderate"]: return "moderate"
    if total_score >= t["significant"]: return "significant"
    return "severe"

def domain_flags(memory, attention, perception, logic) -> dict:
    dlt = DOMAIN_LOW_THRESHOLD
    return {
        "memory_low": memory < dlt,
        "attention_low": attention < dlt,
        "perception_low": perception < dlt,
        "logic_low": logic < dlt
    }

def get_doctor_recommendations(memory, attention, perception, logic, total) -> dict:
    sev = triage_severity(total)
    flags = domain_flags(memory, attention, perception, logic)
    core, optional, rationale, matched_rules = [], [], [], []

    def add(items, bucket):
        for x in items:
            if x not in bucket:
                bucket.append(x)

    # Severity-based core recommendations
    if sev in ("exceptional", "above_average"):
        rationale.append("Overall performance is strong; clinical referral is not indicated from screening alone.")
    elif sev == "average":
        rationale.append("Overall performance is within the typical range; consider targeted supports if a domain is low.")
        if any(flags.values()):
            add(["Educational Psychologist", "School Psychologist/Counselor"], optional)
            matched_rules.append("AVG-OPT-EDU")
    elif sev == "mild":
        add(["Pediatrician (initial ADHD/behavioral screening)"], core)
        add(["Educational Psychologist", "School Psychologist"], optional)
        rationale.append("Mild concerns: begin with pediatrician; consider school-based supports.")
        matched_rules.append("MILD-PED-EDU")
    elif sev == "moderate":
        add(["Pediatrician (comprehensive ADHD screen)", "Clinical Psychologist (cognitive/behavioral assessment)"], core)
        add(["Educational Psychologist", "Developmental Pediatrician"], optional)
        rationale.append("Moderate concerns: medical and psychological assessments recommended.")
        matched_rules.append("MOD-PED-CLIN")
    elif sev == "significant":
        add(["Developmental Pediatrician", "Child Psychiatrist", "Clinical Psychologist"], core)
        add(["Educational Psychologist", "Occupational Therapist (executive function/attention)"], optional)
        rationale.append("Significant concerns: multidisciplinary evaluation recommended.")
        matched_rules.append("SIG-MULTI")
    else:  # severe
        add(["Child Psychiatrist (urgent)", "Developmental Pediatrician", "Clinical Psychologist (neurobehavioral)"], core)
        add(["Educational Psychologist", "Occupational Therapist"], optional)
        rationale.append("Severe concerns: urgent specialist evaluation with multidisciplinary team.")
        matched_rules.append("SEV-URGENT")

    # Domain-aware adjuncts
    if flags["attention_low"]:
        add(["Pediatrician (attention screening)"], optional); matched_rules.append("DOM-ATTN")
    if flags["memory_low"] or flags["perception_low"]:
        add(["Neuropsychologist/Clinical Psychologist (memory & visual processing)"], optional); matched_rules.append("DOM-MEM/PER")
    if flags["logic_low"]:
        add(["Educational Psychologist (reasoning/learning supports)"], optional); matched_rules.append("DOM-LOGIC")

    domain_list = [k.replace("_low","") for k,v in flags.items() if v]
    if domain_list:
        rationale.append(f"Lower relative performance noted in: {', '.join(domain_list)}.")

    # Log matched rules (no PHI)
    try:
        logger.info("doctor_recs", extra={"user_id": session.get('user_id'), "severity": sev, "rules": matched_rules})
    except Exception:
        pass

    return {
        "severity": sev,
        "core_specialists": core,
        "optional_specialists": [o for o in optional if o not in core],
        "rationale": rationale,
        "rules": matched_rules,
        "resources": REFERRAL_DIRECTORY_LINKS
    }

# ---------------------------
# Auth decorator
# ---------------------------
def login_required(f):
    from functools import wraps
    @wraps(f)
    def inner(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return inner

# ---------------------------
# Routes
# ---------------------------
@app.route('/')
def index():
    return render_template('index.html', current_date=datetime.datetime.now())

# FIXED REGISTER: robust, aligned to template names
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = (request.form.get('name') or '').strip()
        email = (request.form.get('email') or '').strip().lower()
        password = request.form.get('password') or ''
        age_raw = request.form.get('age') or ''
        parent_contact = (request.form.get('parent_contact') or '').strip()
        grade_level = (request.form.get('grade_level') or '').strip()
        school_name = (request.form.get('school_name') or '').strip()

        try:
            age = int(age_raw)
        except ValueError:
            age = 0

        if not name or not email or not password or not age:
            flash('All required fields must be filled out.', 'error')
            return render_template('register.html')

        if age < 8 or age > 12:
            flash('This assessment is designed for children aged 8-12 years.', 'error')
            return render_template('register.html')

        password_hash = generate_password_hash(password)
        conn = sqlite3.connect('adhd_assessment.db'); c = conn.cursor()
        try:
            c.execute("""
                INSERT INTO users (name, email, password_hash, age, parent_contact, grade_level, school_name)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (name, email, password_hash, age, parent_contact, grade_level, school_name))
            conn.commit()
            user_id = c.lastrowid
        except sqlite3.IntegrityError:
            conn.close()
            flash('Email address already registered. Please use a different email.', 'error')
            return render_template('register.html')
        conn.close()

        session['user_id'] = user_id
        session['user_name'] = name
        session['user_age'] = age
        flash(f'Welcome {name}! Your account has been created successfully.', 'success')
        return redirect(url_for('dashboard'))
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = (request.form.get('email') or '').lower().strip()
        password = request.form.get('password') or ''
        conn = sqlite3.connect('adhd_assessment.db'); c = conn.cursor()
        c.execute('SELECT id, name, password_hash, age FROM users WHERE email = ?', (email,))
        user = c.fetchone()
        if user and check_password_hash(user[2], password):
            session['user_id'] = user[0]; session['user_name'] = user[1]; session['user_age'] = user[3]
            c.execute('UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?', (user[0],))
            conn.commit(); conn.close()
            flash(f'Welcome back, {user[1]}!', 'success')
            return redirect(url_for('dashboard'))
        conn.close()
        flash('Invalid email or password.', 'error')
        return render_template('login.html')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    conn = sqlite3.connect('adhd_assessment.db'); c = conn.cursor()
    c.execute("""
        SELECT id, session_date, memory_score, attention_score, perception_score,
               logic_score, total_score, assessment_level, completed, session_duration
        FROM test_sessions
        WHERE user_id = ?
        ORDER BY session_date DESC
        LIMIT 10
    """, (session['user_id'],))
    history = c.fetchall()
    c.execute("""
        SELECT COUNT(*) as total_tests,
               AVG(total_score) as avg_score,
               MAX(total_score) as best_score,
               MIN(total_score) as lowest_score,
               AVG(session_duration) as avg_duration
        FROM test_sessions
        WHERE user_id = ? AND completed = 1
    """, (session['user_id'],))
    stats = c.fetchone()
    conn.close()
    return render_template('dashboard.html', test_history=history, stats=stats)

@app.route('/adhd_info')
def adhd_info():
    info_data = {
        'symptoms': [
            "Difficulty paying attention to details",
            "Trouble staying focused on tasks",
            "Often seems not to listen",
            "Difficulty following instructions",
            "Problems organizing tasks",
            "Loses things frequently",
            "Easily distracted",
            "Forgetful in daily activities",
            "Fidgets or squirms",
            "Difficulty staying seated",
            "Talks excessively",
            "Interrupts or intrudes on others"
        ],
        'fun_facts': [
            "ADHD affects about 1 in 10 children",
            "It's not caused by too much sugar or screen time",
            "Many successful people have ADHD",
            "With proper support, children with ADHD can thrive"
        ],
        'coping_strategies': [
            "Create structured daily routines",
            "Use visual reminders and checklists",
            "Break tasks into smaller steps",
            "Practice mindfulness and relaxation",
            "Get regular exercise and sleep",
            "Celebrate small achievements"
        ]
    }
    return render_template('adhd_info.html', info=info_data)

@app.route('/start_test')
@login_required
def start_test():
    conn = sqlite3.connect('adhd_assessment.db'); c = conn.cursor()
    c.execute("INSERT INTO test_sessions (user_id, difficulty_level) VALUES (?, ?)", (session['user_id'], 'Adaptive'))
    sess_id = c.lastrowid
    conn.commit(); conn.close()
    session['current_test_session'] = sess_id
    session['test_start_time'] = datetime.datetime.now().isoformat()
    return render_template('test_menu.html')

@app.route('/test/<test_type>')
@login_required
def test_page(test_type):
    if test_type not in ['memory', 'attention', 'perception', 'logic']:
        flash('Invalid test type.', 'error')
        return redirect(url_for('dashboard'))
    return render_template(f'test_{test_type}.html', test_type=test_type)

@app.route('/submit_test_result', methods=['POST'])
@login_required
def submit_test_result():
    if 'current_test_session' not in session:
        return jsonify({'error': 'No active test session'}), 400
    data = request.get_json() or {}
    test_type = data.get('test_type')
    score = int(data.get('score', 0))
    responses = data.get('responses', [])
    conn = sqlite3.connect('adhd_assessment.db'); c = conn.cursor()
    if test_type in ('memory','attention','perception','logic'):
        c.execute(f"UPDATE test_sessions SET {test_type}_score = ? WHERE id = ?", (score, session['current_test_session']))
    for i, r in enumerate(responses):
        c.execute("""
            INSERT INTO test_results
            (session_id, test_type, question_number, response_time, correct_answer,
             user_response, expected_answer, difficulty_level, attempts)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (session['current_test_session'], test_type, i+1,
              float(r.get('time', 0)), bool(r.get('correct', False)),
              str(r.get('answer', '')), str(r.get('expected', '')),
              int(r.get('difficulty', 1)), int(r.get('attempts', 1))))
    conn.commit(); conn.close()
    return jsonify({'success': True, 'score': score})

@app.route('/complete_assessment')
@login_required
def complete_assessment():
    if 'current_test_session' not in session:
        flash('No active test session found.', 'error')
        return redirect(url_for('dashboard'))
    conn = sqlite3.connect('adhd_assessment.db'); c = conn.cursor()
    c.execute("""
        SELECT memory_score, attention_score, perception_score, logic_score
        FROM test_sessions WHERE id = ?
    """, (session['current_test_session'],))
    scores = c.fetchone()
    if not scores:
        conn.close()
        flash('Test session not found.', 'error')
        return redirect(url_for('dashboard'))
    total = sum(scores)
    assess, color, recommendation = calculate_assessment_level(total)
    start_time = datetime.datetime.fromisoformat(session.get('test_start_time', datetime.datetime.now().isoformat()))
    duration_min = int((datetime.datetime.now() - start_time).total_seconds() / 60)
    c.execute("""
        UPDATE test_sessions
        SET total_score = ?, assessment_level = ?, completed = 1, session_duration = ?
        WHERE id = ?
    """, (total, assess, duration_min, session['current_test_session']))
    conn.commit(); conn.close()

    doctor_recs = get_doctor_recommendations(scores[0], scores[1], scores[2], scores[3], total)
    sess_id = session.pop('current_test_session', None)
    session.pop('test_start_time', None)
    detailed = get_detailed_recommendations(scores[0], scores[1], scores[2], scores[3], total)
    return render_template('results.html',
                           memory_score=scores[0], attention_score=scores[1],
                           perception_score=scores[2], logic_score=scores[3],
                           total_score=total, assessment_level=assess, color=color,
                           recommendation=recommendation, detailed_recommendations=detailed,
                           doctor_recommendations=doctor_recs,
                           session_id=sess_id, session_duration=duration_min,
                           current_time=datetime.datetime.now())

@app.route('/download_report/<int:session_id>')
@login_required
def download_report(session_id):
    conn = sqlite3.connect('adhd_assessment.db'); c = conn.cursor()
    c.execute("""
        SELECT
            ts.id,                -- 0
            ts.user_id,           -- 1
            ts.session_date,      -- 2
            ts.memory_score,      -- 3
            ts.attention_score,   -- 4
            ts.perception_score,  -- 5
            ts.logic_score,       -- 6
            ts.total_score,       -- 7
            ts.assessment_level,  -- 8
            ts.completed,         -- 9
            ts.session_duration,  -- 10
            ts.average_response_time, -- 11
            ts.difficulty_level,  -- 12
            u.name,               -- 13
            u.email,              -- 14
            u.age,                -- 15
            u.grade_level,        -- 16
            u.school_name         -- 17
        FROM test_sessions ts
        JOIN users u ON ts.user_id = u.id
        WHERE ts.id = ? AND ts.user_id = ?
    """, (session_id, session['user_id']))
    sd = c.fetchone()

    if not sd:
        conn.close()
        flash('Report not found or access denied.', 'error')
        return redirect(url_for('dashboard'))

    child_name = (sd[13] or 'Child').strip()
    safe_child = "_".join(child_name.split()) if child_name else "Child"
    session_date = sd[2]
    if session_date:
        try:
            date_part = str(session_date)[:10]
        except Exception:
            date_part = datetime.datetime.now().strftime('%Y-%m-%d')
    else:
        date_part = datetime.datetime.now().strftime('%Y-%m-%d')
    filename = f'NeuroExplorer_Professional_Report_{safe_child}_{date_part}.pdf'

    memory_score, attention_score, perception_score, logic_score = sd[3] or 0, sd[4] or 0, sd[5] or 0, sd[6] or 0
    total_score = sd[7] or 0
    doctor_recs = get_doctor_recommendations(memory_score, attention_score, perception_score, logic_score, total_score)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=72)
    styles = getSampleStyleSheet()
    story = []

    title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'], fontSize=24,
                                 spaceAfter=30, textColor=HexColor('#2E4057'), alignment=1)
    story.append(Paragraph("NeuroExplorer Professional ADHD Assessment Report", title_style))
    story.append(Spacer(1, 20))

    info_data = [
        ['ASSESSMENT INFORMATION', ''],
        ['Child Name:', sd[13] or 'Not specified'],
        ['Age:', f"{sd[15]} years" if sd[15] is not None else 'Not specified'],
        ['Grade Level:', sd[16] or 'Not specified'],
        ['School:', sd[17] or 'Not specified'],
        ['Assessment Date:', (str(sd[2])[:19] if sd[2] else 'Not specified')],
        ['Session Duration:', f"{sd[10]} minutes" if sd[10] is not None else 'Not specified'],
        ['Assessment ID:', f"NE-{session_id:06d}"],
        ['Report Generated:', datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')]
    ]
    t = Table(info_data, colWidths=[2.5*inch, 4*inch])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), HexColor('#2E4057')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 12),
        ('BOTTOMPADDING', (0,0), (-1,0), 12),
        ('BACKGROUND', (0,1), (-1,-1), HexColor('#F8F9FA')),
        ('FONTNAME', (0,1), (0,-1), 'Helvetica-Bold'),
        ('GRID', (0,0), (-1,-1), 1, HexColor('#DEE2E6')),
    ]))
    story.append(t); story.append(Spacer(1, 30))

    chart_buf = create_enhanced_assessment_charts(memory_score, attention_score, perception_score, logic_score, total_score)
    story.append(Paragraph("Visual Assessment Analysis", styles['Heading2']))
    story.append(Spacer(1, 12))
    story.append(Image(chart_buf, width=7.5*inch, height=5.6*inch))
    story.append(PageBreak())

    detailed = get_detailed_recommendations(memory_score, attention_score, perception_score, logic_score, total_score)
    story.append(Paragraph("Comprehensive Recommendations", styles['Heading2']))
    story.append(Spacer(1, 12))
    for category, items in detailed.items():
        if items:
            story.append(Paragraph(category.replace('_',' ').title(), styles['Heading3']))
            for rec in items:
                story.append(Paragraph(f"• {rec}", styles['Normal']))
            story.append(Spacer(1, 10))

    story.append(Paragraph("Recommended Specialists", styles['Heading2']))
    story.append(Spacer(1, 8))
    if doctor_recs["core_specialists"]:
        story.append(Paragraph("Core referrals:", styles['Heading3']))
        for item in doctor_recs["core_specialists"]:
            story.append(Paragraph(f"• {item}", styles['Normal']))
        story.append(Spacer(1, 6))
    if doctor_recs["optional_specialists"]:
        story.append(Paragraph("Optional/adjunct referrals:", styles['Heading3']))
        for item in doctor_recs["optional_specialists"]:
            story.append(Paragraph(f"• {item}", styles['Normal']))
        story.append(Spacer(1, 6))
    if doctor_recs["rationale"]:
        story.append(Paragraph("Why these referrals:", styles['Heading3']))
        for r in doctor_recs["rationale"]:
            story.append(Paragraph(f"• {r}", styles['Normal']))
        story.append(Spacer(1, 6))
    if doctor_recs["resources"]:
        story.append(Paragraph("Find specialists:", styles['Heading3']))
        for res in doctor_recs["resources"]:
            story.append(Paragraph(f"• {res['label']} (directory)", styles['Normal']))

    doc.build(story)
    buffer.seek(0)
    conn.close()

    return send_file(
        buffer,
        as_attachment=True,
        download_name=filename,
        mimetype='application/pdf'
    )

@app.route('/profile')
@login_required
def profile():
    conn = sqlite3.connect('adhd_assessment.db'); c = conn.cursor()
    c.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],))
    user_info = c.fetchone()
    c.execute("""
        SELECT COUNT(*) as total_tests,
               AVG(total_score) as avg_score,
               MAX(total_score) as best_score,
               MIN(total_score) as lowest_score,
               AVG(session_duration) as avg_duration
        FROM test_sessions
        WHERE user_id = ? AND completed = 1
    """, (session['user_id'],))
    raw = c.fetchone() or (0, None, None, None, None)
    conn.close()
    # Coerce None to safe numeric defaults
    total_tests = int(raw[0] or 0)
    avg_score = float(raw[1]) if raw[1] is not None else 0.0
    best_score = int(raw[2]) if raw[2] is not None else 0
    lowest_score = int(raw[3]) if raw[3] is not None else 0
    avg_duration = float(raw[4]) if raw[4] is not None else 0.0
    safe_stats = (total_tests, avg_score, best_score, lowest_score, avg_duration)
    return render_template('profile.html', user=user_info, stats=safe_stats)

@app.route('/api/test_progress', methods=['POST'])
@login_required
def save_test_progress():
    if 'current_test_session' not in session:
        return jsonify({'error': 'No active test session'}), 400
    data = request.get_json() or {}
    test_type = data.get('test_type'); progress_data = data.get('progress', {})
    conn = sqlite3.connect('adhd_assessment.db'); c = conn.cursor()
    for metric_name, metric_value in progress_data.items():
        try:
            c.execute("""
            INSERT INTO performance_metrics (user_id, test_type, metric_name, metric_value)
            VALUES (?, ?, ?, ?)
            """, (session['user_id'], test_type, metric_name, float(metric_value)))
        except Exception:
            pass
    conn.commit(); conn.close()
    return jsonify({'success': True})

if __name__ == '__main__':
    # Use debug=False in production, behind a proper WSGI server (gunicorn/uwsgi) and reverse proxy (nginx).
    app.run(debug=True, host='0.0.0.0', port=5000)
