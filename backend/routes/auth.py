"""
Authentication routes: login, signup, profile.
"""
from datetime import datetime
from flask import request, jsonify, g
from routes import auth_bp
from db import db
from models import User
from models.certificate import Certificate
from utils.auth import hash_password, verify_password, create_token
from utils.decorators import token_required, token_required_allow_locked


@auth_bp.route('/signup', methods=['POST'])
def signup():
    """
    Register a new user.
    
    Body: { name, email, password, role? }
    """
    data = request.get_json() or {}
    
    name = (data.get('name') or '').strip()
    email = (data.get('email') or '').strip().lower()
    password = (data.get('password') or '').strip()
    role = (data.get('role') or 'candidate').strip()
    
    # Validation
    if not name or len(name) < 2:
        return jsonify({
            "success": False,
            "error": "Name must be at least 2 characters"
        }), 400
    
    if not email or '@' not in email:
        return jsonify({
            "success": False,
            "error": "Valid email is required"
        }), 400
    
    if not password or len(password) < 6:
        return jsonify({
            "success": False,
            "error": "Password must be at least 6 characters"
        }), 400
    
    if role not in ['candidate', 'admin']:
        role = 'candidate'
    
    # Check if user exists
    existing = User.query.filter_by(email=email).first()
    if existing:
        return jsonify({
            "success": False,
            "error": "An account with this email already exists"
        }), 409
    
    # Create user
    user = User(
        name=name,
        email=email,
        password_hash=hash_password(password),
        role=role,
        current_level="Beginner",
        created_at=datetime.utcnow()
    )
    
    db.session.add(user)
    db.session.commit()
    
    # Create token
    token = create_token(user.id, user.email, user.role)
    
    return jsonify({
        "success": True,
        "message": "Account created successfully",
        "token": token,
        "user": user.to_dict(include_progress=True)
    }), 201


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Authenticate user and return JWT token.
    
    Body: { email, password }
    """
    data = request.get_json() or {}
    
    email = (data.get('email') or '').strip().lower()
    password = (data.get('password') or '').strip()
    
    if not email or not password:
        return jsonify({
            "success": False,
            "error": "Email and password are required"
        }), 400
    
    # Find user
    user = User.query.filter_by(email=email).first()
    
    if not user:
        return jsonify({
            "success": False,
            "error": "Invalid email or password"
        }), 401
    
    # Verify password
    if not verify_password(password, user.password_hash):
        return jsonify({
            "success": False,
            "error": "Invalid email or password"
        }), 401
    
    # Note: Allow locked users to login - they can view their status but can't take assessments
    # The lock check is done in assessment-related endpoints, not at login
    
    # Update last login
    user.last_login = datetime.utcnow()
    db.session.commit()
    
    # Create token
    token = create_token(user.id, user.email, user.role)
    
    return jsonify({
        "success": True,
        "token": token,
        "user": user.to_dict(include_progress=True)
    }), 200


@auth_bp.route('/me', methods=['GET'])
@token_required
def get_profile():
    """Get current user's profile."""
    user = g.current_user
    return jsonify({
        "success": True,
        "user": user.to_dict(include_progress=True)
    }), 200


@auth_bp.route('/me', methods=['PUT'])
@token_required
def update_profile():
    """Update current user's profile."""
    user = g.current_user
    data = request.get_json() or {}
    
    # Update allowed fields
    if 'name' in data and data['name'].strip():
        user.name = data['name'].strip()
    
    if 'password' in data and len(data['password']) >= 6:
        user.password_hash = hash_password(data['password'])
    
    user.updated_at = datetime.utcnow()
    db.session.commit()
    
    return jsonify({
        "success": True,
        "user": user.to_dict(include_progress=True)
    }), 200


@auth_bp.route('/progress', methods=['GET'])
@token_required_allow_locked  # Allow locked users to see their lock status!
def get_progress():
    """Get candidate's assessment progress. Allows locked users to check their status."""
    user = g.current_user
    
    if user.role != 'candidate':
        return jsonify({
            "success": False,
            "error": "Only candidates have progress"
        }), 400
    
    from config import get_config
    config = get_config()
    
    # Build level status
    levels_status = {}
    for level in config.LEVELS:
        levels_status[level] = user.get_level_status(level)
    
    return jsonify({
        "success": True,
        "progress": {
            "currentLevel": user.current_level,
            "graduated": user.graduated,
            "lockedUntil": (user.locked_until.isoformat() + 'Z') if user.locked_until else None,
            "isOnRetry": user.is_on_retry,  # Important for showing attempts remaining!
            "beginnerAttemptsLeft": user.beginner_attempts_left,
            "levels": levels_status,
            "certificates": [c.to_dict() for c in user.certificates]
        }
    }), 200


@auth_bp.route('/certificates', methods=['GET'])
@token_required_allow_locked
def get_certificates():
    """
    Get all certificates for the current user.
    """
    user = g.current_user
    certificates = Certificate.get_user_certificates(user.id)
    
    return jsonify({
        "success": True,
        "certificates": [c.to_dict() for c in certificates]
    }), 200

