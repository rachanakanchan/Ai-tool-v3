"""
Assessment routes: start, submit, complete assessments.

V3: Uses pre-generated question pool for faster assessment start.
Legacy tables removed - pool-based system only.
"""
import json
import logging
import uuid
from datetime import datetime
from flask import request, jsonify, g, Response, stream_with_context
from routes import assessments_bp
from db import db
from models import (
    Assessment, Submission, User,
    QuestionPool, QuestionPoolTestCase, UserShownQuestions
)
from utils.decorators import token_required
from services.evaluator import Evaluator
from services.code_executor import CodeExecutor
from services.question_generator import QuestionGeneratorService, get_fallback_questions
from services.generation_logger import generation_logger
from services.question_pool_service import question_pool_service
from config import get_config

logger = logging.getLogger(__name__)


def save_questions_to_db(user, language, level, result):
    """
    Save generated questions to the pool and create assessment.
    V3: Uses pool-based system instead of legacy question sets.
    
    Returns dict with assessment_id and pool_question_ids on success, None on failure.
    """
    try:
        questions_data = result.get('questions', [])
        if not questions_data or len(questions_data) < 5:
            logger.warning(f"Not enough questions to save: {len(questions_data)}")
            return None
        
        pool_questions = []
        
        # Save questions to the pool
        for i, q in enumerate(questions_data[:5]):
            pool_question = QuestionPool(
                language=language,
                level=level,
                function_name=q.get('function_name', f'solution_{i}'),
                title=q.get('title') or q.get('function_name', f'Question {i+1}'),
                question_text=q.get('question_text', q.get('question', '')),
                sample_input=q.get('sample_input', ''),
                sample_output=q.get('sample_output', ''),
                solution_code=q.get('solution', ''),
                verified=q.get('verified', False),
                is_active=True,
                generated_by='streaming'
            )
            db.session.add(pool_question)
            db.session.flush()
            
            # Add test cases
            for tc in q.get('test_cases', []):
                test_case = QuestionPoolTestCase(
                    question_id=pool_question.id,
                    input_value=str(tc.get('input', '')),
                    expected_output=str(tc.get('output', tc.get('expected_output', ''))),
                    visible=tc.get('visible', False)
                )
                db.session.add(test_case)
            
            pool_questions.append(pool_question)
        
        db.session.flush()
        
        # Create assessment (pool-based, no question_set_id)
        assessment = Assessment(
            user_id=user.id,
            question_set_id=None,
            language=language,
            level=level,
            status="IN_PROGRESS",
            total_questions=len(pool_questions),
            started_at=datetime.utcnow()
        )
        db.session.add(assessment)
        db.session.flush()
        
        # Record which questions were shown to this user
        question_pool_service.record_questions_shown(
            user_id=user.id,
            questions=pool_questions,
            assessment_id=assessment.id,
            language=language,
            level=level
        )
        
        db.session.commit()
        
        logger.info(f"✅ Saved {len(pool_questions)} questions to pool for {user.email}")
        
        return {
            "assessment_id": assessment.id,
            "pool_question_ids": [q.id for q in pool_questions]
        }
        
    except Exception as e:
        logger.error(f"Failed to save questions to pool: {e}")
        db.session.rollback()
        return None


