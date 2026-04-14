from rich.console import Console
from hydra_ops.dispatcher.factory import ModelFactory
from hydra_ops.healer.engine import Healer
from hydra_ops.verifier.tester import Tester
from hydra_ops.utils.vcs import GitHubIntegrator
import json
from hydra_ops.verifier.evaluator import Evaluator
from hydra_ops.utils.patcher import apply_unified_diff
from hydra_ops.integrations.github import GitHubClient
from hydra_ops.utils.history import HistoryManager
from hydra_ops.utils.memory import NeuralMemory
from hydra_ops.utils.notifier import NotificationManager
import os
import re
import time
import shutil
import sys
import hashlib

console = Console()

class OpsLoop:
    def __init__(self, config_path: str = "config.yaml", max_retries: int = 3):
        self.factory = ModelFactory(config_path)
        self.healer = Healer(self.factory)
        self.tester = Tester()
        self.evaluator = Evaluator(self.factory)
        self.history = HistoryManager()
        self.memory = NeuralMemory()
        self.notifier = NotificationManager(self.factory.config)
        self.console = Console()
        self.max_retries = max_retries
        self.github = None
        
        # Try to initialize GitHub client if config exists
        try:
            gh_config = self.factory.config.get("integrations", {}).get("github", {})
            token = gh_config.get("token") or os.getenv("GITHUB_TOKEN")
            repo = gh_config.get("repo") or os.getenv("GITHUB_REPO")
            if token and repo:
                self.github = GitHubClient(token=token, repo_name=repo)
        except Exception as e:
            console.print(f"[yellow]GitHub integration skipped: {e}[/yellow]")

    def run_cycle(self, log_analysis: str, code_context: str = "", initial_usage: dict = None):
        """
        The collaborative Ops Cycle: Healer <-> Verifier loop.
        """
        console.print("[bold magenta]Starting HydraOps Collaborative Ops Cycle...[/bold magenta]")
        
        # Start Mission Tracking
        mission_id = self.history.start_mission("code_repair", "Neural Code Repair", "multiple")
        
        current_report = log_analysis
        current_context = code_context
        total_usage = initial_usage or {}
        backups = {}
        
        # Unique hash for this specific error to track in memory
        error_hash = hashlib.md5(log_analysis.encode()).hexdigest()

        for attempt in range(1, self.max_retries + 1):
            console.print(f"\n[bold yellow]Repair attempt {attempt}/{self.max_retries}[/bold yellow]")
            self.history.update_mission(mission_id, progress=10 + (attempt-1)*20, 
                                      feedback=f"Attempt {attempt}: Synthesizing fix...", 
                                      step_label=f"Synthesis (Attempt {attempt})")
            
            # 1. Healer Stage: Generate Patch
            console.print(f"[cyan]Healer ({self.factory.get_model_name('healer_model')}) is synthesizing fix...[/cyan]")
            patch, reasoning, h_usage = self.healer.generate_patch(current_report, current_context)
            if h_usage:
                for k, v in h_usage.items():
                    if isinstance(v, (int, float)): total_usage[k] = total_usage.get(k, 0) + v
            
            if not patch:
                console.print("[bold red]Healer failed to generate a patch.[/bold red]")
                self.history.update_mission(mission_id, progress=50, feedback="Healer failed to generate patch.", reasoning=reasoning)
                self.notifier.notify_failure("Healer Failed", f"Could not generate patch for: {current_report[:50]}...")
                break
                
            console.print(f"[green]Patch generated.[/green]")
            self.history.update_mission(mission_id, progress=20 + (attempt-1)*20, 
                                      feedback=f"Attempt {attempt}: Patch generated, applying...", 
                                      step_label="Patch Application")
            
            # Identify target files
            target_files = re.findall(r"\+\+\+ b/(.+)", patch)
            for f_path in target_files:
                f_path = f_path.strip()
                if os.path.exists(f_path) and f_path not in backups:
                    with open(f_path, "r", encoding="utf-8", errors="ignore") as f:
                        backups[f_path] = f.read()

            # 2. Apply Patch locally
            success, message = apply_unified_diff(patch)
            if not success:
                console.print(f"[red]Failed to apply patch: {message}[/red]")
                current_report = f"The previous patch failed to apply. Error: {message}\nPlease ensure you provide a valid standard Git Diff."
                self.history.update_mission(mission_id, progress=25 + (attempt-1)*20, feedback=f"Patch apply error: {message}")
                continue
            
            # 3. Verifier Stage: Run Tests
            self.history.update_mission(mission_id, progress=30 + (attempt-1)*20, 
                                      feedback=f"Attempt {attempt}: Running verification tests...", 
                                      step_label="Verification")
            console.print("[cyan]Verifier is detecting environment and running pytest...[/cyan]")
            test_success, raw_logs = self.tester.run_pytest()
            
            # 4. Verifier Stage: AI Evaluation
            console.print(f"[cyan]Verifier ({self.factory.get_model_name('verifier_model')}) is evaluating logs...[/cyan]")
            repair_success, feedback, v_usage = self.evaluator.evaluate_logs(raw_logs)
            if v_usage:
                 for k, v in v_usage.items():
                    if isinstance(v, (int, float)): total_usage[k] = total_usage.get(k, 0) + v
            
            if repair_success:
                console.print("[bold green]Verification PASSED! The issue has been fixed.[/bold green]")
                title = f"Auto-fix for {', '.join(target_files) if target_files else 'unknown'}"
                
                self.history.complete_mission(mission_id, success=True, final_data={
                    "title": title,
                    "target": ", ".join(target_files),
                    "patch": patch,
                    "feedback": feedback,
                    "usage": total_usage,
                    "reasoning": reasoning
                })
                self.notifier.notify_success("Mission Complete", f"Successfully patched: {target_files[0] if target_files else 'code'}")

                # Record success to memory
                self.memory.record_experience(error_hash, patch, True, feedback)
                
                # Success - Submit PR if configured
                self._apply_and_submit(patch, self.factory.get_model_name('healer_model'), self.factory.get_model_name('verifier_model'), log_analysis)
                return True, total_usage
            else:
                console.print(f"[bold red]Verification FAILED:[/bold red] {feedback}")
                current_report = f"Previous repair attempt failed.\nFeedback from Verifier: {feedback}\nTest Logs:\n{raw_logs[:2000]}"
                
                # Record failure to memory for immediate feedback
                self.memory.record_experience(error_hash, patch, False, feedback)

                # REVERT
                for f_path, content in backups.items():
                    with open(f_path, "w", encoding="utf-8") as f:
                        f.write(content)
        
        # Log final failure
        self.history.complete_mission(mission_id, success=False, final_data={
            "title": "Exhausted Retry Limit",
            "feedback": "HydraOps could not resolve the issue after maximum retries.",
            "usage": total_usage,
            "reasoning": "AI attempts failed to pass verification tests across all retry cycles."
        })
        self.notifier.notify_failure("Max Retries Exceeded", "HydraOps could not resolve the issue after maximum retries.")
        return False, total_usage

    def _apply_and_submit(self, patch: str, healer_info: str, verifier_info: str, original_analysis: str):
        if not self.github:
            console.print("[yellow]GitHub client not configured. Patch remains applied locally.[/yellow]")
            return

        branch_name = f"fix/auto-patch-{int(time.time())}"
        
        console.print(f"[bold blue]Creating GitHub Pull Request...[/bold blue]")
        
        pr_body = (
            f"## HydraOps Ops Auto-Patch\n\n"
            f"### Sentinel Analysis\n{original_analysis}\n\n"
            f"### Generated Patch\n```diff\n{patch}\n```\n\n"
            f"---\n"
            f"Generated by: **{healer_info}**\n"
            f"Verified by: **{verifier_info}** via pytest execution."
        )

        try:
            pr = self.github.create_pull_request(
                branch=branch_name,
                title=f"BugFix: Automated patch for detected logs",
                body=pr_body
            )
            console.print(f"[bold green]PR Created Successfully: {pr.html_url}[/bold green]")
        except Exception as e:
            console.print(f"[bold red]Failed to create PR: {e}[/bold red]")
