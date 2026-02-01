"""
Assessment model for tracking level attempts.
"""
from datetime import datetime
from db import db
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship


class Assessment(db.Model):
    """
    An assessment attempt for a specific level.
    Each time a user attempts a level, a new assessment record is created.
    """
    
    __tablename__ = "assessments"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    question_set_id = Column(Integer, nullable=True)  # Legacy field, no longer uses FK
    
    # Assessment details
    language = Column(String(20), nullable=False)  # 'python' or 'sql'
    level = Column(String(50), nullable=False)
    
    # Results
    status = Column(String(32), default="IN_PROGRESS")  # IN_PROGRESS, PASSED, FAILED
    score_percent = Column(Integer, nullable=True)
    passed_questions = Column(Integer, default=0)
    total_questions = Column(Integer, default=5)
    
    # Timing
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    
    # Progression
    next_level = Column(String(50), nullable=True)  # Set after completion
    
    # Relationships
    user = relationship("User", back_populates="assessments")
    submissions = relationship("Submission", back_populates="assessment", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Assessment {self.user_id}:{self.level} - {self.status}>"
    
    def to_dict(self, include_submissions=False):
        """Convert to dictionary."""
        data = {
            "id": self.id,
            "language": self.language,
            "level": self.level,
            "status": self.status,
            "scorePercent": self.score_percent,
            "passedQuestions": self.passed_questions,
            "totalQuestions": self.total_questions,
            "startedAt": self.started_at.isoformat() if self.started_at else None,
            "completedAt": self.completed_at.isoformat() if self.completed_at else None,
            "durationSeconds": self.duration_seconds,
            "nextLevel": self.next_level,
        }
        
        if include_submissions:
            data["submissions"] = [s.to_dict() for s in self.submissions]
        
        return data
    
    def calculate_score(self):
        """Calculate and update score based on submissions."""
        if not self.submissions:
            return 0
        
        total_tests = 0
        passed_tests = 0
        
        for sub in self.submissions:
            total_tests += sub.total_test_cases
            passed_tests += sub.passed_test_cases
        
        if total_tests == 0:
            return 0
        
        self.score_percent = round((passed_tests / total_tests) * 100)
        self.passed_questions = sum(1 for s in self.submissions if s.passed)
        
        return self.score_percent
    
    def complete(self, passed: bool):
        """Mark assessment as complete and set next level."""
        from config import Config
        
        self.status = "PASSED" if passed else "FAILED"
        self.completed_at = datetime.utcnow()
        
        if self.started_at:
            self.duration_seconds = int((self.completed_at - self.started_at).total_seconds())
        
        # Determine next level
        levels = Config.LEVELS
        try:
            current_idx = levels.index(self.level)
            if passed and current_idx < len(levels) - 1:
                self.next_level = levels[current_idx + 1]
            elif passed:
                self.next_level = None  # Graduated
            else:
                # On failure, stay at current or go back
                self.next_level = self.level
        except ValueError:
            self.next_level = "Beginner"