@assessments_bp.route('/start', methods=['POST'])
@token_required
def start_assessment():
    """
    Start a new assessment using questions from the pre-generated pool.
    
    V3 Flow:
    1. Check if question pool has enough questions for this level
    2. Select 5 random questions, excluding ones the user has already seen
    3. Record which questions are shown to the user
    4. Create assessment and return questions immediately (no waiting!)
    
    Falls back to on-the-fly generation if pool is empty.
    
    Body: { language, level }
    """
    user = g.current_user
    
    if user.role != 'candidate':
        return jsonify({
            "success": False,
            "error": "Only candidates can take assessments"
        }), 403
    
    # Check and handle lock expiry - resets user to Beginner if lock expired
    if user.check_and_handle_lock_expiry():
        db.session.commit()
        logger.info(f"Lock expired for {user.email}, reset to Beginner")
    
    # Check if user is currently locked
    if user.is_locked():
        return jsonify({
            "success": False,
            "error": "You are currently locked out. Please try again after the lock period.",
            "locked_until": (user.locked_until.isoformat() + 'Z') if user.locked_until else None
        }), 403
    
    data = request.get_json() or {}
    language = (data.get('language') or 'python').lower()
    level = data.get('level') or user.current_level
    
    config = get_config()
    
    # Validate inputs
    if language not in config.LANGUAGES:
        return jsonify({
            "success": False,
            "error": f"Invalid language. Use: {config.LANGUAGES}"
        }), 400
    
    if level not in config.LEVELS:
        return jsonify({
            "success": False,
            "error": f"Invalid level. Use: {config.LEVELS}"
        }), 400
    
    # Validate level access
    level_idx = config.LEVELS.index(level) if level in config.LEVELS else -1
    current_idx = config.LEVELS.index(user.current_level) if user.current_level in config.LEVELS else 0
    
    if level_idx > current_idx and not user.graduated:
        return jsonify({
            "success": False,
            "error": f"You must complete {user.current_level} first"
        }), 403
    
    # Check for existing in-progress assessment
    existing = Assessment.query.filter_by(
        user_id=user.id,
        level=level,
        status="IN_PROGRESS"
    ).first()
    
    if existing:
        # Return existing assessment with its questions
        # Check if this assessment uses pool questions
        shown_questions = UserShownQuestions.query.filter_by(
            user_id=user.id,
            assessment_id=existing.id
        ).all()
        
        if shown_questions:
            # Get pool questions
            pool_question_ids = [sq.question_pool_id for sq in shown_questions]
            pool_questions = QuestionPool.query.filter(
                QuestionPool.id.in_(pool_question_ids)
            ).all()
            
            # Sort by the order they were shown
            id_to_question = {q.id: q for q in pool_questions}
            ordered_questions = [id_to_question[pid] for pid in pool_question_ids if pid in id_to_question]
            
            return jsonify({
                "success": True,
                "assessment": existing.to_dict(),
                "questions": question_pool_service.questions_to_assessment_format(ordered_questions),
                "source": "pool",
                "message": "Resuming existing assessment"
            }), 200
        else:
            # No pool questions found for this assessment - this shouldn't happen in V3
            # Return error so user can start a fresh assessment
            return jsonify({
                "success": False,
                "error": "Assessment data not found. Please start a new assessment."
            }), 400
    
    # =========================================================================
    # CHECK QUESTION POOL STATUS
    # =========================================================================
    pool_status = question_pool_service.get_pool_status(language, level)
    
    if pool_status["isReady"]:
        # =====================================================================
        # V3: SELECT FROM PRE-GENERATED POOL (Fast!)
        # =====================================================================
        logger.info(f"🚀 Selecting questions from pool for {user.email} - {language}/{level}")
        
        # Select random questions, excluding previously seen
        selected_questions, excluded_ids = question_pool_service.select_questions_for_user(
            user_id=user.id,
            language=language,
            level=level,
            count=5
        )
        
        if len(selected_questions) < 5:
            logger.warning(f"Only {len(selected_questions)} questions available in pool")
            # Fall through to fallback generation
        else:
            # Create assessment (no question_set_id for pool-based assessments)
            assessment = Assessment(
                user_id=user.id,
                question_set_id=None,  # Not using GeneratedQuestionSet
                language=language,
                level=level,
                status="IN_PROGRESS",
                total_questions=5,
                started_at=datetime.utcnow()
            )
            db.session.add(assessment)
            db.session.flush()
            
            # Record which questions were shown
            question_pool_service.record_questions_shown(
                user_id=user.id,
                questions=selected_questions,
                assessment_id=assessment.id,
                language=language,
                level=level
            )
            
            db.session.commit()
            
            # Format questions for frontend
            formatted_questions = question_pool_service.questions_to_assessment_format(selected_questions)
            
            logger.info(f"✅ Assessment started from pool: {user.email} - {language}/{level} with {len(selected_questions)} questions")
            
            return jsonify({
                "success": True,
                "assessment": assessment.to_dict(),
                "questions": formatted_questions,
                "source": "pool",
                "poolStats": {
                    "totalInPool": pool_status["verifiedCount"],
                    "previouslySeen": len(excluded_ids),
                    "selectedCount": len(selected_questions)
                }
            }), 201
    
    # =========================================================================
    # FALLBACK: Pool not ready, use fallback questions (saved to pool)
    # =========================================================================
    logger.warning(f"⚠️ Question pool not ready for {language}/{level}. Using fallback questions.")
    
    fallback_questions = get_fallback_questions(language, level)
    
    if not fallback_questions:
        return jsonify({
            "success": False,
            "error": f"No questions available for {language}/{level}. Please contact an admin to generate questions."
        }), 503
    
    # Save fallback questions to the pool
    pool_questions = []
    for i, q in enumerate(fallback_questions[:5]):
        pool_question = QuestionPool(
            language=language,
            level=level,
            function_name=q.get('function_name', f'solution_{i}'),
            title=q.get('title') or q.get('function_name', f'Question {i+1}'),
            question_text=q.get('question_text', ''),
            sample_input=q.get('sample_input', ''),
            sample_output=q.get('sample_output', ''),
            solution_code=q.get('solution', ''),
            verified=True,
            is_active=True,
            generated_by='fallback'
        )
        db.session.add(pool_question)
        db.session.flush()
        
        for tc in q.get('test_cases', []):
            test_case = QuestionPoolTestCase(
                question_id=pool_question.id,
                input_value=str(tc.get('input', '')),
                expected_output=str(tc.get('output', '')),
                visible=tc.get('visible', False)
            )
            db.session.add(test_case)
        
        pool_questions.append(pool_question)
    
    db.session.flush()
    
    # Create assessment (pool-based)
    assessment = Assessment(
        user_id=user.id,
        question_set_id=None,
        language=language,
        level=level,
        status="IN_PROGRESS",
        total_questions=len(pool_questions),
        started_at=datetime.utcnow()
    )
    db.session.add(assessment)
    db.session.flush()
    
    # Record which questions were shown
    question_pool_service.record_questions_shown(
        user_id=user.id,
        questions=pool_questions,
        assessment_id=assessment.id,
        language=language,
        level=level
    )
    
    db.session.commit()
    
    logger.info(f"✅ Assessment started with fallback questions (added to pool)")
    
    # Format questions for response
    formatted_questions = question_pool_service.questions_to_assessment_format(pool_questions)
    
    return jsonify({
        "success": True,
        "assessment": assessment.to_dict(),
        "questions": formatted_questions,
        "source": "fallback",
        "warning": "Using fallback questions. Admin should generate question pool."
    }), 201


