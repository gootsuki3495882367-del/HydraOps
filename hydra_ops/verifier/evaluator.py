from typing import Tuple
from hydra_ops.dispatcher.factory import ModelFactory

VERIFIER_SYSTEM_PROMPT = """
You are a Quality Assurance engineer. Your task is to analyze test logs and determine if a bug fix was successful.

Rules:
1. Examine the pytest output carefully.
2. If all tests passed, indicate success.
3. If tests failed, analyze the failure reasons and describe them briefly.
4. Your response must be in JSON format: {"success": true/false, "reason": "..."}
"""

VERIFIER_USER_PROMPT_TEMPLATE = """
Test Logs:
{logs}

Did the fix work? Please provide your evaluation in JSON.
"""

class Evaluator:
    def __init__(self, factory: ModelFactory):
        self.factory = factory

    def evaluate_logs(self, logs: str) -> Tuple[bool, str, dict]:
        """
        Calls the verifier_model to evaluate if the tests indicate success.
        Returns (success, feedback, usage).
        """
        user_prompt = VERIFIER_USER_PROMPT_TEMPLATE.format(logs=logs)
        
        messages = [
            {"role": "system", "content": VERIFIER_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt}
        ]
        
        usage = {}
        try:
            response = self.factory.call_model("verifier_model", messages, response_format={"type": "json_object"})
            usage = getattr(response, 'usage', {})
            if hasattr(usage, 'dict'): usage = usage.dict()
            
            import json
            result = json.loads(response.choices[0].message.content)
            return result.get("success", False), result.get("reason", "No reason provided."), usage
        except Exception as e:
            # Fallback if JSON parsing fails or model doesn't support response_format
            print(f"[Evaluator] Error parsing model response: {e}")
            # Simple heuristic
            if "PASSED" in logs and "FAILED" not in logs:
                return True, "Automated check: tests passed.", usage
            return False, f"Failed to parse evaluation, logs indicate potential failure. {str(e)}", usage
