"""
AI-powered question generator service using LangGraph's ReAct agent.
Based on hackathon/coding_questions_workflow_v5.py for agentic AI logic.

Uses LangGraph create_react_agent for:
- Tool calling (code execution, memory recall)
- Self-correction on failures
- Learning from past mistakes

Generates fresh, verified coding questions for each assessment.
"""
import json
import logging
import os
import subprocess
import tempfile
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Literal, Callable

from pydantic import BaseModel, Field, ValidationError
from config import get_config

# Set up logging
logger = logging.getLogger(__name__)

# Import generation logger for progress tracking
try:
    from services.generation_logger import generation_logger
except ImportError:
    generation_logger = None

os.environ["LANGSMITH_PROJECT"] = "coding-questions-assesment"



# =============================================================================
# PYDANTIC MODELS FOR STRUCTURED OUTPUT
# =============================================================================

class TestCaseSchema(BaseModel):
    """A single test case."""
    input: str = Field(description="Test input value")
    output: str = Field(alias="expected_output", description="Expected output - REQUIRED")
    visible: bool = Field(default=False, description="Whether visible to candidate")
    
    model_config = {"populate_by_name": True}
    
    def model_post_init(self, __context) -> None:
        if not str(self.output).strip():
            raise ValueError("Test case output cannot be empty")


class QuestionSchema(BaseModel):
    """A complete coding question."""
    question_id: str = Field(description="Unique identifier")
    function_name: str = Field(description="Expected function name")
    question_text: str = Field(description="Problem statement")
    sample_input: str = Field(description="Example input")
    sample_output: str = Field(description="Expected output for sample")
    solution: str = Field(description="Working solution code")
    test_cases: List[TestCaseSchema] = Field(default_factory=list)
    verified: bool = Field(default=False)


class QuestionsPayload(BaseModel):
    """Payload for saving questions."""
    questions: List[QuestionSchema] = Field(min_length=1, max_length=1)


# =============================================================================
# AGENT MEMORY FOR LEARNING FROM PAST RUNS
# =============================================================================

class AgentMemory:
    """Memory for storing lessons learned from past generation attempts."""
    
    def __init__(self, memory_dir: str = "./agent_memory"):
        self.memory_dir = Path(memory_dir)
        self.memory_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_filepath(self, language: str, level: str) -> Path:
        return self.memory_dir / f"{language}_{level}_lessons.json"
    
    def get_lessons(self, language: str, level: str) -> List[str]:
        filepath = self._get_filepath(language, level)
        if not filepath.exists():
            return []
        try:
            with open(filepath, "r") as f:
                data = json.load(f)
            return data.get("lessons", [])[-10:]
        except (json.JSONDecodeError, IOError):
            return []
    
    def add_lesson(self, language: str, level: str, lesson: str):
        filepath = self._get_filepath(language, level)
        lessons = self.get_lessons(language, level)
        if lesson not in lessons:
            lessons.append(lesson)
        lessons = lessons[-50:]
        with open(filepath, "w") as f:
            json.dump({"lessons": lessons, "updated": datetime.now().isoformat()}, f, indent=2)


# =============================================================================
# QUESTION GENERATOR SERVICE - LANGGRAPH AGENT
# =============================================================================