@assessments_bp.route('/generate-stream', methods=['POST'])
@token_required
def generate_stream():
    """
    Start assessment generation with Server-Sent Events (SSE) for real-time progress.
    
    Uses LangGraph ReAct agent to:
    - Generate verified coding questions
    - Self-correct on failures
    - Learn from past mistakes
    
    API cost protection via MAX_AGENT_STEPS config.
    
    Body: { language, level }
    """
    import threading
    import queue
    
    user = g.current_user
    
    if user.role != 'candidate':
        return jsonify({"success": False, "error": "Only candidates can take assessments"}), 403
    
    # Check and handle lock expiry - resets user to Beginner if lock expired
    if user.check_and_handle_lock_expiry():
        db.session.commit()
        logger.info(f"Lock expired for {user.email}, reset to Beginner")
    
    # Check if user is currently locked
    if user.is_locked():
        return jsonify({
            "success": False,
            "error": "You are currently locked out. Please try again after the lock period.",
            "locked_until": (user.locked_until.isoformat() + 'Z') if user.locked_until else None
        }), 403
    
    data = request.get_json() or {}
    language = (data.get('language') or 'python').lower()
    level = data.get('level') or user.current_level
    
    config = get_config()
    
    # Validate
    if language not in config.LANGUAGES:
        return jsonify({"success": False, "error": f"Invalid language"}), 400
    if level not in config.LEVELS:
        return jsonify({"success": False, "error": f"Invalid level"}), 400
    
    # Create session for progress tracking
    session_id = str(uuid.uuid4())
    generation_logger.create_session(session_id, user.email, language, level)
    
    # Shared state for thread communication
    result_holder = {"result": None, "error": None, "done": False}
    
    def run_agent():
        """Run the LangGraph agent in a background thread."""
        try:
            generator = QuestionGeneratorService(session_id=session_id)
            result = generator.generate_for_user(
                user_email=user.email,
                language=language,
                level=level
            )
            result_holder["result"] = result
        except Exception as e:
            logger.error(f"Agent thread error: {e}")
            result_holder["error"] = str(e)
            generation_logger.log_error(session_id, str(e))
        finally:
            result_holder["done"] = True
    
    def generate_events():
        """Generator function for SSE events - reads from event queue."""
        import time
        
        def send_event(event_type, data):
            event = {"type": event_type, "timestamp": datetime.now().isoformat(), "data": data}
            return f"data: {json.dumps(event)}\n\n"
        
        try:
            # Start the agent in a background thread
            agent_thread = threading.Thread(target=run_agent, daemon=True)
            agent_thread.start()
            
            # Stream events from the generation logger queue
            session = generation_logger._sessions.get(session_id)
            if not session:
                yield send_event("ERROR", {"error": "Session not found"})
                return
            
            event_queue = session["events"]
            timeout_count = 0
            max_timeout = 120  # 2 minutes max
            
            while True:
                try:
                    # Try to get an event from the queue
                    event = event_queue.get(timeout=1.0)
                    timeout_count = 0  # Reset on successful event
                    
                    # Send the event to client
                    yield f"data: {json.dumps(event)}\n\n"
                    
                    # Check for completion
                    if event.get("type") == "COMPLETE":
                        # Wait for result
                        agent_thread.join(timeout=5)
                        if result_holder.get("result"):
                            result = result_holder["result"]
                            
                            # Save questions to pool so /run can access them
                            save_result = save_questions_to_db(user, language, level, result)
                            if save_result:
                                result["assessment_id"] = save_result.get("assessment_id")
                                result["pool_question_ids"] = save_result.get("pool_question_ids")
                            
                            yield f"data: {json.dumps({'type': 'RESULT', 'data': result})}\n\n"
                        break
                    
                    if event.get("type") == "ERROR":
                        break
                        
                except queue.Empty:
                    timeout_count += 1
                    
                    # Send heartbeat
                    yield send_event("HEARTBEAT", {"elapsed": timeout_count})
                    
                    # Check if thread is done
                    if result_holder["done"]:
                        if result_holder.get("error"):
                            yield send_event("ERROR", {"error": result_holder["error"]})
                        elif result_holder.get("result"):
                            # Agent finished but didn't send COMPLETE event
                            result = result_holder["result"]
                            questions = result.get("questions", [])
                            elapsed = result.get("metadata", {}).get("generation_time_seconds", 0)
                            yield send_event("COMPLETE", {"questions_count": len(questions), "total_time": elapsed})
                            
                            # Save questions to pool so /run can access them
                            save_result = save_questions_to_db(user, language, level, result)
                            if save_result:
                                result["assessment_id"] = save_result.get("assessment_id")
                                result["pool_question_ids"] = save_result.get("pool_question_ids")
                            
                            yield f"data: {json.dumps({'type': 'RESULT', 'data': result})}\n\n"
                        break
                    
                    # Timeout check
                    if timeout_count >= max_timeout:
                        yield send_event("ERROR", {"error": "Generation timed out"})
                        break
            
        except Exception as e:
            logger.error(f"Generation stream error: {e}")
            yield send_event("ERROR", {"error": str(e)})
        
        finally:
            generation_logger.cleanup_session(session_id)
    
    return Response(
        stream_with_context(generate_events()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no'
        }
    )


