import json
import os
from datetime import datetime
from typing import List, Dict, Any

class NeuralMemory:
    """
    Experimental Memory System for Hydra Ops.
    Stores 'Short-term Memory' (Recent failures/successes) to prevent
    the Neural Stack from repeating the same mistakes.
    """
    def __init__(self, memory_file: str = None):
        if memory_file is None:
            memory_file = os.path.expanduser("~/.hydra_ops/memory.json")
        self.memory_file = memory_file
        self._ensure_dir()

    def _ensure_dir(self):
        os.makedirs(os.path.dirname(self.memory_file), exist_ok=True)
        if not os.path.exists(self.memory_file):
            with open(self.memory_file, "w", encoding="utf-8") as f:
                json.dump({"experiences": []}, f)

    def record_experience(self, error_hash: str, patch: str, success: bool, feedback: str):
        """Records a repair attempt to local memory."""
        try:
            with open(self.memory_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except:
            data = {"experiences": []}

        experience = {
            "timestamp": datetime.now().isoformat(),
            "error_hash": error_hash,
            "patch_preview": patch[:200] + "..." if len(patch) > 200 else patch,
            "success": success,
            "feedback": feedback
        }
        
        # Keep only last 50 experiences to prevent prompt bloating
        data["experiences"].insert(0, experience)
        data["experiences"] = data["experiences"][:50]

        with open(self.memory_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def get_relevant_experiences(self, error_context: str) -> str:
        """
        Retrieves relevant past experiences for a given error.
        Simple implementation: matches by 'error_hash' or keywords.
        """
        try:
            with open(self.memory_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except:
            return ""

        relevant = []
        # Simple heuristic: find experiences with similar errors
        error_keywords = set(error_context.lower().split())
        
        for exp in data.get("experiences", []):
            # If the specific error has been seen or it's a success
            if exp["success"] or any(k in exp["feedback"].lower() for k in error_keywords if len(k) > 4):
                status = "SUCCESS" if exp["success"] else "FAILED"
                relevant.append(f"- [{status}] Previous feedback: {exp['feedback']}")
        
        if not relevant:
            return ""
            
        return "\n### PAST EXPERIENCES (NEURAL MEMORY):\n" + "\n".join(relevant[:5])
