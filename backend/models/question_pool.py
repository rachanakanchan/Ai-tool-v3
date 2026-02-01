"""
Question Pool models for pre-generated question database.

This stores a pool of pre-generated, verified questions that can be
randomly selected for user assessments. Questions are generated in
batches and verified before being added to the pool.
"""
from datetime import datetime
from db import db
from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, ForeignKey, Float
from sqlalchemy.orm import relationship


class QuestionPool(db.Model):
    """
    A pre-generated, verified coding question in the question pool.
    
    These questions are generated ahead of time by admins and stored
    for random selection during assessments. Each question tracks
    metrics like how often it's shown and success/failure rates.
    """
    
    __tablename__ = "question_pool"
    
    id = Column(Integer, primary_key=True)
    
    # Question categorization
    language = Column(String(20), nullable=False, index=True)  # 'python', 'sql', etc.
    level = Column(String(50), nullable=False, index=True)  # 'Beginner', 'Intermediate1', etc.
    
    # Question content
    function_name = Column(String(100), nullable=False)  # Expected function name
    title = Column(String(255), nullable=True)  # Short title/summary for avoiding duplicates
    question_text = Column(Text, nullable=False)  # Problem description
    
    # Sample I/O
    sample_input = Column(Text, nullable=False)
    sample_output = Column(Text, nullable=False)
    
    # Solution
    solution_code = Column(Text, nullable=False)
    
    # Verification status - MUST be True to be used in assessments
    verified = Column(Boolean, default=False, nullable=False)
    verification_output = Column(Text, nullable=True)  # Output from verification run
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Generation metadata
    generated_by = Column(String(50), default='langgraph_agent')  # Method used
    model_used = Column(String(50), nullable=True)  # e.g., 'gpt-4o-mini'
    batch_id = Column(String(100), nullable=True)  # To track which batch this came from
    
    # Active status - allows soft-delete/disable
    is_active = Column(Boolean, default=True, nullable=False)
    
    # =========================================================================
    # METRICS - Track difficulty and usage
    # =========================================================================
    times_shown = Column(Integer, default=0)  # How many times shown to users
    successful_count = Column(Integer, default=0)  # 70%+ score submissions
    partial_count = Column(Integer, default=0)  # 1-69% score submissions
    failed_count = Column(Integer, default=0)  # 0% score submissions
    
    # Calculated difficulty (updated on each submission)
    # Lower = easier, Higher = harder
    # Formula: failed_count / (successful_count + partial_count + failed_count) * 100
    difficulty_score = Column(Float, default=50.0)
    
    # Relationships
    test_cases = relationship(
        "QuestionPoolTestCase", 
        back_populates="question", 
        cascade="all, delete-orphan"
    )
    shown_to_users = relationship(
        "UserShownQuestions",
        back_populates="question",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self):
        return f"<QuestionPool {self.id}: {self.function_name} ({self.language}/{self.level})>"
    
    def to_dict(self, include_solution=False, include_metrics=False):
        """Convert to dictionary for API response."""
        data = {
            "id": self.id,
            "language": self.language,
            "level": self.level,
            "function": self.function_name,
            "title": self.title or self.function_name,
            "questionText": self.question_text,
            "sampleInput": self.sample_input,
            "sampleOutput": self.sample_output,
            "verified": self.verified,
            "isActive": self.is_active,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }
        
        if include_solution:
            data["solution"] = self.solution_code
            data["testCases"] = [tc.to_dict() for tc in self.test_cases]
        else:
            # Only include visible test cases
            data["visibleTestCases"] = [
                tc.to_dict() for tc in self.test_cases if tc.visible
            ]
        
        if include_metrics:
            data["metrics"] = {
                "timesShown": self.times_shown,
                "successfulCount": self.successful_count,
                "partialCount": self.partial_count,
                "failedCount": self.failed_count,
                "difficultyScore": round(self.difficulty_score, 2),
                "successRate": self._calculate_success_rate()
            }
        
        return data
    
    def _calculate_success_rate(self) -> float:
        """Calculate success rate as percentage."""
        total = self.successful_count + self.partial_count + self.failed_count
        if total == 0:
            return 0.0
        return round((self.successful_count / total) * 100, 2)
    
    def update_difficulty_score(self):
        """Recalculate difficulty score based on submission metrics."""
        total = self.successful_count + self.partial_count + self.failed_count
        if total == 0:
            self.difficulty_score = 50.0  # Default/unknown difficulty
        else:
            # Weight: failed = 1.0, partial = 0.5, success = 0
            # Higher score = more difficult
            weighted_failures = self.failed_count + (self.partial_count * 0.5)
            self.difficulty_score = (weighted_failures / total) * 100
    
    def record_submission(self, score_percent: int):
        """
        Record a submission result and update metrics.
        
        Args:
            score_percent: The submission score (0-100)
        """
        if score_percent >= 70:
            self.successful_count += 1
        elif score_percent > 0:
            self.partial_count += 1
        else:
            self.failed_count += 1
        
        self.update_difficulty_score()
    
    def increment_shown(self):
        """Increment the times_shown counter."""
        self.times_shown += 1


