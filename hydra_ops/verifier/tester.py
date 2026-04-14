import subprocess
import os
import shutil
import sys
from typing import Tuple

class Tester:
    def __init__(self, workspace: str = "."):
        self.workspace = workspace

    def detect_environment(self) -> str:
        """
        Detects if pytest is available in the environment.
        """
        if shutil.which("pytest"):
            return "pytest"
        return "none"

    def run_pytest(self) -> Tuple[bool, str]:
        """
        Runs pytest and captures the output.
        Returns (success, logs).
        """
        env = self.detect_environment()
        if env == "none":
            return False, "Error: pytest not found in environment."

        print(f"[Tester] Running pytest in {self.workspace}...")
        try:
            # Run pytest and capture stdout and stderr using sys.executable to ensure we use the correct env
            result = subprocess.run(
                [sys.executable, "-m", "pytest", "--color=no"],
                cwd=self.workspace,
                capture_output=True,
                text=True,
                timeout=60 # 1 minute timeout for tests
            )
            
            success = result.returncode == 0
            logs = result.stdout + "\n" + result.stderr
            return success, logs
        except subprocess.TimeoutExpired:
            return False, "Error: Pytest timed out after 60 seconds."
        except Exception as e:
            return False, f"Error running pytest: {str(e)}"
