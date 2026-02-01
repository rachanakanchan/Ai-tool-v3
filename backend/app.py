"""
Ai-tool v3 - Flask Application
AI-Powered Python Skills Assessment Platform

This is the main entry point for the Flask backend.
V3: Pool-based question system with certificates.
"""
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, jsonify
from flask_cors import CORS
from config import get_config
from db import db, init_db


def create_app(config=None):
    """
    Application factory for creating the Flask app.
    
    Args:
        config: Optional configuration object
    
    Returns:
        Configured Flask application
    """
    app = Flask(__name__)
    
    # Load configuration
    if config is None:
        config = get_config()
    
    app.config.from_object(config)
    
    # Enable CORS
    CORS(app, resources={
        r"/api/*": {
            "origins": ["http://localhost:3000", "http://127.0.0.1:3000"],
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"]
        }
    })
    
    # Initialize database
    db.init_app(app)
    
    with app.app_context():
        # Import models to register them (v3: pool-based system)
        from models import User, Assessment, Submission, QuestionPool, Certificate
        
        # Create all tables
        db.create_all()
        
        # Create default admin
        _create_default_admin()
    
    # Register blueprints (v3: legacy routes removed)
    from routes import auth_bp, assessments_bp, admin_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(assessments_bp)
    app.register_blueprint(admin_bp)
    
    # Health check endpoint
    @app.route('/api/health', methods=['GET'])
    def health_check():
        return jsonify({
            "status": "healthy",
            "version": "3.0.0",
            "service": "Ai-tool-v3"
        }), 200
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(e):
        return jsonify({
            "success": False,
            "error": "Resource not found"
        }), 404
    
    @app.errorhandler(500)
    def server_error(e):
        return jsonify({
            "success": False,
            "error": "Internal server error"
        }), 500
    
    return app


def _create_default_admin():
    """Create default admin user if none exists."""
    from models import User
    from werkzeug.security import generate_password_hash
    
    admin = User.query.filter_by(email="admin@skillforge.com").first()
    if not admin:
        admin = User(
            name="Admin",
            email="admin@skillforge.com",
            password_hash=generate_password_hash("admin123"),
            role="admin"
        )
        db.session.add(admin)
        db.session.commit()
        print("✓ Default admin created: admin@skillforge.com / admin123")


# Create the app instance
app = create_app()


if __name__ == "__main__":
    print("""
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║   🚀 Ai-tool v3 - AI-Powered Skills Assessment Platform      ║
║                                                               ║
║   Backend running on: http://127.0.0.1:5000                   ║
║                                                               ║
║   Features:                                                   ║
║   ├── Pool-based question system                              ║
║   ├── Certificate tracking                                    ║
║   ├── Progression rules with demotion/lock                    ║
║   └── Admin question pool management                          ║
║                                                               ║
║   Default Admin: admin@skillforge.com / admin123              ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
""")
    app.run(debug=True, port=5000)

