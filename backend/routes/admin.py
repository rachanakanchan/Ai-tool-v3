"""
Admin routes: dashboard, candidates, reports, question pool management.
"""
import logging
import uuid
from datetime import datetime, timedelta
from flask import request, jsonify, g, Response, stream_with_context
import json
from sqlalchemy import func
from routes import admin_bp
from db import db
from models import User, Assessment, Submission, QuestionPool, QuestionPoolTestCase
from utils.decorators import admin_required
from config import get_config
from services.question_generator import QuestionGeneratorService
from services.generation_logger import generation_logger

logger = logging.getLogger(__name__)


@admin_bp.route('/dashboard', methods=['GET'])
@admin_required
def get_dashboard():
    """Get admin dashboard statistics."""
    config = get_config()
    
    # Total candidates
    total_candidates = User.query.filter_by(role='candidate').count()
    
    # Graduated candidates
    graduated = User.query.filter_by(role='candidate', graduated=True).count()
    
    # Assessments today
    today = datetime.utcnow().date()
    assessments_today = Assessment.query.filter(
        func.date(Assessment.started_at) == today
    ).count()
    
    # Pass rate by level
    pass_rate_by_level = {}
    for level in config.LEVELS:
        total = Assessment.query.filter_by(level=level).filter(
            Assessment.status.in_(['PASSED', 'FAILED'])
        ).count()
        passed = Assessment.query.filter_by(level=level, status='PASSED').count()
        pass_rate_by_level[level] = round((passed / total) * 100) if total > 0 else 0
    
    # Most failed level
    most_failed = None
    lowest_rate = 100
    for level, rate in pass_rate_by_level.items():
        if rate < lowest_rate:
            lowest_rate = rate
            most_failed = level
    
    # Average completion time
    completed = Assessment.query.filter(
        Assessment.duration_seconds.isnot(None)
    ).all()
    avg_time = 0
    if completed:
        avg_time = sum(a.duration_seconds for a in completed) / len(completed)
    
    # Recent activity
    recent_assessments = Assessment.query.order_by(
        Assessment.started_at.desc()
    ).limit(10).all()
    
    return jsonify({
        "success": True,
        "dashboard": {
            "totalCandidates": total_candidates,
            "graduatedCandidates": graduated,
            "assessmentsToday": assessments_today,
            "passRateByLevel": pass_rate_by_level,
            "mostFailedLevel": most_failed,
            "avgCompletionTime": f"{int(avg_time // 60)} mins" if avg_time else "N/A",
            "recentAssessments": [
                {
                    "id": a.id,
                    "userId": a.user_id,
                    "level": a.level,
                    "status": a.status,
                    "score": a.score_percent,
                    "startedAt": a.started_at.isoformat() if a.started_at else None
                }
                for a in recent_assessments
            ]
        }
    }), 200


@admin_bp.route('/candidates', methods=['GET'])
@admin_required
def list_candidates():
    """List all candidates with their current status."""
    candidates = User.query.filter_by(role='candidate').order_by(
        User.created_at.desc()
    ).all()
    
    result = []
    for user in candidates:
        # Get latest assessment
        latest = Assessment.query.filter_by(
            user_id=user.id
        ).order_by(Assessment.started_at.desc()).first()
        
        # Count assessments
        total_assessments = Assessment.query.filter_by(user_id=user.id).count()
        passed_assessments = Assessment.query.filter_by(
            user_id=user.id, status='PASSED'
        ).count()
        
        result.append({
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "currentLevel": user.current_level,
            "graduated": user.graduated,
            "isLocked": user.is_locked(),
            "totalAssessments": total_assessments,
            "passedAssessments": passed_assessments,
            "lastActivity": latest.started_at.isoformat() if latest else None,
            "createdAt": user.created_at.isoformat() if user.created_at else None
        })
    
    return jsonify({
        "success": True,
        "candidates": result
    }), 200


@admin_bp.route('/candidates/<int:user_id>', methods=['GET'])
@admin_required
def get_candidate(user_id):
    """Get detailed info about a candidate."""
    user = User.query.get(user_id)
    
    if not user or user.role != 'candidate':
        return jsonify({
            "success": False,
            "error": "Candidate not found"
        }), 404
    
    assessments = Assessment.query.filter_by(
        user_id=user_id
    ).order_by(Assessment.started_at.desc()).all()
    
    return jsonify({
        "success": True,
        "candidate": user.to_dict(include_progress=True),
        "assessments": [a.to_dict(include_submissions=True) for a in assessments]
    }), 200


