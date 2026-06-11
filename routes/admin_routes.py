from flask import Blueprint, render_template, session, redirect, url_for, flash, request
from werkzeug.security import generate_password_hash

from utils.decorators import roles_required
from models.db import get_db_connection
from utils.logger import log_activity

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


@admin_bp.route('/dashboard')
@roles_required('admin', 'super_admin')
def admin_dashboard():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total_users FROM users WHERE role='user'")
    total_users = cursor.fetchone()['total_users']

    cursor.execute("SELECT COUNT(*) AS total_reports FROM pothole_reports")
    total_reports = cursor.fetchone()['total_reports']

    cursor.execute("SELECT COUNT(*) AS pending_reports FROM pothole_reports WHERE status='pending'")
    pending_reports = cursor.fetchone()['pending_reports']

    cursor.execute("SELECT COUNT(*) AS high_reports FROM pothole_reports WHERE severity='high'")
    high_reports = cursor.fetchone()['high_reports']

    cursor.close()
    conn.close()

    return render_template(
        'admin/dashboard.html',
        name=session.get('name'),
        role=session.get('role'),
        total_users=total_users,
        total_reports=total_reports,
        pending_reports=pending_reports,
        high_reports=high_reports
    )


@admin_bp.route('/reports')
@roles_required('admin', 'super_admin')
def admin_reports():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            pothole_reports.id,
            pothole_reports.image_path,
            pothole_reports.location_text,
            pothole_reports.latitude,
            pothole_reports.longitude,
            pothole_reports.severity,
            pothole_reports.status,
            pothole_reports.reported_date,
            pothole_reports.reported_time,
            pothole_reports.description,
            users.full_name,
            users.email
        FROM pothole_reports
        JOIN users ON pothole_reports.user_id = users.id
        ORDER BY pothole_reports.created_at DESC
    """)

    reports = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        'admin/reports.html',
        reports=reports,
        name=session.get('name'),
        role=session.get('role')
    )


@admin_bp.route('/reports/update-status/<int:report_id>', methods=['POST'])
@roles_required('admin', 'super_admin')
def update_report_status(report_id):
    new_status = request.form.get('status')

    allowed_status = ['pending', 'verified', 'rejected', 'repaired']
    if new_status not in allowed_status:
        flash("Invalid status selected.")
        return redirect(url_for('admin.admin_reports'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM pothole_reports WHERE id = %s", (report_id,))
    report = cursor.fetchone()

    if not report:
        cursor.close()
        conn.close()
        flash("Report not found.")
        return redirect(url_for('admin.admin_reports'))

    cursor.execute(
        "UPDATE pothole_reports SET status = %s WHERE id = %s",
        (new_status, report_id)
    )
    conn.commit()

    cursor.close()
    conn.close()

    log_activity(session['user_id'], f"Updated report #{report_id} status to {new_status}")

    flash("Report status updated successfully.")
    return redirect(url_for('admin.admin_reports'))


@admin_bp.route('/users')
@roles_required('admin', 'super_admin')
def admin_users():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT id, full_name, email, role, account_status, created_at
        FROM users
        WHERE role = 'user'
        ORDER BY created_at DESC
    """)
    users = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        'admin/users.html',
        users=users,
        name=session.get('name'),
        role=session.get('role')
    )


@admin_bp.route('/users/toggle-status/<int:user_id>', methods=['POST'])
@roles_required('admin', 'super_admin')
def toggle_user_status(user_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT id, full_name, email, role, account_status
        FROM users
        WHERE id = %s AND role = 'user'
    """, (user_id,))
    user = cursor.fetchone()

    if not user:
        cursor.close()
        conn.close()
        flash("User not found.")
        return redirect(url_for('admin.admin_users'))

    new_status = 'disabled' if user['account_status'] == 'active' else 'active'

    cursor.execute("""
        UPDATE users
        SET account_status = %s
        WHERE id = %s
    """, (new_status, user_id))
    conn.commit()

    cursor.close()
    conn.close()

    log_activity(session['user_id'], f"Changed user {user['email']} status to {new_status}")

    flash(f"User account status changed to {new_status}.")
    return redirect(url_for('admin.admin_users'))


@admin_bp.route('/activity-logs')
@roles_required('admin', 'super_admin')
def activity_logs():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            activity_logs.id,
            activity_logs.action,
            activity_logs.action_time,
            users.full_name,
            users.email,
            users.role
        FROM activity_logs
        LEFT JOIN users ON activity_logs.user_id = users.id
        ORDER BY activity_logs.action_time DESC
    """)
    logs = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        'admin/activity_logs.html',
        logs=logs,
        name=session.get('name'),
        role=session.get('role')
    )


@admin_bp.route('/manage-admins')
@roles_required('super_admin')
def manage_admins():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT id, full_name, email, role, account_status, created_at
        FROM users
        WHERE role IN ('admin', 'super_admin')
        ORDER BY created_at DESC
    """)
    admins = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        'admin/manage_admins.html',
        admins=admins,
        name=session.get('name'),
        role=session.get('role')
    )


@admin_bp.route('/create-admin', methods=['POST'])
@roles_required('super_admin')
def create_admin():
    full_name = request.form.get('full_name', '').strip()
    email = request.form.get('email', '').strip()
    password = request.form.get('password', '').strip()

    if not full_name or not email or not password:
        flash("All admin fields are required.")
        return redirect(url_for('admin.manage_admins'))

    hashed_password = generate_password_hash(password)

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
    existing_user = cursor.fetchone()

    if existing_user:
        cursor.close()
        conn.close()
        flash("Email already exists.")
        return redirect(url_for('admin.manage_admins'))

    cursor.execute("""
        INSERT INTO users (full_name, email, password, role, account_status)
        VALUES (%s, %s, %s, 'admin', 'active')
    """, (full_name, email, hashed_password))
    conn.commit()

    cursor.close()
    conn.close()

    log_activity(session['user_id'], f"Created new admin account: {email}")

    flash("Admin account created successfully.")
    return redirect(url_for('admin.manage_admins'))


@admin_bp.route('/toggle-admin-status/<int:admin_id>', methods=['POST'])
@roles_required('super_admin')
def toggle_admin_status(admin_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT id, full_name, email, role, account_status
        FROM users
        WHERE id = %s AND role = 'admin'
    """, (admin_id,))
    admin_user = cursor.fetchone()

    if not admin_user:
        cursor.close()
        conn.close()
        flash("Admin not found or cannot modify this account.")
        return redirect(url_for('admin.manage_admins'))

    new_status = 'disabled' if admin_user['account_status'] == 'active' else 'active'

    cursor.execute("""
        UPDATE users
        SET account_status = %s
        WHERE id = %s
    """, (new_status, admin_id))
    conn.commit()

    cursor.close()
    conn.close()

    log_activity(session['user_id'], f"Changed admin {admin_user['email']} status to {new_status}")

    flash(f"Admin account status changed to {new_status}.")
    return redirect(url_for('admin.manage_admins'))