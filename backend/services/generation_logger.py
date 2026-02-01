"""
Generation Logger Service
Handles real-time progress logging for question generation.
Stores logs in files and provides streaming to clients.
"""
import json
import logging
import os
import queue
import threading
from datetime import datetime
from pathlib import Path
from typing import Optional, Generator, Dict, Any


class GenerationLogger:
    """
    Logger that captures generation progress and streams it to clients.
    Also saves logs to files for persistence.
    """
    
    def __init__(self, logs_dir: str = "./logs"):
        self.logs_dir = Path(logs_dir)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        
        # Active generation sessions
        self._sessions: Dict[str, dict] = {}
        self._lock = threading.Lock()
    
    def create_session(self, session_id: str, user_email: str, language: str, level: str) -> str:
        """Create a new generation session for tracking."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_filename = f"generation_{user_email.split('@')[0]}_{language}_{level}_{timestamp}.log"
        log_path = self.logs_dir / log_filename
        
        with self._lock:
            self._sessions[session_id] = {
                "user_email": user_email,
                "language": language,
                "level": level,
                "started_at": datetime.now().isoformat(),
                "log_path": str(log_path),
                "log_file": open(log_path, "w", encoding="utf-8"),
                "events": queue.Queue(),
                "completed": False,
                "error": None,
            }
        
        self._log_event(session_id, "SESSION_START", {
            "user_email": user_email,
            "language": language,
            "level": level,
            "timestamp": datetime.now().isoformat()
        })
        
        return session_id
    
    def _log_event(self, session_id: str, event_type: str, data: dict):
        """Log an event to the session."""
        if session_id not in self._sessions:
            return
        
        session = self._sessions[session_id]
        
        event = {
            "type": event_type,
            "timestamp": datetime.now().isoformat(),
            "data": data
        }
        
        # Write to file
        if session["log_file"] and not session["log_file"].closed:
            log_line = f"[{event['timestamp']}] [{event_type}] {json.dumps(data)}\n"
            session["log_file"].write(log_line)
            session["log_file"].flush()
        
        # Add to event queue for streaming
        session["events"].put(event)
    
    def log_step(self, session_id: str, step: str, message: str, progress: Optional[int] = None):
        """Log a generation step."""
        self._log_event(session_id, "STEP", {
            "step": step,
            "message": message,
            "progress": progress
        })
    
    def log_tool_call(self, session_id: str, tool_name: str, status: str = "started", result: str = None):
        """Log a tool call."""
        self._log_event(session_id, "TOOL_CALL", {
            "tool": tool_name,
            "status": status,
            "result": result[:200] if result and len(result) > 200 else result
        })
    
    def log_question_generated(self, session_id: str, question_num: int, function_name: str, verified: bool):
        """Log when a question is generated."""
        self._log_event(session_id, "QUESTION_GENERATED", {
            "question_num": question_num,
            "function_name": function_name,
            "verified": verified
        })
    
    def log_verification(self, session_id: str, question_num: int, passed: bool, output: str = None, error: str = None):
        """Log verification result."""
        self._log_event(session_id, "VERIFICATION", {
            "question_num": question_num,
            "passed": passed,
            "output": output[:100] if output else None,
            "error": error[:100] if error else None
        })
    
    def log_error(self, session_id: str, error: str):
        """Log an error."""
        self._log_event(session_id, "ERROR", {"error": error})
        if session_id in self._sessions:
            self._sessions[session_id]["error"] = error
    
    def log_complete(self, session_id: str, questions_count: int, total_time: float):
        """Log completion."""
        self._log_event(session_id, "COMPLETE", {
            "questions_count": questions_count,
            "total_time_seconds": round(total_time, 2)
        })
        
        if session_id in self._sessions:
            session = self._sessions[session_id]
            session["completed"] = True
            
            # Close log file
            if session["log_file"] and not session["log_file"].closed:
                session["log_file"].close()
    
    def get_events_stream(self, session_id: str) -> Generator[dict, None, None]:
        """Get a generator that yields events as they happen."""
        if session_id not in self._sessions:
            yield {"type": "ERROR", "data": {"error": "Session not found"}}
            return
        
        session = self._sessions[session_id]
        
        while True:
            try:
                # Wait for an event with timeout
                event = session["events"].get(timeout=1.0)
                yield event
                
                # Stop if completed or error
                if event["type"] in ("COMPLETE", "ERROR"):
                    break
                    
            except queue.Empty:
                # Send heartbeat to keep connection alive
                yield {"type": "HEARTBEAT", "timestamp": datetime.now().isoformat()}
                
                # Check if session is completed
                if session.get("completed") or session.get("error"):
                    break
    
    def cleanup_session(self, session_id: str):
        """Clean up a session."""
        with self._lock:
            if session_id in self._sessions:
                session = self._sessions[session_id]
                if session["log_file"] and not session["log_file"].closed:
                    session["log_file"].close()
                del self._sessions[session_id]


# Global logger instance
generation_logger = GenerationLogger()

