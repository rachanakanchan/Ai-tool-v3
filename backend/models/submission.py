"""
Submission model for individual question answers.
"""
from datetime import datetime
from db import db
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship


class Submission(db.Model):
    """
    A submission for a single question within an assessment.
    """
    
    __tablename__ = "submissions"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    assessment_id = Column(Integer, ForeignKey("assessments.id"), index=True, nullable=False)
    question_id = Column(Integer, nullable=True)  # Legacy field, no longer uses FK
    
    # Question reference (in case question is deleted)
    question_index = Column(Integer, nullable=False)
    
    # Submitted code
    code = Column(Text, nullable=False)
    
    # Results
    passed = Column(Boolean, default=False)
    passed_test_cases = Column(Integer, default=0)
    total_test_cases = Column(Integer, default=0)
    score_percent = Column(Integer, default=0)
    
    # Execution details
    execution_output = Column(Text, nullable=True)
    execution_error = Column(Text, nullable=True)
    execution_time_ms = Column(Integer, nullable=True)
    
    # Timestamp
    submitted_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="submissions")
    assessment = relationship("Assessment", back_populates="submissions")
    
    def __repr__(self):
        return f"<Submission {self.id} - Q{self.question_index}>"
    
    def to_dict(self):
        """Convert to dictionary."""
        return {
            "id": self.id,
            "questionIndex": self.question_index,
            "passed": self.passed,
            "passedTestCases": self.passed_test_cases,
            "totalTestCases": self.total_test_cases,
            "scorePercent": self.score_percent,
            "executionTimeMs": self.execution_time_ms,
            "submittedAt": self.submitted_at.isoformat() if self.submitted_at else None,
        }

