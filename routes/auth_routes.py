from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from models.db import get_db_connection
from utils.logger import log_activity

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/')
def home():
    return render_template('index.html')


@auth_bp.route('/register', methods=['POST'])
def register():
    full_name = request.form['full_name']
    email = request.form['email']
    password = generate_password_hash(request.form['password'])

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
    existing_user = cursor.fetchone()

    if existing_user:
        cursor.close()
        conn.close()
        flash("Email already registered.")
        return redirect(url_for('auth.home'))

    cursor.execute(
        "INSERT INTO users (full_name, email, password, role) VALUES (%s, %s, %s, %s)",
        (full_name, email, password, 'user')
    )
    conn.commit()
    cursor.close()
    conn.close()

    flash("User registered successfully. Please login.")
    return redirect(url_for('auth.home'))


@auth_bp.route('/login/user', methods=['POST'])
def user_login():
    return handle_login('user')


@auth_bp.route('/login/admin', methods=['POST'])
def admin_login():
    return handle_admin_login()


def handle_login(expected_role):
    email = request.form['email']
    password = request.form['password']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT * FROM users WHERE email = %s AND role = %s",
        (email, expected_role)
    )
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    if not user:
        flash("Invalid credentials.")
        return redirect(url_for('auth.home'))

    if user['account_status'] != 'active':
        flash("Your account is disabled.")
        return redirect(url_for('auth.home'))

    if not check_password_hash(user['password'], password):
        flash("Invalid credentials.")
        return redirect(url_for('auth.home'))

    session['user_id'] = user['id']
    session['name'] = user['full_name']
    session['role'] = user['role']

    log_activity(user['id'], f"{user['role']} logged in")

    return redirect(url_for('user.user_dashboard'))


def handle_admin_login():
    email = request.form['email']
    password = request.form['password']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT * FROM users WHERE email = %s AND role IN ('admin', 'super_admin')",
        (email,)
    )
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    if not user:
        flash("Invalid admin credentials.")
        return redirect(url_for('auth.home'))

    if user['account_status'] != 'active':
        flash("Your account is disabled.")
        return redirect(url_for('auth.home'))

    if not check_password_hash(user['password'], password):
        flash("Invalid admin credentials.")
        return redirect(url_for('auth.home'))

    session['user_id'] = user['id']
    session['name'] = user['full_name']
    session['role'] = user['role']

    log_activity(user['id'], f"{user['role']} logged in")

    return redirect(url_for('admin.admin_dashboard'))


@auth_bp.route('/forgot-password', methods=['POST'])
def forgot_password():
    email = request.form['email']
    new_password = generate_password_hash(request.form['new_password'])
    role = request.form['role']

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM users WHERE email = %s AND role = %s",
        (email, role)
    )
    user = cursor.fetchone()

    if not user:
        cursor.close()
        conn.close()
        flash("User not found with this role.")
        return redirect(url_for('auth.home'))

    cursor.execute(
        "UPDATE users SET password = %s WHERE email = %s AND role = %s",
        (new_password, email, role)
    )
    conn.commit()
    cursor.close()
    conn.close()

    flash("Password reset successful. Please login.")
    return redirect(url_for('auth.home'))


@auth_bp.route('/logout')
def logout():
    if 'user_id' in session:
        log_activity(session['user_id'], "Logged out")
    session.clear()
    flash("Logged out successfully.")
    return redirect(url_for('auth.home'))