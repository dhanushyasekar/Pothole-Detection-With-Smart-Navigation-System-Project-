import os
from datetime import datetime

from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app
from werkzeug.utils import secure_filename

from utils.decorators import login_required
from utils.logger import log_activity
from models.db import get_db_connection

user_bp = Blueprint('user', __name__, url_prefix='/user')

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@user_bp.route('/dashboard')
@login_required(role='user')
def user_dashboard():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    user_id = session['user_id']

    cursor.execute("SELECT COUNT(*) AS total_reports FROM pothole_reports WHERE user_id = %s", (user_id,))
    total_reports = cursor.fetchone()['total_reports']

    cursor.execute("""
        SELECT COUNT(*) AS high_count
        FROM pothole_reports
        WHERE user_id = %s AND severity = 'high'
    """, (user_id,))
    high_count = cursor.fetchone()['high_count']

    cursor.execute("""
        SELECT COUNT(*) AS medium_count
        FROM pothole_reports
        WHERE user_id = %s AND severity = 'medium'
    """, (user_id,))
    medium_count = cursor.fetchone()['medium_count']

    cursor.execute("""
        SELECT COUNT(*) AS low_count
        FROM pothole_reports
        WHERE user_id = %s AND severity = 'low'
    """, (user_id,))
    low_count = cursor.fetchone()['low_count']

    cursor.execute("""
        SELECT id, image_path, location_text, severity, status, reported_date, reported_time
        FROM pothole_reports
        WHERE user_id = %s
        ORDER BY created_at DESC
        LIMIT 5
    """, (user_id,))
    recent_reports = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        'user/dashboard.html',
        name=session.get('name'),
        total_reports=total_reports,
        high_count=high_count,
        medium_count=medium_count,
        low_count=low_count,
        recent_reports=recent_reports
    )


@user_bp.route('/report', methods=['GET', 'POST'])
@login_required(role='user')
def report_pothole():
    if request.method == 'POST':
        user_id = session['user_id']
        image = request.files.get('image')
        latitude = request.form.get('latitude')
        longitude = request.form.get('longitude')
        location_text = request.form.get('location_text')
        severity = request.form.get('severity')
        description = request.form.get('description', '').strip()

        if not image or image.filename == '':
            flash("Please upload an image.")
            return redirect(url_for('user.report_pothole'))

        if not allowed_file(image.filename):
            flash("Only PNG, JPG, JPEG, and WEBP files are allowed.")
            return redirect(url_for('user.report_pothole'))

        if not severity:
            flash("Please select severity.")
            return redirect(url_for('user.report_pothole'))

        filename = secure_filename(image.filename)
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        unique_filename = f"{timestamp}_{filename}"

        upload_folder = current_app.config['UPLOAD_FOLDER']
        os.makedirs(upload_folder, exist_ok=True)

        file_path = os.path.join(upload_folder, unique_filename)
        image.save(file_path)

        db_image_path = f"uploads/potholes/{unique_filename}"

        now = datetime.now()
        reported_date = now.date()
        reported_time = now.strftime("%H:%M:%S")

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO pothole_reports
            (user_id, image_path, latitude, longitude, location_text, severity, status, reported_date, reported_time, description)
            VALUES (%s, %s, %s, %s, %s, %s, 'pending', %s, %s, %s)
        """, (
            user_id,
            db_image_path,
            latitude if latitude else None,
            longitude if longitude else None,
            location_text,
            severity,
            reported_date,
            reported_time,
            description
        ))

        conn.commit()
        cursor.close()
        conn.close()

        log_activity(user_id, "Submitted a pothole report")

        flash("Pothole report submitted successfully.")
        return redirect(url_for('user.my_reports'))

    return render_template('user/report_pothole.html')


@user_bp.route('/my-reports')
@login_required(role='user')
def my_reports():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT id, image_path, location_text, severity, status, reported_date, reported_time, description
        FROM pothole_reports
        WHERE user_id = %s
        ORDER BY created_at DESC
    """, (session['user_id'],))

    reports = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('user/my_reports.html', reports=reports)


@user_bp.route('/route-map')
@login_required(role='user')
def route_map():
    return render_template('user/route_map.html')