@assessments_bp.route('/progress/<session_id>', methods=['GET'])
def get_progress_stream(session_id):
    """
    Get SSE stream for an existing generation session.
    
    Use this to connect to a session that's already started.
    """
    def generate_events():
        for event in generation_logger.get_events_stream(session_id):
            event_data = json.dumps(event)
            yield f"data: {event_data}\n\n"
            
            if event.get("type") in ("COMPLETE", "ERROR"):
                break
    
    return Response(
        stream_with_context(generate_events()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no'
        }
    )


@assessments_bp.route('/<int:assessment_id>/run', methods=['POST'])
@token_required
def run_code(assessment_id):
    """
    Run code against test cases without submitting.
    
    Supports both pool-based and legacy assessments.
    
    Body: { questionIndex, code, poolQuestionId? }
    """
    user = g.current_user
    
    assessment = Assessment.query.get(assessment_id)
    if not assessment or assessment.user_id != user.id:
        return jsonify({
            "success": False,
            "error": "Assessment not found"
        }), 404
    
    if assessment.status != "IN_PROGRESS":
        return jsonify({
            "success": False,
            "error": "Assessment is already completed"
        }), 400
    
    data = request.get_json() or {}
    question_index = data.get('questionIndex', 0)
    code = data.get('code', '')
    pool_question_id = data.get('poolQuestionId')  # For pool-based assessments
    
    if not code.strip():
        return jsonify({
            "success": False,
            "error": "No code provided"
        }), 400
    
    # Determine if this is a pool-based or legacy assessment
    function_name = None
    test_cases = []
    
    if pool_question_id:
        # Pool-based: get question from pool
        pool_question = QuestionPool.query.get(pool_question_id)
        if not pool_question:
            return jsonify({
                "success": False,
                "error": "Question not found in pool"
            }), 404
        
        function_name = pool_question.function_name
        test_cases = [tc.to_dict() for tc in pool_question.test_cases if tc.visible]
    
    elif assessment.question_set_id:
        # Legacy assessments no longer supported
        return jsonify({
            "success": False,
            "error": "Legacy assessment format not supported. Please start a new assessment."
        }), 400
    
    else:
        # Pool-based but no poolQuestionId provided - look up by index
        shown_questions = UserShownQuestions.query.filter_by(
            user_id=user.id,
            assessment_id=assessment_id
        ).all()
        
        if question_index < len(shown_questions):
            pool_question = QuestionPool.query.get(shown_questions[question_index].question_pool_id)
            if pool_question:
                function_name = pool_question.function_name
                test_cases = [tc.to_dict() for tc in pool_question.test_cases if tc.visible]
    
    if not function_name:
        return jsonify({
            "success": False,
            "error": "Could not find question"
        }), 404
    
    # Run against visible test cases only
    executor = CodeExecutor()
    
    passed, total, results = executor.run_all_test_cases(
        code=code,
        function_name=function_name,
        test_cases=test_cases,
        language=assessment.language
    )
    
    return jsonify({
        "success": True,
        "passed": passed,
        "total": total,
        "results": results
    }), 200


