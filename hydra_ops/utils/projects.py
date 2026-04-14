import json
import os
from typing import List, Dict

class ProjectManager:
    def __init__(self, storage_file: str = None):
        if storage_file is None:
            storage_file = os.path.expanduser("~/.hydra_ops/recent_projects.json")
        self.storage_file = storage_file
        self._ensure_dir()

    def _ensure_dir(self):
        os.makedirs(os.path.dirname(self.storage_file), exist_ok=True)
        if not os.path.exists(self.storage_file):
            with open(self.storage_file, "w", encoding="utf-8") as f:
                json.dump([], f)

    def load_projects(self) -> List[Dict[str, str]]:
        try:
            with open(self.storage_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def save_projects(self, projects: List[Dict[str, str]]):
        with open(self.storage_file, "w", encoding="utf-8") as f:
            json.dump(projects, f, indent=2)

    def add_project(self, target_log: str):
        target_dir = os.path.dirname(os.path.abspath(target_log))
        projects = self.load_projects()
        
        # Remove if exists to move to top
        projects = [p for p in projects if p["log_path"] != target_log]
        
        name = os.path.basename(target_dir)
        if not name:
             name = os.path.basename(os.getcwd())

        projects.insert(0, {
            "log_path": target_log,
            "project_dir": target_dir,
            "name": name
        })
        
        # Keep top 10
        projects = projects[:10]
        self.save_projects(projects)
