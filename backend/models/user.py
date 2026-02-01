"""
User model for authentication and profile management.
"""
from datetime import datetime
from db import db
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Enum
from sqlalchemy.orm import relationship
import enum


class UserRole(enum.Enum):
    """User roles."""
    CANDIDATE = "candidate"
    ADMIN = "admin"


class User(db.Model):
    """User model for both candidates and admins."""
    
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="candidate", nullable=False)  # 'candidate' or 'admin'
    
    # Progress tracking for candidates
    current_level = Column(String(50), default="Beginner")
    graduated = Column(Boolean, default=False)
    locked_until = Column(DateTime, nullable=True)  # Lock timestamp if failed
    is_on_retry = Column(Boolean, default=False)  # True if user failed and is on their second chance
    beginner_attempts_left = Column(Integer, default=2)  # Legacy field, kept for compatibility
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
    
    # Relationships
    assessments = relationship("Assessment", back_populates="user", cascade="all, delete-orphan")
    submissions = relationship("Submission", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User {self.email}>"
    
    def to_dict(self, include_progress=False):
        """Convert user to dictionary."""
        data = {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        
        if include_progress and self.role == "candidate":
            data.update({
                "current_level": self.current_level,
                "graduated": self.graduated,
                "locked_until": (self.locked_until.isoformat() + 'Z') if self.locked_until else None,
                "is_on_retry": self.is_on_retry,
                "beginner_attempts_left": self.beginner_attempts_left,
            })
        
        return data
    
    def is_locked(self):
        """Check if user is currently locked out."""
        if not self.locked_until:
            return False
        return datetime.utcnow() < self.locked_until
    
    def check_and_handle_lock_expiry(self):
        """
        Check if lock has expired and reset user to Beginner if so.
        Returns True if lock was expired and user was reset.
        """
        if not self.locked_until:
            return False
        
        if datetime.utcnow() >= self.locked_until:
            # Lock has expired - reset to Beginner with fresh state
            self.locked_until = None
            self.current_level = "Beginner"
            self.is_on_retry = False
            self.graduated = False
            return True
        
        return False
    
    def get_level_status(self, level: str) -> dict:
        """Get status for a specific level. Returns dict with score and status."""
        from config import Config
        from models.assessment import Assessment  # Import here to avoid circular import
        
        levels = Config.LEVELS
        current_idx = levels.index(self.current_level) if self.current_level in levels else 0
        level_idx = levels.index(level) if level in levels else -1
        
        if level_idx < 0:
            return {"score": 0, "status": "INVALID"}
        
        # Check completed assessments
        completed = Assessment.query.filter_by(
            user_id=self.id,
            level=level,
            status="PASSED"
        ).first()
        
        # Get the best score for this level
        best_assessment = Assessment.query.filter_by(
            user_id=self.id,
            level=level
        ).order_by(Assessment.score_percent.desc()).first()
        
        score = best_assessment.score_percent if best_assessment and best_assessment.score_percent else 0
        
        if completed:
            status = "COMPLETED"
        elif level_idx < current_idx:
            status = "AVAILABLE"
        elif level_idx == current_idx:
            status = "CURRENT"
        else:
            status = "LOCKED"
        
        return {"score": score, "status": status}

