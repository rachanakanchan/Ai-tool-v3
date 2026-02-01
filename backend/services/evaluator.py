"""
Evaluator service for assessing candidate code submissions.
"""
from typing import Dict, List, Optional
from config import get_config
from services.code_executor import CodeExecutor


class Evaluator:
    """
    Evaluates candidate code submissions against test cases.
    """
    
    def __init__(self):
        self.executor = CodeExecutor()
        self.config = get_config()
    
    def evaluate_submission(
        self,
        code: str,
        function_name: str,
        test_cases: List[Dict],
        language: str = "python"
    ) -> Dict:
        """
        Evaluate a single question submission.
        
        Args:
            code: The submitted code
            function_name: Expected function name
            test_cases: List of test cases
            language: 'python' or 'sql'
        
        Returns:
            Evaluation result dict
        """
        if not code or not code.strip():
            return {
                "success": False,
                "error": "No code submitted",
                "passed": 0,
                "total": len(test_cases),
                "score_percent": 0,
                "results": []
            }
        
        passed, total, results = self.executor.run_all_test_cases(
            code=code,
            function_name=function_name,
            test_cases=test_cases,
            language=language
        )
        
        score = round((passed / total) * 100) if total > 0 else 0
        
        # Filter results for visible test cases only (for response)
        visible_results = [r for r in results if r.get("visible", False)]
        
        return {
            "success": True,
            "passed": passed,
            "total": total,
            "score_percent": score,
            "is_passing": score >= self.config.PASS_PERCENTAGE,
            "visible_results": visible_results,
            "all_results": results  # For internal use
        }
    
    def evaluate_assessment(
        self,
        submissions: List[Dict],
        questions: List[Dict],
        language: str = "python"
    ) -> Dict:
        """
        Evaluate a full assessment (multiple questions).
        
        Args:
            submissions: List of {question_index, code} dicts
            questions: List of question dicts with test_cases
            language: 'python' or 'sql'
        
        Returns:
            Assessment evaluation result
        """
        results_per_question = []
        total_passed_cases = 0
        total_cases = 0
        questions_passed = 0
        
        # Create index map for submissions (accept both questionIndex and question_index)
        submission_map = {s.get("questionIndex", s.get("question_index")): s["code"] for s in submissions}
        
        for i, question in enumerate(questions):
            code = submission_map.get(i, "")
            test_cases = question.get("test_cases", question.get("testCases", []))
            function_name = question.get("function_name", question.get("function", "solution"))
            
            if code:
                result = self.evaluate_submission(
                    code=code,
                    function_name=function_name,
                    test_cases=test_cases,
                    language=language
                )
            else:
                result = {
                    "success": False,
                    "error": "No code submitted",
                    "passed": 0,
                    "total": len(test_cases),
                    "score_percent": 0,
                    "is_passing": False,
                    "visible_results": [],
                    "all_results": []
                }
            
            total_passed_cases += result["passed"]
            total_cases += result["total"]
            
            if result.get("is_passing", False):
                questions_passed += 1
            
            results_per_question.append({
                "question_index": i,
                "passed_test_cases": result["passed"],
                "total_test_cases": result["total"],
                "score_percent": result["score_percent"],
                "is_passing": result.get("is_passing", False),
                "visible_results": result.get("visible_results", [])
            })
        
        overall_score = round((total_passed_cases / total_cases) * 100) if total_cases > 0 else 0
        passed = overall_score >= self.config.PASS_PERCENTAGE
        
        return {
            "success": True,
            "overall_score": overall_score,
            "passed": passed,
            "questions_passed": questions_passed,
            "total_questions": len(questions),
            "total_passed_cases": total_passed_cases,
            "total_cases": total_cases,
            "results_per_question": results_per_question
        }