@admin_bp.route('/candidates/<int:user_id>/unlock', methods=['POST'])
@admin_required
def unlock_candidate(user_id):
    """Unlock a locked candidate."""
    user = User.query.get(user_id)
    
    if not user or user.role != 'candidate':
        return jsonify({
            "success": False,
            "error": "Candidate not found"
        }), 404
    
    user.locked_until = None
    user.beginner_attempts_left = 2
    db.session.commit()
    
    return jsonify({
        "success": True,
        "message": f"Unlocked {user.email}"
    }), 200


@admin_bp.route('/candidates/<int:user_id>/reset', methods=['POST'])
@admin_required
def reset_candidate(user_id):
    """Reset a candidate's progress."""
    user = User.query.get(user_id)
    
    if not user or user.role != 'candidate':
        return jsonify({
            "success": False,
            "error": "Candidate not found"
        }), 404
    
    # Reset progress
    user.current_level = "Beginner"
    user.graduated = False
    user.locked_until = None
    user.beginner_attempts_left = 2
    
    # Optionally delete assessments
    # Assessment.query.filter_by(user_id=user_id).delete()
    
    db.session.commit()
    
    return jsonify({
        "success": True,
        "message": f"Reset progress for {user.email}"
    }), 200


@admin_bp.route('/reports/summary', methods=['GET'])
@admin_required
def get_summary_report():
    """Get summary report."""
    config = get_config()
    
    # By level
    level_stats = []
    for level in config.LEVELS:
        assessments = Assessment.query.filter_by(level=level).filter(
            Assessment.status.in_(['PASSED', 'FAILED'])
        ).all()
        
        if assessments:
            passed = sum(1 for a in assessments if a.status == 'PASSED')
            avg_score = sum(a.score_percent or 0 for a in assessments) / len(assessments)
            avg_time = sum(a.duration_seconds or 0 for a in assessments) / len(assessments)
            
            level_stats.append({
                "level": level,
                "totalAttempts": len(assessments),
                "passed": passed,
                "passRate": round((passed / len(assessments)) * 100),
                "avgScore": round(avg_score),
                "avgTimeMinutes": round(avg_time / 60)
            })
    
    # Weekly trend
    weekly_data = []
    for i in range(7):
        date = datetime.utcnow().date() - timedelta(days=i)
        count = Assessment.query.filter(
            func.date(Assessment.started_at) == date
        ).count()
        weekly_data.append({
            "date": date.isoformat(),
            "assessments": count
        })
    
    return jsonify({
        "success": True,
        "report": {
            "levelStats": level_stats,
            "weeklyTrend": list(reversed(weekly_data))
        }
    }), 200


# Legacy question set endpoints removed in V3 - using pool-based system only

# =============================================================================
# QUESTION POOL MANAGEMENT
# =============================================================================

@admin_bp.route('/questions/pool-status', methods=['GET'])
@admin_required
def get_pool_status():
    """
    Get status of the question pool for all languages and levels.
    
    Returns count of verified questions per language/level combination.
    """
    config = get_config()
    
    pool_status = {}
    
    for language in config.LANGUAGES:
        pool_status[language] = {}
        
        for level in config.LEVELS:
            # Count verified active questions
            verified_count = QuestionPool.query.filter_by(
                language=language,
                level=level,
                verified=True,
                is_active=True
            ).count()
            
            # Count total questions (including unverified)
            total_count = QuestionPool.query.filter_by(
                language=language,
                level=level,
                is_active=True
            ).count()
            
            # Get metrics
            questions = QuestionPool.query.filter_by(
                language=language,
                level=level,
                verified=True,
                is_active=True
            ).all()
            
            total_shown = sum(q.times_shown for q in questions)
            avg_difficulty = sum(q.difficulty_score for q in questions) / len(questions) if questions else 50.0
            
            pool_status[language][level] = {
                "verifiedCount": verified_count,
                "totalCount": total_count,
                "unverifiedCount": total_count - verified_count,
                "totalTimesShown": total_shown,
                "avgDifficulty": round(avg_difficulty, 2),
                "isReady": verified_count >= 5  # Minimum to run an assessment
            }
    
    return jsonify({
        "success": True,
        "poolStatus": pool_status,
        "levels": config.LEVELS,
        "languages": config.LANGUAGES
    }), 200