class QuestionGeneratorService:
    """
    AI-powered question generator using LangGraph ReAct agent.
    
    This uses the same agentic approach as coding_questions_workflow_v5.py:
    1. Agent has tools: execute_python_code, recall_past_mistakes, record_lesson, save_questions
    2. Agent recalls past mistakes first
    3. Generates questions one by one
    4. Verifies each solution by executing code
    5. Self-corrects on failures
    6. Saves verified questions
    
    API cost protection:
    - Limited to MAX_AGENT_STEPS (default: 15)
    - Timeout protection
    """
    
    def __init__(self, session_id: Optional[str] = None):
        self.config = get_config()
        self.memory = AgentMemory()
        self.level = None  # Set when generate is called
        self.execution_timeout = self.config.CODE_EXECUTION_TIMEOUT  # Default, updated per level
        self.session_id = session_id
        
        # Stats for tracking
        self.tool_calls = 0
        self.successful_verifications = 0
        self.failed_verifications = 0
        self.generated_questions = []
    
    def _log_progress(self, step: str, message: str, progress: Optional[int] = None):
        """Log progress to the generation logger if available."""
        if generation_logger and self.session_id:
            generation_logger.log_step(self.session_id, step, message, progress)
        logger.info(f"[{step}] {message}")
    
    def _log_tool(self, tool_name: str, status: str = "started", result: str = None):
        """Log tool call to the generation logger."""
        if generation_logger and self.session_id:
            generation_logger.log_tool_call(self.session_id, tool_name, status, result)
    
    def _log_question(self, question_num: int, function_name: str, verified: bool):
        """Log question generation."""
        if generation_logger and self.session_id:
            generation_logger.log_question_generated(self.session_id, question_num, function_name, verified)
    
    def _log_verification(self, question_num: int, passed: bool, output: str = None, error: str = None):
        """Log verification result."""
        if generation_logger and self.session_id:
            generation_logger.log_verification(self.session_id, question_num, passed, output, error)
    
    def _get_level_description(self, level: str) -> str:
        """Get description for difficulty level with clear progression."""
        descriptions = {
            "Beginner": """Level 1 of 5 (EASIEST)
- Topics: loops, conditionals, simple functions, basic data types, simple math
- Complexity: O(n) or simpler, no nested loops required
- Expected solve time: 5-10 minutes for a competent programmer
- Example difficulty: FizzBuzz, sum of list, find max/min, reverse string""",
            
            "Intermediate1": """Level 2 of 5 (EASY-MEDIUM)
- Topics: string manipulation, list operations, basic algorithms, simple recursion
- Complexity: O(n) to O(n log n), may require nested loops or basic recursion
- Expected solve time: 10-15 minutes for a competent programmer
- Example difficulty: anagram check, binary search, merge two sorted lists, valid parentheses
- HARDER than Beginner: requires algorithmic thinking, not just basic syntax""",
            
            "Intermediate2": """Level 3 of 5 (MEDIUM)
- Topics: dictionaries, sets, hash maps, sorting algorithms, two-pointer techniques
- Complexity: O(n log n) typical, may require multiple data structures
- Expected solve time: 15-20 minutes for a competent programmer
- Example difficulty: group anagrams, two sum with hash map, sliding window problems
- HARDER than Intermediate1: requires combining data structures and algorithms""",
            
            "Specialist1": """Level 4 of 5 (MEDIUM-HARD)
- Topics: complex algorithms, trees, linked lists, backtracking, optimization
- Complexity: O(n log n) to O(n²), may require recursive backtracking
- Expected solve time: 20-30 minutes for a competent programmer
- Example difficulty: tree traversals, LRU cache, word search, subset generation
- HARDER than Intermediate2: requires advanced algorithmic patterns""",
            
            "Specialist2": """Level 5 of 5 (HARDEST)
- Topics: dynamic programming, graphs, BFS/DFS, advanced optimization, system design patterns
- Complexity: O(n²) or higher acceptable, DP state transitions
- Expected solve time: 30-45 minutes for a competent programmer
- Example difficulty: longest common subsequence, shortest path, topological sort
- HARDER than Specialist1: requires DP or graph algorithms"""
        }
        return descriptions.get(level, descriptions["Beginner"])
    
    def _execute_python_code(self, code: str, function_name: str = "", test_input: str = "") -> Dict:
        """
        Execute Python code and return the result.
        Used to verify solutions actually work.
        """
        # Build test code
        if function_name and test_input:
            full_code = f"""{code}

# Test the function
try:
    result = {function_name}({test_input})
    print(result)
except Exception as e:
    print(f"ERROR: {{e}}")
"""
        else:
            full_code = code
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(full_code)
            temp_path = f.name
        
        try:
            result = subprocess.run(
                ['python3', temp_path],
                capture_output=True,
                text=True,
                timeout=self.execution_timeout
            )
            
            if result.returncode == 0:
                return {
                    "success": True,
                    "output": result.stdout.strip(),
                    "stderr": result.stderr.strip() if result.stderr else None
                }
            else:
                return {
                    "success": False,
                    "error": result.stderr.strip() or "Non-zero exit code",
                    "output": result.stdout.strip() if result.stdout else None
                }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": f"Execution timed out after {self.execution_timeout} seconds"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Execution failed: {str(e)}"
            }
        finally:
            try:
                os.unlink(temp_path)
            except OSError:
                pass
    
    def generate_titles(
        self,
        language: Literal["python", "sql"],
        level: str,
        count: int,
        existing_titles: Optional[List[str]] = None
    ) -> List[str]:
        """
        Generate unique function names/titles for questions.
        
        This is Phase 1 of the two-phase generation approach:
        1. Generate titles (this method) - single LLM call
        2. Generate questions for each title (generate_with_agent) - parallel
        
        Args:
            language: Programming language
            level: Difficulty level  
            count: Number of titles to generate
            existing_titles: Titles to avoid (already in pool)
            
        Returns:
            List of unique function names
        """
        try:
            from langchain_openai import ChatOpenAI
        except ImportError as e:
            logger.error(f"LangChain not available: {e}")
            return []
        
        self._log_progress("PLAN", f"Generating {count} unique question titles...", 10)
        
        level_desc = self._get_level_description(level)
        
        # Build avoid list
        default_avoid = ["add_numbers", "is_even", "sum_list", "max_of_three", "reverse_string"]
        all_avoid = default_avoid + (existing_titles or [])
        avoid_str = ", ".join(all_avoid[:100])
        
        prompt = f"""Generate exactly {count} unique Python function names for {level} level coding questions.

DIFFICULTY LEVEL: {level_desc}

REQUIREMENTS:
- Each function name should be unique and descriptive (e.g., merge_sorted_lists, validate_brackets)
- Use snake_case naming
- Names should hint at what the function does
- Do NOT use these (already exist or too common): {avoid_str}

Return ONLY a JSON array of function names, nothing else:
["function_name_1", "function_name_2", ...]"""

        try:
            llm = ChatOpenAI(
                model=self.config.OPENAI_MODEL,
                temperature=0.8,  # Higher temperature for variety
                api_key=self.config.OPENAI_API_KEY
            )
            
            response = llm.invoke(prompt)
            content = response.content.strip()
            
            # Parse JSON array from response
            import re
            json_match = re.search(r'\[.*\]', content, re.DOTALL)
            if json_match:
                titles = json.loads(json_match.group())
                # Filter out any that match existing
                titles = [t for t in titles if t not in all_avoid]
                self._log_progress("PLAN", f"Generated {len(titles)} unique titles", 15)
                return titles[:count]
            else:
                logger.error(f"Could not parse titles from response: {content[:200]}")
                return []
                
        except Exception as e:
            logger.error(f"Title generation failed: {e}")
            return []
    
    def generate_with_agent(
        self,
        language: Literal["python", "sql"],
        level: str,
        existing_titles: Optional[List[str]] = None,
        assigned_title: Optional[str] = None
    ) -> Dict:
        """
        Generate questions using LangGraph ReAct agent.
        
        This is the ONLY generation method - uses create_react_agent like v5.py.
        
        Features:
        - Tool calling for code execution
        - Memory recall from past runs
        - Self-correction on failures
        - Limited steps to control API costs
        
        Args:
            language: Programming language
            level: Difficulty level
            existing_titles: Titles to avoid
            assigned_title: If provided, agent MUST create question for this function name
        """
        try:
            from langchain_openai import ChatOpenAI
            from langchain_core.tools import tool
            from langchain_core.messages import HumanMessage, AIMessage
            from langgraph.prebuilt import create_react_agent
            from langgraph.checkpoint.memory import MemorySaver
        except ImportError as e:
            logger.error(f"LangGraph not available: {e}")
            self._log_progress("ERROR", f"LangGraph not installed: {e}", 0)
            return {
                "success": False,
                "error": f"LangGraph not available: {e}. Install with: pip install langchain-openai langgraph",
                "questions": []
            }
        
        start_time = time.time()
        self.tool_calls = 0
        self.successful_verifications = 0
        self.failed_verifications = 0
        self.generated_questions = []
        
        # Set level-specific execution timeout
        self.level = level
        if hasattr(self.config, 'LEVEL_TIMEOUTS'):
            self.execution_timeout = self.config.LEVEL_TIMEOUTS.get(level, self.config.CODE_EXECUTION_TIMEOUT)
        logger.info(f"Execution timeout for {level}: {self.execution_timeout}s")
        
        self._log_progress("INIT", f"Starting LangGraph agent for {language}/{level}", 5)
        
        # Create reference for closures
        service = self
        lang = language
        lvl = level
        
        # =================================================================
        # DEFINE TOOLS (same as coding_questions_workflow_v5.py)
        # =================================================================
        
        @tool
        def execute_python_code(code: str, function_name: str = "", test_input: str = "") -> dict:
            """
            Execute Python code to verify a solution works.
            
            ALWAYS use this to TEST every solution before finalizing it.
            
            Args:
                code: The complete Python code to execute
                function_name: The function name to call (if testing a specific function)
                test_input: The input to pass to the function (e.g., "5" or "[1,2,3]")
            
            Returns:
                dict with 'success', 'output', and optionally 'error'
            """
            service.tool_calls += 1
            service._log_tool("execute_python_code", "started", f"Testing {function_name}")
            
            result = service._execute_python_code(code, function_name, test_input)
            
            if result.get("success"):
                service.successful_verifications += 1
                service._log_tool("execute_python_code", "passed", result.get('output', '')[:100])
                logger.info(f"✅ Code execution passed: {result.get('output', '')[:50]}")
            else:
                service.failed_verifications += 1
                service._log_tool("execute_python_code", "failed", result.get('error', '')[:100])
                logger.warning(f"❌ Code execution failed: {result.get('error', '')[:100]}")
            
            return result
        
        @tool
        def recall_past_mistakes() -> str:
            """
            Recall lessons learned from previous generation attempts.
            
            CALL THIS FIRST before generating questions to avoid repeating mistakes.
            
            Returns:
                Past lessons or message if none found
            """
            service.tool_calls += 1
            service._log_tool("recall_past_mistakes", "started")
            service._log_progress("MEMORY", "Checking past lessons learned...", 10)
            
            lessons = service.memory.get_lessons(lang, lvl)
            
            if not lessons:
                service._log_tool("recall_past_mistakes", "completed", "No past lessons")
                service._log_progress("MEMORY", "No past lessons - fresh start!", 15)
                return "No past lessons recorded. This is a fresh start!"
            
            service._log_tool("recall_past_mistakes", "completed", f"Found {len(lessons)} lessons")
            service._log_progress("MEMORY", f"Found {len(lessons)} lessons from past runs", 15)
            
            formatted = "LESSONS FROM PAST RUNS (avoid these mistakes):\n"
            for i, lesson in enumerate(lessons, 1):
                formatted += f"  {i}. {lesson}\n"
            return formatted
        
        @tool
        def record_lesson_learned(lesson: str) -> str:
            """
            Record a lesson learned for future runs.
            
            Use this when you discover an important insight about generating questions.
            
            Args:
                lesson: The specific lesson to remember
            
            Returns:
                Confirmation message
            """
            service.tool_calls += 1
            service._log_tool("record_lesson_learned", "started", lesson[:50])
            
            service.memory.add_lesson(lang, lvl, lesson)
            
            service._log_tool("record_lesson_learned", "completed")
            logger.info(f"💾 Recorded lesson: {lesson[:60]}...")
            return f"Lesson recorded: {lesson}"
        
        @tool
        def save_final_questions(questions: list) -> str:
            """
            Save the final verified question.
            
            CALL THIS when the question has been generated and verified.
            Pass the question as a list with one question object.
            
            Args:
                questions: List with 1 question dict containing: question_id, function_name, question_text, sample_input, sample_output, solution, test_cases, verified
            
            Returns:
                Success message or validation error details
            """
            service.tool_calls += 1
            service._log_tool("save_final_questions", "started")
            service._log_progress("SAVE", "Saving verified question...", 90)
            
            try:
                # Handle different input formats
                if isinstance(questions, str):
                    # Try to parse as JSON
                    try:
                        data = json.loads(questions)
                        questions_list = data.get("questions", []) if isinstance(data, dict) else data
                    except json.JSONDecodeError:
                        # Try extracting JSON from markdown
                        import re
                        json_match = re.search(r'\{[\s\S]*"questions"[\s\S]*\}', questions)
                        if json_match:
                            data = json.loads(json_match.group())
                            questions_list = data.get("questions", [])
                        else:
                            raise ValueError("Could not parse questions from string")
                elif isinstance(questions, dict):
                    questions_list = questions.get("questions", [])
                elif isinstance(questions, list):
                    questions_list = questions
                else:
                    raise ValueError(f"Unexpected type: {type(questions)}")
                
                if len(questions_list) < 1:
                    service._log_tool("save_final_questions", "failed", f"No questions provided")
                    return f"ERROR: Need exactly 1 question, got {len(questions_list)}. Provide the question."
                
                # Clean up questions for Pydantic validation
                cleaned_questions = []
                for q in questions_list[:1]:
                    cleaned = {
                        "question_id": str(q.get("question_id", f"q{len(cleaned_questions)+1}")),
                        "function_name": str(q.get("function_name", "solution")),
                        "question_text": str(q.get("question_text", q.get("question", ""))),
                        "sample_input": str(q.get("sample_input", "")),
                        "sample_output": str(q.get("sample_output", "")),
                        "solution": str(q.get("solution", "")),
                        "verified": bool(q.get("verified", False)),
                        "test_cases": []
                    }
                    
                    # VERIFY the solution matches sample_output BEFORE saving
                    # This gives the agent a chance to retry if it fails
                    if lang == "python" and cleaned["solution"] and cleaned["sample_input"]:
                        verify_result = service._execute_python_code(
                            cleaned["solution"], 
                            cleaned["function_name"], 
                            cleaned["sample_input"]
                        )
                        actual_output = str(verify_result.get("output", "")).strip()
                        expected_output = cleaned["sample_output"].strip()
                        
                        if not verify_result.get("success", False):
                            error_msg = verify_result.get("error", "Unknown error")
                            service._log_tool("save_final_questions", "failed", f"Execution error: {error_msg}")
                            return f"ERROR: Solution failed to execute. Error: {error_msg}. Fix the solution and try again."
                        
                        if actual_output != expected_output:
                            service._log_tool("save_final_questions", "failed", f"Output mismatch: got '{actual_output}', expected '{expected_output}'")
                            return (
                                f"ERROR: sample_output does not match actual output!\n"
                                f"  Function: {cleaned['function_name']}\n"
                                f"  Input: {cleaned['sample_input']}\n"
                                f"  Your sample_output: {expected_output}\n"
                                f"  Actual code output: {actual_output}\n\n"
                                f"FIX OPTIONS:\n"
                                f"  1. If the CODE is correct: Update sample_output to '{actual_output}'\n"
                                f"  2. If the CODE is buggy: Fix the solution, call execute_python_code to verify, then save again\n"
                                f"Then call save_final_questions again with the corrected question."
                            )
                        
                        # Mark as verified since we just verified it
                        cleaned["verified"] = True
                    
                    # Clean and VERIFY all test cases
                    failed_test_cases = []
                    for tc_idx, tc in enumerate(q.get("test_cases", [])):
                        tc_input = str(tc.get("input", ""))
                        tc_expected = str(tc.get("output", tc.get("expected_output", "")))
                        
                        if not tc_expected.strip():
                            continue  # Skip empty outputs
                        
                        # VERIFY each test case by running the solution
                        if lang == "python" and cleaned["solution"]:
                            tc_result = service._execute_python_code(
                                cleaned["solution"],
                                cleaned["function_name"],
                                tc_input
                            )
                            tc_actual = str(tc_result.get("output", "")).strip()
                            tc_expected_clean = tc_expected.strip()
                            
                            if not tc_result.get("success", False) or tc_actual != tc_expected_clean:
                                failed_test_cases.append({
                                    "index": tc_idx + 1,
                                    "input": tc_input,
                                    "expected": tc_expected_clean,
                                    "actual": tc_actual if tc_result.get("success") else f"ERROR: {tc_result.get('error', 'Unknown')}"
                                })
                        
                        cleaned["test_cases"].append({
                            "input": tc_input,
                            "output": tc_expected,
                            "visible": bool(tc.get("visible", False))
                        })
                    
                    # If any test cases failed, return error for agent to fix
                    if failed_test_cases:
                        error_details = "\n".join([
                            f"  Test {f['index']}: input={f['input']}, expected='{f['expected']}', actual='{f['actual']}'"
                            for f in failed_test_cases[:3]  # Show first 3 failures
                        ])
                        service._log_tool("save_final_questions", "failed", f"{len(failed_test_cases)} test cases failed")
                        return (
                            f"ERROR: {len(failed_test_cases)} test case(s) failed verification!\n"
                            f"  Function: {cleaned['function_name']}\n"
                            f"Failed tests:\n{error_details}\n\n"
                            f"FIX OPTIONS:\n"
                            f"  1. If your SOLUTION is correct for these inputs: Update the test case expected outputs to match actual\n"
                            f"  2. If your SOLUTION has a bug: Fix the solution code, call execute_python_code to verify, then save again\n"
                            f"Then call save_final_questions again with the corrected question."
                        )
                    
                    # Ensure at least 5 test cases (2 visible, 3 hidden)
                    if len(cleaned["test_cases"]) < 5:
                        # Add sample as first test case if missing
                        if not cleaned["test_cases"]:
                            cleaned["test_cases"].append({
                                "input": cleaned["sample_input"],
                                "output": cleaned["sample_output"],
                                "visible": True
                            })
                        # Log warning about missing test cases
                        logger.warning(f"Question {cleaned['function_name']} has only {len(cleaned['test_cases'])} test cases (need 5)")
                    
                    cleaned_questions.append(cleaned)
                
                # Store directly without strict Pydantic validation
                service.generated_questions = cleaned_questions
                
                service._log_tool("save_final_questions", "completed", f"Saved {len(service.generated_questions)} questions")
                service._log_progress("SAVE", f"Saved {len(service.generated_questions)} verified questions", 95)
                
                for i, q in enumerate(service.generated_questions):
                    service._log_question(i + 1, q.get('function_name', f'q{i+1}'), q.get('verified', False))
                
                return f"SUCCESS: Saved {len(service.generated_questions)} validated questions"
                
            except Exception as e:
                error = str(e)[:200]
                service._log_tool("save_final_questions", "failed", error)
                logger.error(f"save_final_questions error: {e}")
                return f"ERROR: {error}. Ensure questions is a list of 5 question objects."
        
        tools = [execute_python_code, recall_past_mistakes, record_lesson_learned, save_final_questions]
        
        # =================================================================
        # CREATE LLM AND AGENT
        # =================================================================
        
        self._log_progress("OPENAI", f"Connecting to OpenAI ({self.config.OPENAI_MODEL})...", 20)
        
        llm = ChatOpenAI(
            model=self.config.OPENAI_MODEL,
            temperature=0.7,
            api_key=self.config.OPENAI_API_KEY
        )
        
        # System prompt (same structure as v5.py)
        level_desc = self._get_level_description(level)
        
        # Get avoided topics based on fallback questions and existing pool questions
        default_avoid = ["add_numbers", "is_even", "sum_list", "max_of_three", "reverse_string"]
        if existing_titles:
            all_avoid = default_avoid + existing_titles
        else:
            all_avoid = default_avoid
        avoid_topics = ", ".join(all_avoid[:50])  # Limit to avoid context overflow
        
        # Topic suggestions for variety - matched to each difficulty level
        topic_suggestions = {
            "Beginner": [
                "temperature conversion (celsius_to_fahrenheit)",
                "check if palindrome (is_palindrome)",
                "count specific characters (count_digits)",
                "calculate average (calculate_average)",
                "find minimum/maximum in list (find_min)",
                "check prime number (is_prime)",
                "calculate power (power_of)",
                "reverse list (reverse_list)",
                "count words (word_count)",
                "check leap year (is_leap_year)",
                "sum of digits (digit_sum)",
                "first N fibonacci (fibonacci_sequence)",
                "check if sorted (is_sorted)",
                "remove duplicates (remove_duplicates)",
                "multiply list elements (product_of_list)"
            ],
            "Intermediate1": [
                "anagram check (is_anagram)",
                "binary search (binary_search)",
                "merge two sorted lists (merge_sorted)",
                "roman numeral to integer (roman_to_int)",
                "valid parentheses check (valid_brackets)",
                "rotate array by k positions (rotate_array)",
                "find missing number in sequence (find_missing)",
                "compress string RLE (compress_string)",
                "longest common prefix (common_prefix)",
                "remove duplicates from sorted list (unique_sorted)"
            ],
            "Intermediate2": [
                "group anagrams together (group_anagrams)",
                "two sum with hash map (two_sum)",
                "longest substring without repeating (longest_unique_substring)",
                "sliding window maximum (sliding_max)",
                "find all duplicates in array (find_duplicates)",
                "sort colors / Dutch flag (sort_colors)",
                "product of array except self (product_except_self)",
                "container with most water (max_water)",
                "3sum problem (three_sum)",
                "validate sudoku row/column (validate_sudoku)"
            ],
            "Specialist1": [
                "binary tree level order traversal (level_order)",
                "validate binary search tree (is_valid_bst)",
                "LRU cache implementation (lru_cache)",
                "word search in grid (word_search)",
                "generate all subsets (subsets)",
                "generate all permutations (permutations)",
                "coin change minimum coins (coin_change)",
                "decode ways count (decode_ways)",
                "maximum subarray sum (max_subarray)",
                "kth largest element (kth_largest)"
            ],
            "Specialist2": [
                "longest common subsequence (lcs)",
                "edit distance between strings (edit_distance)",
                "shortest path in graph (dijkstra)",
                "topological sort (topo_sort)",
                "number of islands BFS/DFS (count_islands)",
                "word ladder transformation (word_ladder)",
                "regular expression matching (regex_match)",
                "longest increasing subsequence (lis)",
                "minimum spanning tree (mst)",
                "serialize/deserialize binary tree (serialize_tree)"
            ]
        }
        
        topics = topic_suggestions.get(level, topic_suggestions["Beginner"])
        import random
        random.shuffle(topics)
        suggested = ", ".join(topics[:7])
        
        # Build the goal section based on whether we have an assigned title
        if assigned_title:
            goal_section = f"""YOUR ASSIGNED TASK: Create a coding question for the function: {assigned_title}

You MUST use this exact function name: {assigned_title}
Design a problem that makes sense for this function name at the {level} difficulty level."""
        else:
            goal_section = f"""YOUR GOAL: Generate exactly 1 UNIQUE, CREATIVE coding question, then SAVE it.

IMPORTANT - AVOID THESE COMMON QUESTIONS (they are overused):
- {avoid_topics}
- Do NOT use generic examples like "add two numbers" or "check even/odd"

SUGGESTED TOPICS (pick 1 unique idea, or create your own):
{suggested}"""
        
        system_prompt = f"""You are an expert {language.upper()} coding question generator for {level} level assessments.

DIFFICULTY LEVEL: {level_desc}

{goal_section}

WORKFLOW (EFFICIENT - minimize tool calls):
1. Call recall_past_mistakes() ONCE at the start
2. Generate 1 question with solution, sample_input, sample_output, and 5 test_cases
3. Call execute_python_code() ONCE to verify: run the solution with sample_input and confirm output matches sample_output
4. Call save_final_questions() with the complete question (it will verify again internally)

EFFICIENCY TIPS:
- Do NOT test each test case separately - just verify the sample works
- save_final_questions will reject if sample_output doesn't match

SELF-CORRECTION (if save_final_questions returns ERROR):
- If your sample_output was wrong: Fix it to match the actual output and call save_final_questions again
- If your solution code was buggy: Fix the code, call execute_python_code to verify the fix, then save_final_questions again
- Keep trying until save_final_questions returns SUCCESS

TOOLS:
- execute_python_code(code, function_name, test_input): Verify solution works - call ONCE with sample_input
- recall_past_mistakes(): Get lessons from past runs - call ONCE at start
- record_lesson_learned(lesson): Save a lesson for future - only if you learn something important
- save_final_questions(questions): Save the question (REQUIRED at the end, verifies internally)

CRITICAL - TEST CASE FORMAT & FUNCTION SIGNATURE RULES:
- For functions taking a SINGLE argument (number, string, list): use that value directly
  Example: input: "5" for a number, input: "[1, 2, 3]" for a list, input: "'hello'" for a string
  Function: def process(n): OR def process(nums): OR def process(s):
  
- For functions taking MULTIPLE arguments: use comma-separated values AND multiple parameters
  Example: input: "[1, 3, 5, 6], 5" for a list AND a number
  Function: def find_index(nums, target):  ← MUST have separate parameters!
  WRONG: def find_index(nums_target):  ← Do NOT pack into one parameter!
  
- FUNCTION SIGNATURE MUST MATCH TEST INPUT FORMAT:
  - If test input has commas separating values, function MUST have that many parameters
  - input: "3, 5" → def add(a, b):  (2 params)
  - input: "[1,2,3], 5, 'x'" → def process(nums, n, char):  (3 params)
  
- NEVER mix formats - if function takes a list, pass the WHOLE list as ONE argument
- sample_input and test case inputs MUST match how the function is called

TEST CASE REQUIREMENTS:
- Each question MUST have exactly 5 test cases
- 2 test cases with "visible": true (shown to candidate)
- 3 test cases with "visible": false (hidden, for final scoring)
- Include edge cases: empty inputs, single elements, negative numbers, etc.

EXAMPLE FORMAT for save_final_questions:
[
  {{
    "question_id": "q1",
    "function_name": "celsius_to_fahrenheit",
    "question_text": "Convert temperature from Celsius to Fahrenheit using: F = C * 9/5 + 32",
    "sample_input": "0",
    "sample_output": "32.0",
    "solution": "def celsius_to_fahrenheit(c):\\n    return c * 9/5 + 32",
    "test_cases": [
      {{"input": "0", "output": "32.0", "visible": true}},
      {{"input": "100", "output": "212.0", "visible": true}},
      {{"input": "-40", "output": "-40.0", "visible": false}},
      {{"input": "37", "output": "98.6", "visible": false}},
      {{"input": "-273", "output": "-459.4", "visible": false}}
    ],
    "verified": true
  }}
]

RULES:
- Verify the solution with execute_python_code before setting verified=true
- Use a CREATIVE, UNIQUE function name (not add_numbers, is_even, etc.)
- Functions taking a LIST should have ONE parameter, not multiple!
- The question MUST have exactly 5 test cases (2 visible, 3 hidden)
- Include edge cases: empty inputs, boundary values, negative numbers
- CRITICAL: sample_output MUST exactly match what the function returns for sample_input
- If save_final_questions returns ERROR, fix the issue and call it again
- Do NOT stop until save_final_questions returns SUCCESS"""

        # Create the ReAct agent (same as v5.py)
        self._log_progress("AGENT", "Creating LangGraph ReAct agent...", 25)
        
        agent = create_react_agent(
            model=llm,
            tools=tools,
            prompt=system_prompt,
            checkpointer=MemorySaver()
        )
        
        # =================================================================
        # RUN AGENT WITH STREAMING FOR REAL-TIME PROGRESS
        # =================================================================
        
        max_steps = getattr(self.config, 'MAX_AGENT_STEPS', 25)
        timeout = getattr(self.config, 'GENERATION_TIMEOUT', 120)
        
        thread_config = {
            "configurable": {"thread_id": f"gen-{datetime.now().isoformat()}"},
            "recursion_limit": max_steps
        }
        
        self._log_progress("AGENT", f"Agent starting (max {max_steps} steps)...", 30)
        
        try:
            if assigned_title:
                initial_message = HumanMessage(
                    content=f"Create a {level} level {language.upper()} coding question for function: {assigned_title}. "
                            "Be EFFICIENT - use minimum tool calls: "
                            "1) recall_past_mistakes once, "
                            "2) execute_python_code ONCE to verify sample_input produces sample_output, "
                            "3) save_final_questions with the complete question. "
                            f"The function MUST be named: {assigned_title}"
                )
            else:
                initial_message = HumanMessage(
                    content=f"Generate 1 {level} level {language.upper()} coding question. "
                            "Be EFFICIENT - use minimum tool calls: "
                            "1) recall_past_mistakes once, "
                            "2) execute_python_code ONCE to verify sample_input produces sample_output, "
                            "3) save_final_questions with the complete question. "
                            "Do NOT test each test case separately!"
                )
            
            # Stream the agent execution for real-time progress
            messages = []
            step_count = 0
            questions_detected = 0
            
            for event in agent.stream({"messages": [initial_message]}, thread_config, stream_mode="values"):
                step_count += 1
                event_messages = event.get("messages", [])
                
                if event_messages:
                    messages = event_messages  # Keep latest messages
                    last_msg = event_messages[-1]
                    
                    # Check for AI message with tool calls
                    if isinstance(last_msg, AIMessage):
                        if hasattr(last_msg, 'tool_calls') and last_msg.tool_calls:
                            for tc in last_msg.tool_calls:
                                tool_name = tc.get('name', 'unknown')
                                self._log_progress(
                                    "TOOL", 
                                    f"Agent calling: {tool_name}",
                                    min(35 + step_count * 3, 85)
                                )
                        elif last_msg.content:
                            # Check if agent is working on questions
                            content = str(last_msg.content).lower()
                            for i in range(1, 6):
                                if f"question {i}" in content or f"question #{i}" in content:
                                    if i > questions_detected:
                                        questions_detected = i
                                        self._log_progress(
                                            "GENERATE", 
                                            f"Working on question {i}/5...",
                                            35 + (i * 10)
                                        )
                                        break
                    
                    # Check for tool results
                    elif 'ToolMessage' in type(last_msg).__name__:
                        pass  # Tool results are logged in the tool functions
            
            elapsed = time.time() - start_time
            
            self._log_progress("AGENT", f"Agent completed: {len(messages)} messages, {self.tool_calls} tool calls", 85)
            
            # Check if we got questions from save_final_questions
            if self.generated_questions and len(self.generated_questions) >= 1:
                # Verify solutions one more time
                verified_questions = self._verify_solutions(self.generated_questions, language)
                verified_count = sum(1 for q in verified_questions if q.get('verified', False))
                
                self._log_progress("VERIFY", f"Final verification: {verified_count}/{len(verified_questions)} passed", 95)
                self._log_progress("COMPLETE", f"Generation complete in {elapsed:.1f}s", 100)
                
                if generation_logger and self.session_id:
                    generation_logger.log_complete(self.session_id, len(verified_questions), elapsed)
                
                return {
                    "success": True,
                    "questions": verified_questions,
                    "metadata": {
                        "language": language,
                        "level": level,
                        "model": self.config.OPENAI_MODEL,
                        "generation_time_seconds": round(elapsed, 2),
                        "method": "langgraph_agent",
                        "tool_calls": self.tool_calls,
                        "successful_verifications": self.successful_verifications,
                        "failed_verifications": self.failed_verifications,
                        "message_count": len(messages),
                        "max_steps": max_steps
                    }
                }
            else:
                # Try to extract questions from agent messages
                questions = self._extract_questions_from_messages(messages)
                
                if questions and len(questions) >= 1:
                    verified_questions = self._verify_solutions(questions[:1], language)
                    
                    self._log_progress("COMPLETE", f"Extracted and verified {len(verified_questions)} questions", 100)
                    
                    if generation_logger and self.session_id:
                        generation_logger.log_complete(self.session_id, len(verified_questions), elapsed)
                    
                    return {
                        "success": True,
                        "questions": verified_questions,
                        "metadata": {
                            "language": language,
                            "level": level,
                            "model": self.config.OPENAI_MODEL,
                            "generation_time_seconds": round(elapsed, 2),
                            "method": "langgraph_agent_extracted",
                            "tool_calls": self.tool_calls,
                            "message_count": len(messages)
                        }
                    }
                else:
                    self._log_progress("ERROR", f"Agent finished but only got {len(questions) if questions else 0} questions", 0)
                    self.memory.add_lesson(language, level, f"Agent didn't generate 1 question in {max_steps} steps")
                    
                    return {
                        "success": False,
                        "error": f"Agent completed but only generated {len(questions) if questions else 0} questions. Try again.",
                        "questions": questions or []
                    }
                    
        except Exception as e:
            elapsed = time.time() - start_time
            error_msg = str(e)
            
            logger.error(f"Agent generation failed after {elapsed:.1f}s: {error_msg}")
            self._log_progress("ERROR", f"Agent failed: {error_msg[:100]}", 0)
            
            if generation_logger and self.session_id:
                generation_logger.log_error(self.session_id, error_msg)
            
            # Record this failure as a lesson
            self.memory.add_lesson(language, level, f"Agent failed: {error_msg[:100]}")
            
            return {
                "success": False,
                "error": error_msg,
                "questions": []
            }
    
    def _extract_questions_from_messages(self, messages) -> List[Dict]:
        """Extract questions JSON from agent messages."""
        questions = []
        
        for msg in reversed(messages):
            content = getattr(msg, 'content', '') if hasattr(msg, 'content') else str(msg)
            
            if not content or not isinstance(content, str):
                continue
            
            try:
                # Look for JSON in code block
                if '```json' in content:
                    start = content.find('```json') + 7
                    end = content.find('```', start)
                    if end > start:
                        json_str = content[start:end].strip()
                        data = json.loads(json_str)
                        if "questions" in data:
                            questions = data["questions"]
                            break
                
                # Look for raw JSON with questions
                if '{' in content and '"questions"' in content:
                    start = content.find('{')
                    depth = 0
                    end = start
                    for i, c in enumerate(content[start:], start):
                        if c == '{':
                            depth += 1
                        elif c == '}':
                            depth -= 1
                            if depth == 0:
                                end = i + 1
                                break
                    
                    if end > start:
                        json_str = content[start:end]
                        data = json.loads(json_str)
                        if "questions" in data:
                            questions = data["questions"]
                            break
                            
            except json.JSONDecodeError:
                continue
        
        return questions
    
    def _verify_solutions(self, questions: List[Dict], language: str) -> List[Dict]:
        """Verify all solutions actually work by executing them."""
        verified_questions = []
        
        for i, q in enumerate(questions):
            function_name = q.get("function_name", "solution")
            solution = q.get("solution", "")
            sample_input = q.get("sample_input", "")
            sample_output = str(q.get("sample_output", "")).strip()
            
            if language == "python" and solution and sample_input:
                result = self._execute_python_code(solution, function_name, sample_input)
                actual_output = str(result.get("output", "")).strip()
                
                q["verified"] = (
                    result.get("success", False) and 
                    actual_output == sample_output
                )
                
                if not q["verified"]:
                    logger.warning(
                        f"Verification failed for {function_name}: "
                        f"expected '{sample_output}', got '{actual_output}'"
                    )
                    self._log_verification(i + 1, False, actual_output, result.get("error"))
                else:
                    self._log_verification(i + 1, True, actual_output)
            else:
                q["verified"] = True
            
            verified_questions.append(q)
        
        return verified_questions
    
    def generate(
        self,
        language: Literal["python", "sql"],
        level: str,
        use_agentic: bool = True,  # Ignored - always uses agent
        existing_titles: Optional[List[str]] = None,
        assigned_title: Optional[str] = None
    ) -> Dict:
        """
        Main entry point for question generation.
        Always uses LangGraph agent.
        
        Args:
            language: Programming language
            level: Difficulty level
            use_agentic: Ignored, always uses agent
            existing_titles: List of function names to avoid (for pool generation)
            assigned_title: If provided, agent MUST create question for this function name
        """
        if assigned_title:
            logger.info(f"Generating question for '{assigned_title}': {language}/{level}")
        else:
            logger.info(f"Generating questions: {language}/{level} using LangGraph agent")
        return self.generate_with_agent(language, level, existing_titles=existing_titles, assigned_title=assigned_title)
    
    def generate_for_user(
        self,
        user_email: str,
        language: Literal["python", "sql"],
        level: str,
        use_agentic: bool = True,  # Ignored - always uses agent
        existing_titles: Optional[List[str]] = None
    ) -> Dict:
        """
        Generate questions for a specific user.
        Returns a unique identifier: {username}-{language}-{level}-{timestamp}
        """
        # Generate the questions using LangGraph agent
        result = self.generate_with_agent(language, level, existing_titles=existing_titles)
        
        if result.get("success"):
            # Create unique identifier
            username = user_email.split('@')[0]
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            set_identifier = f"{username}-{language}-{level}-{timestamp}"
            
            result["set_identifier"] = set_identifier
            result["user_email"] = user_email
            
            logger.info(f"Generated question set: {set_identifier}")
        
        return result


