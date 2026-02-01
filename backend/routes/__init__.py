"""
API routes for Ai-tool v3.
Pool-based question system - legacy routes removed.
"""
from flask import Blueprint

# Create blueprints
auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')
assessments_bp = Blueprint('assessments', __name__, url_prefix='/api/assessments')
admin_bp = Blueprint('admin', __name__, url_prefix='/api/admin')

# Import route handlers
from routes import auth, assessments, admin

__all__ = ['auth_bp', 'assessments_bp', 'admin_bp']

