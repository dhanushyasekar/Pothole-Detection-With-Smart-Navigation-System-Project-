from functools import wraps
from flask import session, redirect, url_for, flash

def login_required(role=None):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if 'user_id' not in session:
                flash("Please login first.")
                return redirect(url_for('auth.home'))

            if role and session.get('role') != role:
                flash("Unauthorized access.")
                return redirect(url_for('auth.home'))

            return func(*args, **kwargs)
        return wrapper
    return decorator


def roles_required(*roles):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if 'user_id' not in session:
                flash("Please login first.")
                return redirect(url_for('auth.home'))

            if session.get('role') not in roles:
                flash("You do not have permission to access this page.")
                return redirect(url_for('auth.home'))

            return func(*args, **kwargs)
        return wrapper
    return decorator