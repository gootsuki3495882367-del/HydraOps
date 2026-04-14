import json
import os
from datetime import datetime
from typing import Dict, Any, List

class HistoryManager:
    def __init__(self, history_file: str = None):
        if history_file is None:
            history_file = os.path.expanduser("~/.hydra_ops/history.json")
        self.history_file = history_file
        self._ensure_dir()

    def _ensure_dir(self):
        os.makedirs(os.path.dirname(self.history_file), exist_ok=True)
        if not os.path.exists(self.history_file):
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump([], f)

    def add_entry(self, entry: Dict[str, Any]):
        """Adds a new event entry to the history."""
        try:
            with open(self.history_file, "r", encoding="utf-8") as f:
                history = json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            history = []

        entry["timestamp"] = datetime.now().isoformat()
        if "id" not in entry:
            entry["id"] = f"evt-{int(datetime.now().timestamp())}"
        
        history.append(entry)
        
        with open(self.history_file, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2)

    def log_code_repair(self, success: bool, title: str, target: str, patch: str, feedback: str, usage: Dict[str, Any] = None):
        self.add_entry({
            "type": "code_repair",
            "success": success,
            "title": title,
            "target": target,
            "patch": patch,
            "feedback": feedback,
            "usage": usage or {}
        })

    def log_db_optimization(self, success: bool, query: str, baseline: float, optimized: float, migrations: List[str]):
        improvement = ((baseline - optimized) / baseline * 100) if baseline > 0 else 0
        self.add_entry({
            "type": "db_optimization",
            "success": success,
            "query": query,
            "baseline": baseline,
            "optimized": optimized,
            "improvement": improvement,
            "migrations": migrations
        })

    def start_mission(self, mission_type: str, title: str, target: str) -> str:
        """Starts a tracking mission and returns its unique ID."""
        mission_id = f"mission-{int(datetime.now().timestamp())}-{os.urandom(2).hex()}"
        self.add_entry({
            "id": mission_id,
            "type": mission_type,
            "status": "in_progress",
            "title": title,
            "target": target,
            "progress": 0,
            "feedback": "Mission initialized...",
            "steps": []
        })
        return mission_id

    def update_mission(self, mission_id: str, progress: int, feedback: str, step_label: str = None):
        """Updates the status and progress of an existing mission."""
        try:
            with open(self.history_file, "r", encoding="utf-8") as f:
                history = json.load(f)
        except:
            return

        for entry in history:
            if entry.get("id") == mission_id:
                entry["progress"] = progress
                entry["feedback"] = feedback
                if step_label:
                    if "steps" not in entry: entry["steps"] = []
                    entry["steps"].append({"label": step_label, "timestamp": datetime.now().isoformat()})
                break

        with open(self.history_file, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2)

    def complete_mission(self, mission_id: str, success: bool, final_data: Dict[str, Any]):
        """Finalizes a mission with success/failure and final payloads."""
        try:
            with open(self.history_file, "r", encoding="utf-8") as f:
                history = json.load(f)
        except:
            return

        for entry in history:
            if entry.get("id") == mission_id:
                entry["status"] = "completed"
                entry["success"] = success
                entry["progress"] = 100
                entry.update(final_data)
                break

        with open(self.history_file, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2)

    def archive_stalled_missions(self):
        """Marks all 'in_progress' missions as 'stalled' to clean up the dashboard."""
        try:
            with open(self.history_file, "r", encoding="utf-8") as f:
                history = json.load(f)
        except:
            return False

        changed = False
        for item in history:
            if item.get("status") == "in_progress":
                item["status"] = "failed"
                item["success"] = False
                item["feedback"] = "Mission stalled or process was terminated unexpectedly."
                item["progress"] = 100
                changed = True
        
        if changed:
            with open(self.history_file, "w", encoding="utf-8") as f:
                json.dump(history, f, indent=2)
        return changed
