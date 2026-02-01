"""
Database setup and session management for Ai-tool v2.
"""
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all models."""
    pass


# Create the SQLAlchemy instance
db = SQLAlchemy(model_class=Base)


def init_db(app):
    """Initialize the database with the Flask app."""
    db.init_app(app)
    
    with app.app_context():
        # Import models to register them (V3: pool-based system)
        from models import User, Assessment, Submission, QuestionPool, QuestionPoolTestCase, Certificate
        
        # Create all tables
        db.create_all()
        
        # Create default admin if not exists
        _create_default_admin()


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

