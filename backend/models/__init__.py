"""
Database models for Ai-tool v3.

V3 uses pool-based question system with:
- QuestionPool: Pre-generated questions by admin
- QuestionPoolTestCase: Test cases for pool questions
- UserShownQuestions: Tracks which questions shown to each user
- Certificate: Tracks user achievements
"""
from models.user import User
from models.assessment import Assessment
from models.submission import Submission
from models.question_pool import QuestionPool, QuestionPoolTestCase, UserShownQuestions
from models.certificate import Certificate

__all__ = [
    "User",
    "Assessment",
    "Submission",
    "QuestionPool",
    "QuestionPoolTestCase",
    "UserShownQuestions",
    "Certificate",
]

