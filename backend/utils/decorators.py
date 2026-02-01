"""
Route decorators for authentication and authorization.
"""
from functools import wraps
from flask import request, jsonify, g
from utils.auth import verify_token
from models import User


def token_required(f):
    """
    Decorator to require a valid JWT token for a route.
    Sets g.current_user with the authenticated user.
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        # Get token from header
        auth_header = request.headers.get("Authorization")
        if auth_header:
            parts = auth_header.split()
            if len(parts) == 2 and parts[0].lower() == "bearer":
                token = parts[1]
        
        if not token:
            return jsonify({
                "success": False,
                "error": "Authentication token is missing"
            }), 401
        
        # Verify token
        success, payload, error = verify_token(token)
        if not success:
            return jsonify({
                "success": False,
                "error": error
            }), 401
        
        # Get user from database
        user = User.query.get(payload.get("user_id"))
        if not user:
            return jsonify({
                "success": False,
                "error": "User not found"
            }), 401
        
        # Check if user is locked
        if user.role == "candidate" and user.is_locked():
            return jsonify({
                "success": False,
                "error": "Account is temporarily locked",
                "locked_until": (user.locked_until.isoformat() + 'Z') if user.locked_until else None
            }), 403
        
        # Set current user in flask g object
        g.current_user = user
        
        return f(*args, **kwargs)
    
    return decorated


def get_current_user_optional():
    """
    Get the current user if authenticated, otherwise return None.
    Does not raise an error if no token is present.
    Useful for endpoints that work for both authenticated and anonymous users.
    """
    token = None
    auth_header = request.headers.get("Authorization")
    if auth_header:
        parts = auth_header.split()
        if len(parts) == 2 and parts[0].lower() == "bearer":
            token = parts[1]
    
    if not token:
        return None
    
    success, payload, error = verify_token(token)
    if not success:
        return None
    
    user = User.query.get(payload.get("user_id"))
    return user


def token_required_allow_locked(f):
    """
    Decorator to require a valid JWT token but ALLOW locked users.
    Used for endpoints like /progress where locked users need to see their lock status.
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        
        # Get token from header
        auth_header = request.headers.get("Authorization")
        if auth_header:
            parts = auth_header.split()
            if len(parts) == 2 and parts[0].lower() == "bearer":
                token = parts[1]
        
        if not token:
            return jsonify({
                "success": False,
                "error": "Authentication token is missing"
            }), 401
        
        # Verify token
        success, payload, error = verify_token(token)
        if not success:
            return jsonify({
                "success": False,
                "error": error
            }), 401
        
        # Get user from database
        user = User.query.get(payload.get("user_id"))
        if not user:
            return jsonify({
                "success": False,
                "error": "User not found"
            }), 401
        
        # NOTE: Do NOT check if user is locked - allow locked users access
        
        # Set current user in flask g object
        g.current_user = user
        
        return f(*args, **kwargs)
    
    return decorated


def admin_required(f):
    """
    Decorator to require admin role.
    Must be used after @token_required.
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        # First check token
        token = None
        auth_header = request.headers.get("Authorization")
        if auth_header:
            parts = auth_header.split()
            if len(parts) == 2 and parts[0].lower() == "bearer":
                token = parts[1]
        
        if not token:
            return jsonify({
                "success": False,
                "error": "Authentication token is missing"
            }), 401
        
        success, payload, error = verify_token(token)
        if not success:
            return jsonify({
                "success": False,
                "error": error
            }), 401
        
        # Get user
        user = User.query.get(payload.get("user_id"))
        if not user:
            return jsonify({
                "success": False,
                "error": "User not found"
            }), 401
        
        # Check admin role
        if user.role != "admin":
            return jsonify({
                "success": False,
                "error": "Admin access required"
            }), 403
        
        g.current_user = user
        
        return f(*args, **kwargs)
    
    return decorated