@admin_bp.route('/questions/pool', methods=['GET'])
@admin_required
def list_pool_questions():
    """
    List all questions in the pool with optional filtering.
    
    Query params:
        language: Filter by language
        level: Filter by level
        verified: Filter by verification status (true/false)
        include_metrics: Include usage metrics
    """
    language = request.args.get('language')
    level = request.args.get('level')
    verified_param = request.args.get('verified')
    include_metrics = request.args.get('include_metrics', 'false').lower() == 'true'
    
    query = QuestionPool.query.filter_by(is_active=True)
    
    if language:
        query = query.filter_by(language=language.lower())
    if level:
        query = query.filter_by(level=level)
    if verified_param is not None:
        verified = verified_param.lower() == 'true'
        query = query.filter_by(verified=verified)
    
    questions = query.order_by(QuestionPool.created_at.desc()).all()
    
    return jsonify({
        "success": True,
        "questions": [q.to_dict(include_solution=True, include_metrics=include_metrics) for q in questions],
        "count": len(questions)
    }), 200


@admin_bp.route('/questions/pool/<int:question_id>', methods=['GET'])
@admin_required
def get_pool_question(question_id):
    """Get a specific question from the pool with full details."""
    question = QuestionPool.query.get(question_id)
    
    if not question:
        return jsonify({
            "success": False,
            "error": "Question not found"
        }), 404
    
    return jsonify({
        "success": True,
        "question": question.to_dict(include_solution=True, include_metrics=True)
    }), 200


@admin_bp.route('/questions/pool/<int:question_id>/toggle', methods=['POST'])
@admin_required
def toggle_pool_question(question_id):
    """Enable or disable a question in the pool."""
    question = QuestionPool.query.get(question_id)
    
    if not question:
        return jsonify({
            "success": False,
            "error": "Question not found"
        }), 404
    
    question.is_active = not question.is_active
    db.session.commit()
    
    return jsonify({
        "success": True,
        "message": f"Question {'activated' if question.is_active else 'deactivated'}",
        "isActive": question.is_active
    }), 200


