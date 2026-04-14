import time
import os
import re
from typing import Dict, Any, List
from hydra_ops.integrations.database import DatabaseClient
from hydra_ops.integrations.github import GitHubClient
from hydra_ops.utils.history import HistoryManager
from rich.console import Console
from rich.table import Table

import threading
from hydra_ops.dispatcher.factory import ModelFactory

console = Console()
_db_lock = threading.Lock()

class ArchitectVerifier:
    def __init__(self, test_db_client: DatabaseClient, github_client: GitHubClient = None, config_path: str = "config.yaml"):
        self.db = test_db_client
        self.github = github_client
        self.history = HistoryManager()
        self.factory = ModelFactory(config_path)
        
        # Load Architect specific settings
        arch_cfg = self.factory.config.get("architect", {})
        self.threshold = arch_cfg.get("threshold", 30.0)
        self.measure_runs = arch_cfg.get("runs", 3)
        self.do_cleanup = arch_cfg.get("cleanup", True)

    def verify_and_report(self, original_sql: str, reasoner_result: Dict[str, Any]):
        """
        Applies optimizations, measures performance (multi-run average), and submits PR if successful.
        Includes mandatory cleanup.
        """
        with _db_lock:
            console.print("[bold cyan]Architect-Verifier: Locked Database for exclusive performance testing...[/bold cyan]")
            applied_migrations = []
            try:
                # 1. Baseline measurement (Average of N runs)
                baseline_times = []
                for i in range(self.measure_runs):
                    baseline_times.append(self.db.measure_execution_time(original_sql))
                baseline_time = sum(baseline_times) / len(baseline_times)
                console.print(f"[dim]Baseline time (avg of {self.measure_runs}): {baseline_time:.4f}s[/dim]")
                
                # 2. Apply migrations (indices)
                for migration in reasoner_result.get("migrations", []):
                    if self.db.execute_sql(migration):
                        applied_migrations.append(migration)
                
                # 3. Optimized measurement
                optimized_sql = reasoner_result.get("rewritten_sql") or original_sql
                optimized_times = []
                for i in range(self.measure_runs):
                    optimized_times.append(self.db.measure_execution_time(optimized_sql))
                optimized_time = sum(optimized_times) / len(optimized_times)
                console.print(f"[dim]Optimized time (avg of {self.measure_runs}): {optimized_time:.4f}s[/dim]")
                
                # 4. Calculation
                improvement = 0
                if baseline_time > 0:
                    improvement = (baseline_time - optimized_time) / baseline_time * 100
                    
                console.print(f"[bold]Performance Improvement: [green]{improvement:.2f}%[/green][/bold]")
                
                # 5. Threshold check
                success = improvement >= self.threshold
                
                if success:
                    console.print(f"[bold green]Success! Improvement threshold (>{self.threshold}%) met.[/bold green]")
                    self._submit_to_github(original_sql, optimized_sql, applied_migrations, improvement, baseline_time, optimized_time)
                else:
                    console.print(f"[bold red]Verification failed: Improvement did not reach {self.threshold}%.[/bold red]")
                    
                # Log to history
                self.history.log_db_optimization(
                    success=success,
                    query=original_sql,
                    baseline=baseline_time,
                    optimized=optimized_time,
                    migrations=applied_migrations
                )

                return {
                    "success": success,
                    "improvement": improvement,
                    "baseline": baseline_time,
                    "optimized": optimized_time
                }

            finally:
                if self.do_cleanup and applied_migrations:
                    self._cleanup_migrations(applied_migrations)

    def _cleanup_migrations(self, migrations: List[str]):
        """Reverses the migrations to leave the test DB clean."""
        console.print("[dim]Architect-Verifier: Cleaning up temporary indices...[/dim]")
        for m in migrations:
            if "CREATE INDEX" in m.upper():
                # Simple heurist: Extract index name and table
                # CREATE INDEX idx_name ON table_name(...)
                match = re.search(r"CREATE INDEX (\w+) ON (\w+)", m, re.IGNORECASE)
                if match:
                    idx_name, table_name = match.groups()
                    drop_sql = f"DROP INDEX {idx_name} ON {table_name};"
                    self.db.execute_sql(drop_sql)
            # More complex cleanup could be added for other migration types

    def _submit_to_github(self, original, optimized, migrations, improvement, t1, t2):
        if not self.github:
            console.print("[yellow]GitHub client not configured. Skipping PR.[/yellow]")
            return

        branch_name = f"perf/db-optimization-{int(time.time())}"
        title = "[HydraOps-Performance] 数据库查询优化建议"
        
        report = (
            f"## HydraOps Performance Report\n\n"
            f"### 🚀 性能提升详情\n"
            f"- **提升比例**: `{improvement:.2f}%`\n"
            f"- **原始耗时**: `{t1:.4f}s`\n"
            f"- **优化后耗时**: `{t2:.4f}s`\n\n"
            f"### 🛠 优化动作\n"
        )
        
        if migrations:
            report += "#### 新增索引:\n```sql\n" + "\n".join(migrations) + "\n```\n\n"
        
        if original != optimized:
            report += f"#### 查询重写:\n**原始:**\n```sql\n{original}\n```\n**优化后:**\n```sql\n{optimized}\n```\n\n"
            
        report += "---\n*Generated automatically by Hydra Ops Architect-Verifier.*"

        # Create a temporary file for the migration to simulate a Git change
        migration_file = f"migrations/perf_fix_{int(time.time())}.sql"
        os.makedirs("migrations", exist_ok=True)
        with open(migration_file, "w", encoding="utf-8") as f:
            f.write("\n".join(migrations))

        console.print(f"[bold blue]Submitting PR to GitHub...[/bold blue]")
        if self.github.commit_and_push(branch_name, "chore: database performance optimization"):
            pr = self.github.create_pull_request(branch_name, title, report)
            console.print(f"[bold green]PR Created: {pr.html_url}[/bold green]")
        else:
            console.print("[red]Failed to push changes to GitHub.[/red]")