@assessments_bp.route('/<int:assessment_id>/run-custom', methods=['POST'])
@token_required
def run_custom(assessment_id):
    """
    Run code with custom input without submitting.
    
    Supports both pool-based and legacy assessments.
    
    Body: { questionIndex, code, custom_input, poolQuestionId? }
    """
    user = g.current_user
    
    assessment = Assessment.query.get(assessment_id)
    if not assessment or assessment.user_id != user.id:
        return jsonify({
            "success": False,
            "error": "Assessment not found"
        }), 404
    
    if assessment.status != "IN_PROGRESS":
        return jsonify({
            "success": False,
            "error": "Assessment is already completed"
        }), 400
    
    data = request.get_json() or {}
    question_index = data.get('questionIndex', 0)
    code = data.get('code', '')
    custom_input = data.get('custom_input', [])
    pool_question_id = data.get('poolQuestionId')
    
    if not code.strip():
        return jsonify({
            "success": False,
            "error": "No code provided"
        }), 400
    
    # Determine the function name
    function_name = None
    
    if pool_question_id:
        pool_question = QuestionPool.query.get(pool_question_id)
        if pool_question:
            function_name = pool_question.function_name
    elif assessment.question_set_id:
        # Legacy assessments no longer supported
        return jsonify({
            "success": False,
            "error": "Legacy assessment format not supported. Please start a new assessment."
        }), 400
    else:
        # Pool-based: look up by index
        shown_questions = UserShownQuestions.query.filter_by(
            user_id=user.id,
            assessment_id=assessment_id
        ).all()
        
        if question_index < len(shown_questions):
            pool_question = QuestionPool.query.get(shown_questions[question_index].question_pool_id)
            if pool_question:
                function_name = pool_question.function_name
    
    if not function_name:
        return jsonify({
            "success": False,
            "error": "Could not find question"
        }), 404
    
    # Execute with custom input
    executor = CodeExecutor()
    input_str = str(custom_input) if isinstance(custom_input, list) else str(custom_input)
    
    try:
        result = executor.execute_python(code, function_name, input_str)
        if result.get("error"):
            return jsonify({
                "success": False,
                "error": result["error"]
            }), 200
        
        return jsonify({
            "success": True,
            "output": result.get("output", "")
        }), 200
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 400