@admin_bp.route('/questions/generate-pool', methods=['POST'])
@admin_required
def generate_pool_questions():
    """
    Generate questions for the question pool using PARALLEL generation.
    
    Uses ThreadPoolExecutor to generate up to 3 questions simultaneously.
    Each question runs in its own thread with its own agent instance.
    
    Body: {
        language: "python" | "sql",
        level: "Beginner" | "Intermediate1" | etc.,
        count: 1 to 50
    }
    """
    from concurrent.futures import ThreadPoolExecutor, as_completed
    import threading
    
    data = request.get_json() or {}
    
    language = (data.get('language') or 'python').lower()
    level = data.get('level') or 'Beginner'
    count = data.get('count', 5)
    
    config = get_config()
    admin_email = g.current_user.email
    
    # Validate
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
    
    if count < 1 or count > 50:
        return jsonify({
            "success": False,
            "error": "Count must be between 1 and 50"
        }), 400
    
    # Check current pool size
    current_count = QuestionPool.query.filter_by(
        language=language,
        level=level,
        is_active=True
    ).count()
    
    if current_count + count > 100:
        return jsonify({
            "success": False,
            "error": f"Pool would exceed 100 questions. Current: {current_count}, requested: {count}"
        }), 400
    
    # Get existing function names to avoid duplicates
    existing_questions = QuestionPool.query.filter_by(
        language=language,
        level=level,
        is_active=True
    ).all()
    existing_titles = [q.function_name for q in existing_questions]
    
    # Generate batch ID for this generation run
    batch_id = f"pool-{language}-{level}-{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
    
    # Parallel generation settings
    MAX_PARALLEL = 3  # Max concurrent agent calls (respect API rate limits)
    MAX_RETRIES = 3   # Max retry rounds to get requested count
    
    logger.info(f"🚀 Starting TWO-PHASE pool generation: {language}/{level}, {count} questions")
    
    # =================================================================
    # PHASE 1: Generate unique titles first (prevents duplicates!)
    # =================================================================
    logger.info(f"📝 Phase 1: Generating {count} unique question titles...")
    
    title_generator = QuestionGeneratorService()
    assigned_titles = title_generator.generate_titles(
        language=language,
        level=level,
        count=count + 5,  # Generate extra in case some fail
        existing_titles=existing_titles
    )
    
    if not assigned_titles:
        logger.warning("Title generation failed, falling back to random topics")
        assigned_titles = []  # Will use suggested topics instead
    else:
        logger.info(f"✅ Generated {len(assigned_titles)} unique titles: {assigned_titles[:5]}...")
    
    # =================================================================
    # PHASE 2: Generate questions for each title in parallel
    # =================================================================
    logger.info(f"🔧 Phase 2: Generating questions in parallel (max {MAX_PARALLEL} workers)...")
    
    # Thread-safe collection for results
    results_lock = threading.Lock()
    all_results = []
    
    def generate_single_question(task_num, titles_snapshot, assigned_title=None):
        """Generate a single question in its own thread."""
        session_id = str(uuid.uuid4())
        
        try:
            # Create session for logging (each thread gets its own log file)
            generation_logger.create_session(session_id, admin_email, language, level)
            
            generator = QuestionGeneratorService(session_id=session_id)
            result = generator.generate(
                language=language,
                level=level,
                existing_titles=titles_snapshot,
                assigned_title=assigned_title  # Pass the assigned title!
            )
            
            return {
                "task_num": task_num,
                "assigned_title": assigned_title,
                "success": result.get('success', False),
                "questions": result.get('questions', []),
                "error": result.get('error'),
                "metadata": result.get('metadata', {})
            }
            
        except Exception as e:
            logger.error(f"Task {task_num} error: {e}")
            return {
                "task_num": task_num,
                "assigned_title": assigned_title,
                "success": False,
                "questions": [],
                "error": str(e)
            }
        finally:
            generation_logger.cleanup_session(session_id)
    
    def process_results(futures_dict, executor):
        """Process results from futures and return counts."""
        nonlocal all_results, collected_titles
        batch_verified = 0
        batch_failed = 0
        
        for future in as_completed(futures_dict):
            task_num = futures_dict[future]
            try:
                result = future.result(timeout=300)  # 5 minute timeout per question
                
                if result.get('success') and result.get('questions'):
                    for q in result['questions']:
                        # Only add verified questions
                        if not q.get('verified', False):
                            logger.warning(f"Skipping unverified: {q.get('function_name')}")
                            batch_failed += 1
                            continue
                        
                        func_name = q.get('function_name', f'solution_{task_num}')
                        
                        # Thread-safe duplicate check
                        with results_lock:
                            if func_name in collected_titles:
                                logger.warning(f"Skipping duplicate: {func_name}")
                                continue
                            collected_titles.add(func_name)
                        
                        # Store result for later DB insertion
                        all_results.append({
                            "question": q,
                            "metadata": result.get('metadata', {})
                        })
                        batch_verified += 1
                        logger.info(f"✅ Task {task_num}: {func_name} verified")
                else:
                    logger.error(f"Task {task_num} failed: {result.get('error', 'Unknown')}")
                    batch_failed += 1
                    
            except Exception as e:
                logger.error(f"Task {task_num} exception: {e}")
                batch_failed += 1
        
        return batch_verified, batch_failed
    
    # Main generation loop with retries
    verified_count = 0
    failed_count = 0
    total_attempts = 0
    all_questions = []  # Final list of question dicts for response
    collected_titles = set(existing_titles)  # Track titles to avoid duplicates
    title_index = 0  # Track which assigned title to use next
    
    for retry_round in range(MAX_RETRIES + 1):
        # How many more questions do we need?
        remaining = count - len(all_results)
        
        if remaining <= 0:
            logger.info(f"✅ Got all {count} questions!")
            break
        
        if retry_round > 0:
            logger.info(f"🔄 Retry round {retry_round}: Need {remaining} more questions")
            # Generate more titles for retry if we ran out
            if title_index >= len(assigned_titles):
                logger.info("Generating additional titles for retry...")
                more_titles = title_generator.generate_titles(
                    language=language,
                    level=level,
                    count=remaining + 3,
                    existing_titles=list(collected_titles)
                )
                assigned_titles.extend(more_titles)
        
        with ThreadPoolExecutor(max_workers=MAX_PARALLEL) as executor:
            # Submit tasks for remaining questions, each with an assigned title
            futures = {}
            for i in range(remaining):
                task_num = total_attempts + i
                titles_snapshot = list(collected_titles)
                
                # Get assigned title if available
                title_for_task = None
                if title_index < len(assigned_titles):
                    title_for_task = assigned_titles[title_index]
                    title_index += 1
                
                future = executor.submit(generate_single_question, task_num, titles_snapshot, title_for_task)
                futures[future] = task_num
            
            total_attempts += remaining
            
            # Process results
            batch_verified, batch_failed = process_results(futures, executor)
            verified_count += batch_verified
            failed_count += batch_failed
            
            logger.info(f"Round {retry_round}: {batch_verified} verified, {batch_failed} failed, total: {len(all_results)}/{count}")
    
    # Now insert all results into database (single thread, safe)
    for item in all_results:
        q = item["question"]
        metadata = item["metadata"]
        
        pool_question = QuestionPool(
            language=language,
            level=level,
            function_name=q.get('function_name'),
            title=q.get('function_name'),
            question_text=q.get('question_text', q.get('question', '')),
            sample_input=q.get('sample_input', ''),
            sample_output=q.get('sample_output', ''),
            solution_code=q.get('solution', ''),
            verified=True,
            verification_output=f"Verified by agent at {datetime.utcnow().isoformat()}",
            generated_by='langgraph_agent_parallel',
            model_used=metadata.get('model'),
            batch_id=batch_id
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
        
        all_questions.append(pool_question.to_dict())
    
    # Commit all questions
    db.session.commit()
    
    # Calculate retry stats
    retry_rounds_used = min(retry_round + 1, MAX_RETRIES + 1)
    
    logger.info(f"🎉 Parallel generation complete: {len(all_questions)} verified, {failed_count} failed, {retry_rounds_used} rounds, {total_attempts} total attempts")
    
    return jsonify({
        "success": True,
        "message": f"Generated {len(all_questions)} verified questions for {language}/{level} (parallel with retries)",
        "batchId": batch_id,
        "stats": {
            "requested": count,
            "generated": len(all_questions),
            "verified": len(all_questions),
            "failed": failed_count,
            "poolTotal": current_count + len(all_questions),
            "mode": "parallel_with_retry",
            "maxParallel": MAX_PARALLEL,
            "retryRoundsUsed": retry_rounds_used,
            "totalAttempts": total_attempts
        },
        "questions": all_questions
    }), 201


@admin_bp.route('/questions/generate-pool-stream', methods=['POST'])
@admin_required
def generate_pool_questions_stream():
    """
    Generate questions for the pool with SSE streaming for real-time progress.
    
    Same as generate-pool but returns Server-Sent Events for progress tracking.
    Generates 1 question at a time for reliability.
    
    Body: {
        language: "python" | "sql",
        level: "Beginner" | "Intermediate1" | etc.,
        count: 1 to 50
    }
    """
    import threading
    import queue
    
    data = request.get_json() or {}
    
    language = (data.get('language') or 'python').lower()
    level = data.get('level') or 'Beginner'
    count = data.get('count', 5)
    
    config = get_config()
    admin_user = g.current_user
    
    # Validate
    if language not in config.LANGUAGES:
        return jsonify({"success": False, "error": f"Invalid language"}), 400
    if level not in config.LEVELS:
        return jsonify({"success": False, "error": f"Invalid level"}), 400
    if count < 1 or count > 50:
        return jsonify({"success": False, "error": "Count must be between 1 and 50"}), 400
    
    # Get existing titles
    existing_questions = QuestionPool.query.filter_by(
        language=language,
        level=level,
        is_active=True
    ).all()
    existing_titles = [q.function_name for q in existing_questions]
    current_count = len(existing_questions)
    
    if current_count + count > 100:
        return jsonify({"success": False, "error": f"Pool would exceed 100 questions"}), 400
    
    batch_id = f"pool-{language}-{level}-{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
    batches_needed = count  # One question per agent call
    
    # Queue for thread communication
    event_queue = queue.Queue()
    
    def send_event(event_type, data_dict):
        event = {"type": event_type, "timestamp": datetime.now().isoformat(), "data": data_dict}
        event_queue.put(event)
    
    def run_generation():
        """Background thread for generation."""
        generated_count = 0
        verified_count = 0
        failed_count = 0
        nonlocal_titles = existing_titles.copy()
        
        send_event("START", {
            "batchId": batch_id,
            "language": language,
            "level": level,
            "totalBatches": batches_needed,
            "requestedCount": count
        })
        
        try:
            for batch_num in range(batches_needed):
                if generated_count >= count:
                    break
                
                send_event("BATCH_START", {
                    "batchNumber": batch_num + 1,
                    "totalBatches": batches_needed,
                    "progress": int((batch_num / batches_needed) * 100)
                })
                
                session_id = str(uuid.uuid4())
                generation_logger.create_session(session_id, admin_user.email, language, level)
                
                try:
                    generator = QuestionGeneratorService(session_id=session_id)
                    result = generator.generate(
                        language=language,
                        level=level,
                        existing_titles=nonlocal_titles
                    )
                    
                    if result.get('success') and result.get('questions'):
                        for q in result['questions']:
                            if generated_count >= count:
                                break
                            
                            if not q.get('verified', False):
                                send_event("QUESTION_SKIPPED", {
                                    "function": q.get('function_name'),
                                    "reason": "Not verified"
                                })
                                failed_count += 1
                                continue
                            
                            if q.get('function_name') in nonlocal_titles:
                                send_event("QUESTION_SKIPPED", {
                                    "function": q.get('function_name'),
                                    "reason": "Duplicate"
                                })
                                continue
                            
                            # Add to database
                            pool_question = QuestionPool(
                                language=language,
                                level=level,
                                function_name=q.get('function_name'),
                                title=q.get('function_name'),
                                question_text=q.get('question_text', ''),
                                sample_input=q.get('sample_input', ''),
                                sample_output=q.get('sample_output', ''),
                                solution_code=q.get('solution', ''),
                                verified=True,
                                verification_output=f"Verified at {datetime.utcnow().isoformat()}",
                                generated_by='langgraph_agent',
                                model_used=result.get('metadata', {}).get('model'),
                                batch_id=batch_id
                            )
                            db.session.add(pool_question)
                            db.session.flush()
                            
                            for tc in q.get('test_cases', []):
                                test_case = QuestionPoolTestCase(
                                    question_id=pool_question.id,
                                    input_value=str(tc.get('input', '')),
                                    expected_output=str(tc.get('output', tc.get('expected_output', ''))),
                                    visible=tc.get('visible', False)
                                )
                                db.session.add(test_case)
                            
                            nonlocal_titles.append(q.get('function_name'))
                            generated_count += 1
                            verified_count += 1
                            
                            send_event("QUESTION_ADDED", {
                                "function": q.get('function_name'),
                                "questionNumber": generated_count,
                                "totalRequested": count,
                                "progress": int((generated_count / count) * 100)
                            })
                    else:
                        send_event("BATCH_ERROR", {
                            "batchNumber": batch_num + 1,
                            "error": result.get('error', 'Generation failed')
                        })
                        failed_count += 1
                        
                except Exception as e:
                    send_event("BATCH_ERROR", {
                        "batchNumber": batch_num + 1,
                        "error": str(e)
                    })
                    failed_count += 1
                    
                finally:
                    generation_logger.cleanup_session(session_id)
                
                send_event("BATCH_COMPLETE", {
                    "batchNumber": batch_num + 1,
                    "questionsAdded": verified_count,
                    "progress": int(((batch_num + 1) / batches_needed) * 100)
                })
            
            db.session.commit()
            
            send_event("COMPLETE", {
                "batchId": batch_id,
                "stats": {
                    "requested": count,
                    "generated": generated_count,
                    "verified": verified_count,
                    "failed": failed_count,
                    "poolTotal": current_count + verified_count
                }
            })
            
        except Exception as e:
            db.session.rollback()
            send_event("ERROR", {"error": str(e)})
    
    def generate_events():
        """Generator for SSE events."""
        # Start background thread
        gen_thread = threading.Thread(target=run_generation, daemon=True)
        gen_thread.start()
        
        timeout_count = 0
        max_timeout = 300  # 5 minutes max
        
        while True:
            try:
                event = event_queue.get(timeout=1.0)
                timeout_count = 0
                
                yield f"data: {json.dumps(event)}\n\n"
                
                if event.get("type") in ("COMPLETE", "ERROR"):
                    break
                    
            except queue.Empty:
                timeout_count += 1
                
                yield f"data: {json.dumps({'type': 'HEARTBEAT', 'elapsed': timeout_count})}\n\n"
                
                if timeout_count >= max_timeout:
                    yield f"data: {json.dumps({'type': 'ERROR', 'data': {'error': 'Timeout'}})}\n\n"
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

