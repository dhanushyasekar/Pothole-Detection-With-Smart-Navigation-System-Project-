from flask import Blueprint, jsonify
from models.db import get_db_connection

api_bp = Blueprint('api', __name__, url_prefix='/api')

@api_bp.route('/potholes')
def get_potholes():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            id,
            latitude,
            longitude,
            location_text,
            severity,
            status,
            reported_date,
            reported_time,
            description
        FROM pothole_reports
        WHERE latitude IS NOT NULL
          AND longitude IS NOT NULL
        ORDER BY created_at DESC
    """)

    potholes = cursor.fetchall()

    cursor.close()
    conn.close()

    return jsonify(potholes)