class QuestionPoolTestCase(db.Model):
    """
    Test case for a question pool question.
    """
    
    __tablename__ = "question_pool_test_cases"
    
    id = Column(Integer, primary_key=True)
    question_id = Column(Integer, ForeignKey("question_pool.id"), nullable=False, index=True)
    
    input_value = Column(Text, nullable=False)  # JSON-serialized input
    expected_output = Column(Text, nullable=False)  # Expected output
    visible = Column(Boolean, default=False)  # Whether shown to candidate
    
    # Relationship
    question = relationship("QuestionPool", back_populates="test_cases")
    
    def __repr__(self):
        return f"<QuestionPoolTestCase for Q{self.question_id}>"
    
    def to_dict(self):
        """Convert to dictionary."""
        return {
            "input": self.input_value,
            "output": self.expected_output,
            "visible": self.visible
        }


class UserShownQuestions(db.Model):
    """
    Tracks which questions from the pool have been shown to each user.
    
    This enables excluding previously shown questions on retakes,
    ensuring users don't see the same questions repeatedly.
    """
    
    __tablename__ = "user_shown_questions"
    
    id = Column(Integer, primary_key=True)
    
    # User who was shown the question
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Question that was shown
    question_pool_id = Column(Integer, ForeignKey("question_pool.id"), nullable=False, index=True)
    
    # Assessment context
    assessment_id = Column(Integer, ForeignKey("assessments.id"), nullable=True)
    language = Column(String(20), nullable=False)
    level = Column(String(50), nullable=False)
    
    # When it was shown
    shown_at = Column(DateTime, default=datetime.utcnow)
    
    # Submission result (updated after assessment completion)
    submission_score = Column(Integer, nullable=True)  # 0-100
    submission_result = Column(String(20), nullable=True)  # 'successful', 'partial', 'failed'
    
    # Relationships
    user = relationship("User", backref="shown_questions")
    question = relationship("QuestionPool", back_populates="shown_to_users")
    assessment = relationship("Assessment", backref="shown_questions")
    
    def __repr__(self):
        return f"<UserShownQuestions user={self.user_id} question={self.question_pool_id}>"
    
    def to_dict(self):
        """Convert to dictionary."""
        return {
            "id": self.id,
            "userId": self.user_id,
            "questionPoolId": self.question_pool_id,
            "language": self.language,
            "level": self.level,
            "shownAt": self.shown_at.isoformat() if self.shown_at else None,
            "submissionScore": self.submission_score,
            "submissionResult": self.submission_result
        }
    
    def record_result(self, score_percent: int):
        """
        Record the submission result for this shown question.
        
        Args:
            score_percent: The submission score (0-100)
        """
        self.submission_score = score_percent
        
        if score_percent >= 70:
            self.submission_result = 'successful'
        elif score_percent > 0:
            self.submission_result = 'partial'
        else:
            self.submission_result = 'failed'

