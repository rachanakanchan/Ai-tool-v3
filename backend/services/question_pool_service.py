"""
Question Pool Service for selecting random questions for assessments.

Handles:
- Selecting random questions from the pool
- Excluding previously shown questions
- Recording which questions are shown to users
- Updating question metrics after submissions
"""
import logging
import random
from datetime import datetime
from typing import List, Optional, Tuple
from db import db
from models import QuestionPool, QuestionPoolTestCase, UserShownQuestions

logger = logging.getLogger(__name__)


class QuestionPoolService:
    """
    Service for managing question selection from the pool.
    """
    
    def __init__(self):
        self.questions_per_assessment = 5
    
    def get_pool_status(self, language: str, level: str) -> dict:
        """
        Get the status of the question pool for a language/level.
        
        Returns:
            dict with counts and readiness status
        """
        verified_count = QuestionPool.query.filter_by(
            language=language,
            level=level,
            verified=True,
            is_active=True
        ).count()
        
        return {
            "verifiedCount": verified_count,
            "isReady": verified_count >= self.questions_per_assessment,
            "minRequired": self.questions_per_assessment
        }
    
    def select_questions_for_user(
        self,
        user_id: int,
        language: str,
        level: str,
        count: int = 5
    ) -> Tuple[List[QuestionPool], List[int]]:
        """
        Select random questions from the pool for a user.
        
        Excludes questions the user has already seen in this level.
        
        Args:
            user_id: The user's ID
            language: Programming language
            level: Difficulty level
            count: Number of questions to select (default 5)
            
        Returns:
            Tuple of (list of QuestionPool objects, list of excluded question IDs)
        """
        # Get all verified, active questions for this language/level
        all_questions = QuestionPool.query.filter_by(
            language=language,
            level=level,
            verified=True,
            is_active=True
        ).all()
        
        if not all_questions:
            logger.warning(f"No questions in pool for {language}/{level}")
            return [], []
        
        # Get questions the user has already seen for this level
        seen_records = UserShownQuestions.query.filter_by(
            user_id=user_id,
            language=language,
            level=level
        ).all()
        seen_question_ids = {r.question_pool_id for r in seen_records}
        
        # Filter out seen questions
        available_questions = [q for q in all_questions if q.id not in seen_question_ids]
        
        logger.info(
            f"Question pool for {language}/{level}: "
            f"{len(all_questions)} total, {len(seen_question_ids)} seen, "
            f"{len(available_questions)} available"
        )
        
        # If not enough unseen questions, use all questions (allow repeats)
        if len(available_questions) < count:
            logger.warning(
                f"User {user_id} has seen {len(seen_question_ids)}/{len(all_questions)} questions. "
                f"Selecting from all questions to fill {count} slots."
            )
            # Prioritize unseen, then randomly fill from seen
            selected = available_questions.copy()
            remaining_count = count - len(selected)
            
            if remaining_count > 0:
                seen_questions = [q for q in all_questions if q.id in seen_question_ids]
                random.shuffle(seen_questions)
                selected.extend(seen_questions[:remaining_count])
        else:
            # Randomly select from available questions
            selected = random.sample(available_questions, min(count, len(available_questions)))
        
        return selected, list(seen_question_ids)
    
    def record_questions_shown(
        self,
        user_id: int,
        questions: List[QuestionPool],
        assessment_id: int,
        language: str,
        level: str
    ) -> List[UserShownQuestions]:
        """
        Record that questions were shown to a user.
        
        Args:
            user_id: The user's ID
            questions: List of QuestionPool objects that were shown
            assessment_id: The assessment ID
            language: Programming language
            level: Difficulty level
            
        Returns:
            List of created UserShownQuestions records
        """
        records = []
        
        for question in questions:
            # Increment the times_shown counter
            question.increment_shown()
            
            # Create record of showing
            record = UserShownQuestions(
                user_id=user_id,
                question_pool_id=question.id,
                assessment_id=assessment_id,
                language=language,
                level=level,
                shown_at=datetime.utcnow()
            )
            db.session.add(record)
            records.append(record)
        
        return records
    
    def record_submission_result(
        self,
        user_id: int,
        question_pool_id: int,
        assessment_id: int,
        score_percent: int
    ):
        """
        Record the result of a submission for a question.
        
        Updates:
        - UserShownQuestions record with the result
        - QuestionPool metrics (successful/partial/failed counts)
        
        Args:
            user_id: The user's ID
            question_pool_id: The question pool ID
            assessment_id: The assessment ID
            score_percent: The submission score (0-100)
        """
        # Update the shown record
        shown_record = UserShownQuestions.query.filter_by(
            user_id=user_id,
            question_pool_id=question_pool_id,
            assessment_id=assessment_id
        ).first()
        
        if shown_record:
            shown_record.record_result(score_percent)
        
        # Update the question metrics
        question = QuestionPool.query.get(question_pool_id)
        if question:
            question.record_submission(score_percent)
        
        logger.info(
            f"Recorded submission for Q{question_pool_id}: "
            f"score={score_percent}%, result={shown_record.submission_result if shown_record else 'N/A'}"
        )
    
    def get_user_question_history(
        self,
        user_id: int,
        language: Optional[str] = None,
        level: Optional[str] = None
    ) -> List[dict]:
        """
        Get the question history for a user.
        
        Args:
            user_id: The user's ID
            language: Optional filter by language
            level: Optional filter by level
            
        Returns:
            List of question history records
        """
        query = UserShownQuestions.query.filter_by(user_id=user_id)
        
        if language:
            query = query.filter_by(language=language)
        if level:
            query = query.filter_by(level=level)
        
        records = query.order_by(UserShownQuestions.shown_at.desc()).all()
        
        return [r.to_dict() for r in records]
    
    def questions_to_assessment_format(
        self,
        questions: List[QuestionPool],
        question_index_start: int = 0
    ) -> List[dict]:
        """
        Convert QuestionPool objects to the format expected by assessments.
        
        This creates a format compatible with the existing frontend.
        
        Args:
            questions: List of QuestionPool objects
            question_index_start: Starting index for question numbering
            
        Returns:
            List of question dicts in assessment format
        """
        formatted = []
        
        for i, q in enumerate(questions):
            formatted.append({
                "id": q.id,  # Use pool ID for reference
                "index": question_index_start + i,
                "function": q.function_name,
                "questionText": q.question_text,
                "sampleInput": q.sample_input,
                "sampleOutput": q.sample_output,
                "verified": q.verified,
                "visibleTestCases": [
                    tc.to_dict() for tc in q.test_cases if tc.visible
                ],
                # Pool-specific reference
                "poolQuestionId": q.id
            })
        
        return formatted


# Singleton instance
question_pool_service = QuestionPoolService()