@assessments_bp.route('/<int:assessment_id>/submit-question', methods=['POST'])
@token_required
def submit_question(assessment_id):
    """
    Submit answer for a single question.
    
    Supports both pool-based and legacy assessments.
    Updates question metrics for pool questions.
    
    Body: { questionIndex, code, poolQuestionId? }
    """
    user = g.current_user
    
    assessment = Assessment.query.get(assessment_id)
    if not assessment or assessment.user_id != user.id:
        return jsonify({
            "success": False,
            "error": "Assessment not found"
        }), 404
    
    if assessment.status != "IN_PROGRESS":
        return jsonify({
            "success": False,
            "error": "Assessment is already completed"
        }), 400
    
    data = request.get_json() or {}
    question_index = data.get('questionIndex', 0)
    code = data.get('code', '')
    pool_question_id = data.get('poolQuestionId')  # For pool-based assessments
    
    # Determine if this is a pool-based or legacy assessment
    function_name = None
    test_cases = []
    question_id = None
    is_pool_question = False
    
    if pool_question_id:
        # Pool-based: get question from pool
        pool_question = QuestionPool.query.get(pool_question_id)
        if not pool_question:
            return jsonify({
                "success": False,
                "error": "Question not found in pool"
            }), 404
        
        function_name = pool_question.function_name
        test_cases = [tc.to_dict() for tc in pool_question.test_cases]
        question_id = None  # No legacy question ID
        is_pool_question = True
    
    elif assessment.question_set_id:
        # Legacy assessments no longer supported
        return jsonify({
            "success": False,
            "error": "Legacy assessment format not supported. Please start a new assessment."
        }), 400
    
    else:
        # Pool-based but no poolQuestionId provided - look up by index
        shown_questions = UserShownQuestions.query.filter_by(
            user_id=user.id,
            assessment_id=assessment_id
        ).all()
        
        if question_index < len(shown_questions):
            pool_question_id = shown_questions[question_index].question_pool_id
            pool_question = QuestionPool.query.get(pool_question_id)
            if pool_question:
                function_name = pool_question.function_name
                test_cases = [tc.to_dict() for tc in pool_question.test_cases]
                is_pool_question = True
    
    if not function_name:
        return jsonify({
            "success": False,
            "error": "Could not find question"
        }), 404
    
    # Run against ALL test cases
    evaluator = Evaluator()
    
    result = evaluator.evaluate_submission(
        code=code,
        function_name=function_name,
        test_cases=test_cases,
        language=assessment.language
    )
    
    # Check for existing submission
    existing = Submission.query.filter_by(
        assessment_id=assessment_id,
        question_index=question_index
    ).first()
    
    if existing:
        # Update existing
        existing.code = code
        existing.passed = result.get('is_passing', False)
        existing.passed_test_cases = result['passed']
        existing.total_test_cases = result['total']
        existing.score_percent = result['score_percent']
        existing.submitted_at = datetime.utcnow()
        submission = existing
    else:
        # Create new
        submission = Submission(
            user_id=user.id,
            assessment_id=assessment_id,
            question_id=question_id,  # May be None for pool questions
            question_index=question_index,
            code=code,
            passed=result.get('is_passing', False),
            passed_test_cases=result['passed'],
            total_test_cases=result['total'],
            score_percent=result['score_percent']
        )
        db.session.add(submission)
    
    # Update pool question metrics if this is a pool question
    if is_pool_question and pool_question_id:
        question_pool_service.record_submission_result(
            user_id=user.id,
            question_pool_id=pool_question_id,
            assessment_id=assessment_id,
            score_percent=result['score_percent']
        )
    
    db.session.commit()
    
    return jsonify({
        "success": True,
        "submission": submission.to_dict(),
        "visibleResults": result.get('visible_results', [])
    }), 200


