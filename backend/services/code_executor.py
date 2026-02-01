"""
Code execution service for running and verifying Python/SQL solutions.
Adapted from hackathon/coding_questions_workflow_v5.py
"""
import subprocess
import tempfile
import os
import sqlite3
import time
import traceback
from typing import Dict, List, Optional, Tuple
from config import get_config


class CodeExecutor:
    """
    Executes Python and SQL code safely with timeout protection.
    Supports level-specific timeouts for different difficulty levels.
    """
    
    def __init__(self, timeout: Optional[int] = None, level: Optional[str] = None):
        config = get_config()
        
        # Priority: explicit timeout > level-specific > default
        if timeout is not None:
            self.timeout = timeout
        elif level and hasattr(config, 'LEVEL_TIMEOUTS'):
            self.timeout = config.LEVEL_TIMEOUTS.get(level, config.CODE_EXECUTION_TIMEOUT)
        else:
            self.timeout = config.CODE_EXECUTION_TIMEOUT
        
        self.level = level
    
    def execute_python(
        self, 
        code: str, 
        function_name: str, 
        test_input: str = ""
    ) -> Dict:
        """
        Execute Python code and return the result.
        
        Args:
            code: The Python code to execute
            function_name: The function to call
            test_input: Input to pass to the function
        
        Returns:
            dict with 'success', 'output', 'error', 'execution_time_ms'
        """
        start_time = time.time()
        
        # Build test script
        test_script = f'''
{code}

# Run the function with test input
import json
import ast

def parse_input(test_input):
    """Parse test input into function arguments - DYNAMIC TYPE HANDLING.
    
    Strategy:
    1. Try parsing entire input as Python literal first
    2. If successful, determine arg count based on result type:
       - Tuple: multiple args (fn(a, b) style)
       - Everything else (list, dict, set, int, str, etc.): single arg
    3. If parsing fails, try comma-split for multiple primitive args
    """
    # Handle empty/None
    if test_input is None:
        return []
    if test_input == '' or (isinstance(test_input, str) and test_input.strip() == ''):
        return []
    
    # If already parsed (not a string), wrap as single arg
    if not isinstance(test_input, str):
        return [test_input]
    
    test_input = test_input.strip()
    if not test_input:
        return []
    
    # STEP 1: Try to parse entire input as Python literal
    try:
        parsed = ast.literal_eval(test_input)
        
        # Tuple = multiple arguments: "(1, 2)" -> fn(1, 2)
        if isinstance(parsed, tuple):
            return list(parsed)
        
        # Everything else = single argument:
        # - list: "[1,2,3]" -> fn([1,2,3])
        # - dict: "{...}" -> fn({...})
        # - set: "{1,2,3}" -> fn({1,2,3})
        # - int/float: "42" -> fn(42)
        # - str: "'hello'" -> fn("hello")
        # - bool: "True" -> fn(True)
        return [parsed]
        
    except (ValueError, SyntaxError):
        pass  # Not a valid Python literal, continue
    
    # STEP 2: Try comma-separated primitives (e.g., "3, 5" -> fn(3, 5))
    if ',' in test_input:
        parts = []
        for part in test_input.split(','):
            part = part.strip()
            if not part:
                continue
            try:
                parts.append(ast.literal_eval(part))
            except:
                # Keep as string
                parts.append(part)
        if parts:
            return parts
    
    # STEP 3: Single unparseable value - return as string
    return [test_input]

try:
    test_input = {repr(test_input)}
    args = parse_input(test_input)
    
    if len(args) == 0:
        result = {function_name}()
    else:
        result = {function_name}(*args)
    
    print(result)
except Exception as e:
    print(f"ERROR: {{e}}")
'''
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(test_script)
            temp_path = f.name
        
        try:
            result = subprocess.run(
                ['python3', temp_path],
                capture_output=True,
                text=True,
                timeout=self.timeout
            )
            
            elapsed_ms = int((time.time() - start_time) * 1000)
            
            if result.returncode == 0:
                output = result.stdout.strip()
                # Check if output contains error
                if output.startswith("ERROR:"):
                    return {
                        "success": False,
                        "error": output[6:].strip(),
                        "output": None,
                        "execution_time_ms": elapsed_ms
                    }
                return {
                    "success": True,
                    "output": output,
                    "stderr": result.stderr.strip() if result.stderr else None,
                    "execution_time_ms": elapsed_ms
                }
            else:
                return {
                    "success": False,
                    "error": result.stderr.strip() or "Non-zero exit code",
                    "output": result.stdout.strip() if result.stdout else None,
                    "execution_time_ms": elapsed_ms
                }
                
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": f"Execution timed out after {self.timeout} seconds",
                "output": None,
                "execution_time_ms": self.timeout * 1000
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Execution failed: {str(e)}",
                "output": None,
                "execution_time_ms": int((time.time() - start_time) * 1000)
            }
        finally:
            try:
                os.unlink(temp_path)
            except OSError:
                pass
    
    def execute_sql(
        self,
        ddl_and_data: str,
        query: str
    ) -> Dict:
        """
        Execute a SQL query against an in-memory SQLite database.
        
        Args:
            ddl_and_data: SQL statements to create tables and insert data
            query: The SQL query to execute
        
        Returns:
            dict with 'success', 'results', 'columns', 'error'
        """
        start_time = time.time()
        conn = None
        
        try:
            conn = sqlite3.connect(':memory:')
            cursor = conn.cursor()
            
            # Execute DDL and data setup
            cursor.executescript(ddl_and_data)
            
            # Execute the query
            cursor.execute(query)
            
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            rows = cursor.fetchall()
            
            results = [dict(zip(columns, row)) for row in rows] if columns else rows
            
            elapsed_ms = int((time.time() - start_time) * 1000)
            
            return {
                "success": True,
                "columns": columns,
                "results": results,
                "row_count": len(rows),
                "execution_time_ms": elapsed_ms
            }
            
        except Exception as e:
            elapsed_ms = int((time.time() - start_time) * 1000)
            return {
                "success": False,
                "error": str(e),
                "traceback": traceback.format_exc(),
                "execution_time_ms": elapsed_ms
            }
        finally:
            if conn:
                conn.close()
    
    def run_test_case(
        self,
        code: str,
        function_name: str,
        test_input: str,
        expected_output: str,
        language: str = "python"
    ) -> Dict:
        """
        Run a single test case and compare output.
        
        Returns:
            dict with 'passed', 'actual', 'expected', 'error'
        """
        if language == "python":
            result = self.execute_python(code, function_name, test_input)
        else:
            # For SQL, test_input would be DDL
            result = self.execute_sql(test_input, code)
        
        if not result["success"]:
            return {
                "passed": False,
                "input": test_input,  # Include input for frontend display
                "actual": result.get("error", "Execution failed"),
                "expected": expected_output,
                "error": result.get("error"),
                "execution_time_ms": result.get("execution_time_ms", 0)
            }
        
        actual = str(result["output"]).strip() if language == "python" else str(result.get("results", []))
        expected = str(expected_output).strip()
        
        passed = actual == expected
        
        response = {
            "passed": passed,
            "input": test_input,  # Include input for frontend display
            "actual": actual,
            "expected": expected,
            "execution_time_ms": result.get("execution_time_ms", 0)
        }
        
        # Only include error key if there's an actual error
        if not passed:
            response["error"] = None  # Explicitly None means output mismatch, not execution error
        
        return response
    
    def run_all_test_cases(
        self,
        code: str,
        function_name: str,
        test_cases: List[Dict],
        language: str = "python"
    ) -> Tuple[int, int, List[Dict]]:
        """
        Run all test cases for a solution.
        
        Args:
            code: The solution code
            function_name: Function to call
            test_cases: List of {input, output, visible} dicts
            language: 'python' or 'sql'
        
        Returns:
            Tuple of (passed_count, total_count, results_list)
        """
        results = []
        passed_count = 0
        
        for tc in test_cases:
            result = self.run_test_case(
                code=code,
                function_name=function_name,
                test_input=tc.get("input", tc.get("input_value", "")),
                expected_output=tc.get("output", tc.get("expected_output", "")),
                language=language
            )
            
            result["visible"] = tc.get("visible", False)
            results.append(result)
            
            if result["passed"]:
                passed_count += 1
        
        return passed_count, len(test_cases), results