# =============================================================================
# FALLBACK QUESTIONS (used when agent fails completely)
# =============================================================================

FALLBACK_QUESTIONS = {
    "python": {
        "Beginner": [
            {
                "question_id": "q1",
                "function_name": "add_numbers",
                "question_text": "Write a function that adds two numbers and returns the result.",
                "sample_input": "3, 5",
                "sample_output": "8",
                "solution": "def add_numbers(a, b):\n    return a + b",
                "test_cases": [
                    {"input": "3, 5", "output": "8", "visible": True},
                    {"input": "0, 0", "output": "0", "visible": True},
                    {"input": "-1, 1", "output": "0", "visible": False},
                    {"input": "100, 200", "output": "300", "visible": False},
                    {"input": "-5, -3", "output": "-8", "visible": False}
                ],
                "verified": True
            },
            {
                "question_id": "q2",
                "function_name": "is_even",
                "question_text": "Write a function that returns 'Even' if a number is even, 'Odd' otherwise.",
                "sample_input": "4",
                "sample_output": "Even",
                "solution": "def is_even(n):\n    return 'Even' if n % 2 == 0 else 'Odd'",
                "test_cases": [
                    {"input": "4", "output": "Even", "visible": True},
                    {"input": "7", "output": "Odd", "visible": True},
                    {"input": "0", "output": "Even", "visible": False},
                    {"input": "-2", "output": "Even", "visible": False},
                    {"input": "-3", "output": "Odd", "visible": False}
                ],
                "verified": True
            },
            {
                "question_id": "q3",
                "function_name": "sum_list",
                "question_text": "Write a function that returns the sum of all numbers in a list.",
                "sample_input": "[1, 2, 3, 4, 5]",
                "sample_output": "15",
                "solution": "def sum_list(nums):\n    return sum(nums)",
                "test_cases": [
                    {"input": "[1, 2, 3, 4, 5]", "output": "15", "visible": True},
                    {"input": "[10]", "output": "10", "visible": True},
                    {"input": "[]", "output": "0", "visible": False},
                    {"input": "[-1, 1]", "output": "0", "visible": False},
                    {"input": "[100, 200, 300]", "output": "600", "visible": False}
                ],
                "verified": True
            },
            {
                "question_id": "q4",
                "function_name": "max_of_three",
                "question_text": "Write a function that returns the maximum of three numbers.",
                "sample_input": "5, 10, 3",
                "sample_output": "10",
                "solution": "def max_of_three(a, b, c):\n    return max(a, b, c)",
                "test_cases": [
                    {"input": "5, 10, 3", "output": "10", "visible": True},
                    {"input": "1, 1, 1", "output": "1", "visible": True},
                    {"input": "-1, -5, -2", "output": "-1", "visible": False},
                    {"input": "0, 0, 1", "output": "1", "visible": False},
                    {"input": "100, 50, 75", "output": "100", "visible": False}
                ],
                "verified": True
            },
            {
                "question_id": "q5",
                "function_name": "reverse_string",
                "question_text": "Write a function that reverses a string.",
                "sample_input": "'hello'",
                "sample_output": "olleh",
                "solution": "def reverse_string(s):\n    return s[::-1]",
                "test_cases": [
                    {"input": "'hello'", "output": "olleh", "visible": True},
                    {"input": "'a'", "output": "a", "visible": True},
                    {"input": "''", "output": "", "visible": False},
                    {"input": "'Python'", "output": "nohtyP", "visible": False},
                    {"input": "'12345'", "output": "54321", "visible": False}
                ],
                "verified": True
            }
        ]
    }
}


def get_fallback_questions(language: str, level: str) -> List[Dict]:
    """Get fallback questions when agent fails."""
    lang_questions = FALLBACK_QUESTIONS.get(language, {})
    return lang_questions.get(level, lang_questions.get("Beginner", []))