@assessments_bp.route('/<int:assessment_id>/complete', methods=['POST'])
@token_required
def complete_assessment(assessment_id):
    """
    Complete an assessment and calculate final score.
    
    Supports both pool-based and legacy assessments.
    Updates pool question metrics for pool-based assessments.
    
    Body: { answers: [{ questionIndex, code, poolQuestionId? }] }
    """
    user = g.current_user
    
    assessment = Assessment.query.get(assessment_id)
    if not assessment or assessment.user_id != user.id:
        return jsonify({
            "success": False,
            "error": "Assessment not found"
        }), 404
    
    if assessment.status != "IN_PROGRESS":
        return jsonify({
            "success": False,
            "error": "Assessment is already completed"
        }), 400
    
    data = request.get_json() or {}
    answers = data.get('answers', [])
    
    config = get_config()
    
    # Determine if this is pool-based or legacy
    is_pool_based = assessment.question_set_id is None
    
    # Get questions based on assessment type
    questions_data = []
    pool_question_map = {}  # Maps index to pool question ID
    
    if is_pool_based:
        # Pool-based: get from UserShownQuestions
        shown_questions = UserShownQuestions.query.filter_by(
            user_id=user.id,
            assessment_id=assessment_id
        ).all()
        
        for i, sq in enumerate(shown_questions):
            pool_question = QuestionPool.query.get(sq.question_pool_id)
            if pool_question:
                questions_data.append({
                    "function_name": pool_question.function_name,
                    "test_cases": [tc.to_dict() for tc in pool_question.test_cases]
                })
                pool_question_map[i] = sq.question_pool_id
    else:
        # Legacy assessments no longer supported
        return jsonify({
            "success": False,
            "error": "Legacy assessment format not supported. Please start a new assessment."
        }), 400
    
    if not questions_data:
        return jsonify({
            "success": False,
            "error": "No questions found for this assessment"
        }), 400
    
    # Evaluate all answers
    evaluator = Evaluator()
    
    result = evaluator.evaluate_assessment(
        submissions=answers,
        questions=questions_data,
        language=assessment.language
    )
    
    # Save all submissions and update pool metrics
    for ans in answers:
        q_idx = ans.get('questionIndex', ans.get('question_index'))
        code = ans.get('code', '')
        pool_question_id = ans.get('poolQuestionId') or pool_question_map.get(q_idx)
        
        q_result = next(
            (r for r in result['results_per_question'] if r['question_index'] == q_idx),
            None
        )
        
        existing = Submission.query.filter_by(
            assessment_id=assessment_id,
            question_index=q_idx
        ).first()
        
        if existing:
            existing.code = code
            if q_result:
                existing.passed = q_result['is_passing']
                existing.passed_test_cases = q_result['passed_test_cases']
                existing.total_test_cases = q_result['total_test_cases']
                existing.score_percent = q_result['score_percent']
            existing.submitted_at = datetime.utcnow()
        else:
            # Get question_id for legacy assessments
            question_id = None  # Legacy question_id no longer used
            
            submission = Submission(
                user_id=user.id,
                assessment_id=assessment_id,
                question_id=question_id,
                question_index=q_idx,
                code=code,
                passed=q_result['is_passing'] if q_result else False,
                passed_test_cases=q_result['passed_test_cases'] if q_result else 0,
                total_test_cases=q_result['total_test_cases'] if q_result else 0,
                score_percent=q_result['score_percent'] if q_result else 0
            )
            db.session.add(submission)
        
        # Update pool question metrics
        if pool_question_id and q_result:
            question_pool_service.record_submission_result(
                user_id=user.id,
                question_pool_id=pool_question_id,
                assessment_id=assessment_id,
                score_percent=q_result['score_percent']
            )
    
    # Complete assessment
    passed = result['passed']
    assessment.score_percent = result['overall_score']
    assessment.passed_questions = result['questions_passed']
    assessment.complete(passed)
    
    # Update user progress based on the new flow:
    # - Pass: Advance to next level, reset retry state
    # - Fail at Beginner (not on retry): Stay at Beginner, mark as on retry
    # - Fail at Beginner (on retry): Lock for 7 days
    # - Fail at higher levels (not on retry): Demote to previous level, mark as on retry
    # - Fail while on retry: Lock for 7 days
    
    from datetime import timedelta
    
    if passed:
        # SUCCESS: Advance to next level, reset retry state
        if assessment.next_level:
            user.current_level = assessment.next_level
        else:
            # Passed Specialist2 - graduated!
            user.graduated = True
        # NOTE: Do NOT reset is_on_retry on pass!
        # Once demoted, user has only 1 attempt per level until lock+reset
        # is_on_retry only resets when lock expires (in check_and_handle_lock_expiry)
    else:
        # FAILURE: Handle based on current level and retry state
        # See PROGRESSION_RULES.txt for full documentation
        levels = config.LEVELS
        current_level = assessment.level
        
        if user.is_on_retry:
            # Already used grace failure - LOCK for 7 days
            # This happens when user fails at ANY level after already failing once
            user.locked_until = datetime.utcnow() + timedelta(days=7)
            # User stays at current level (will reset to Beginner when lock expires)
        else:
            # First failure ever - demote 1 level and mark as on retry
            # After this, user has only 1 attempt at each level
            if current_level == "Beginner":
                # Can't demote below Beginner - stay at Beginner
                # First-time Beginner users get 2 attempts (this is their "retry")
                user.current_level = "Beginner"
            else:
                # Demote to previous level
                try:
                    current_idx = levels.index(current_level)
                    previous_level = levels[current_idx - 1] if current_idx > 0 else "Beginner"
                    user.current_level = previous_level
                except ValueError:
                    user.current_level = "Beginner"
            
            user.is_on_retry = True  # Mark as on retry - no more grace failures!
    
    # Award certificate if passed a qualifying level
    certificate_awarded = None
    if passed:
        from models.certificate import Certificate
        cert = Certificate.award_if_eligible(user.id, assessment.level)
        if cert:
            certificate_awarded = cert.to_dict()
    
    db.session.commit()
    
    return jsonify({
        "success": True,
        "assessment": assessment.to_dict(include_submissions=True),
        "result": {
            "score": result['overall_score'],
            "passed": passed,
            "questionsPassed": result['questions_passed'],
            "totalQuestions": result['total_questions'],
            "nextLevel": assessment.next_level,
            "certificateAwarded": certificate_awarded
        },
        "source": "pool" if is_pool_based else "legacy"
    }), 200


@assessments_bp.route('/history', methods=['GET'])
@token_required
def get_history():
    """Get assessment history for current user."""
    user = g.current_user
    
    assessments = Assessment.query.filter_by(
        user_id=user.id
    ).order_by(Assessment.started_at.desc()).all()
    
    return jsonify({
        "success": True,
        "assessments": [a.to_dict() for a in assessments]
    }), 200


@assessments_bp.route('/<int:assessment_id>', methods=['GET'])
@token_required
def get_assessment(assessment_id):
    """Get a specific assessment."""
    user = g.current_user
    
    assessment = Assessment.query.get(assessment_id)
    
    if not assessment:
        return jsonify({
            "success": False,
            "error": "Assessment not found"
        }), 404
    
    # Only owner or admin can view
    if assessment.user_id != user.id and user.role != 'admin':
        return jsonify({
            "success": False,
            "error": "Access denied"
        }), 403
    
    return jsonify({
        "success": True,
        "assessment": assessment.to_dict(include_submissions=True)
    }), 200

