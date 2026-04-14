import os
import time
import re
from rich.console import Console
from rich.panel import Panel
from hydra_ops.dispatcher.factory import ModelFactory
from hydra_ops.utils.history import HistoryManager
from hydra_ops.architect.verifier import ArchitectVerifier
from hydra_ops.integrations.database import DatabaseClient
from hydra_ops.integrations.github import GitHubClient

console = Console()

class DatabaseSentinel:
    """
    Architect-Sentinel sub-module for monitoring database slow queries.
    Supports MySQL and PostgreSQL formats.
    """
    
    def __init__(self, config_path: str = "config.yaml"):
        self.factory = ModelFactory(config_path)
        self.history = HistoryManager()
        self.config = self.factory.config
        self.db_config = self.config.get("database", {})
        self.log_path = self.db_config.get("slow_query_log", "slow_query.log")
        self.db_type = self.db_config.get("type", "mysql").lower()
        self.is_running = False
        
        # Initialize validation engines
        self.db_client = DatabaseClient(self.db_type, self.db_config.get("connection", {}))
        self.gh_client = GitHubClient(self.config.get("integrations", {}).get("github", {}))
        self.verifier = ArchitectVerifier(self.db_client, self.gh_client, config_path)

    def start(self):
        """Monitor the slow query log in real-time."""
        if not os.path.exists(self.log_path):
            console.print(f"[yellow]Warning: DB log {self.log_path} not found. Waiting...[/yellow]")
            while not os.path.exists(self.log_path):
                time.sleep(1)

        console.print(f"[bold magenta]Architect-Sentinel is monitoring {self.db_type} slow queries...[/bold magenta]")
        
        with open(self.log_path, "r", encoding="utf-8") as f:
            f.seek(0, os.SEEK_END)
            self.is_running = True
            
            buffer = []
            while self.is_running:
                line = f.readline()
                if not line:
                    time.sleep(0.1)
                    continue
                
                # Check for query completion (different for MySQL and PG)
                if self._is_query_start(line):
                    if buffer:
                        self._process_slow_query("".join(buffer))
                    buffer = [line]
                else:
                    buffer.append(line)

    def _is_query_start(self, line: str) -> bool:
        if self.db_type == "mysql":
            return line.startswith("# Time:") or line.startswith("# User@Host:")
        else: # postgresql
            return "LOG:  duration:" in line

    def _process_slow_query(self, log_entry: str):
        """Extracts SQL and duration, then desensitizes."""
        sql, duration = self._parse_log_entry(log_entry)
        
        if not sql:
            return

        console.print(Panel(
            f"[bold yellow]Slow Query Detected ({duration}s)[/bold yellow]\n[dim]{sql[:100]}...[/dim]",
            title="Database Alert"
        ))

        # Call AI for desensitization
        clean_sql = self._desensitize(sql)
        
        console.print(Panel(
            f"[bold green]Desensitized SQL:[/bold green]\n{clean_sql}",
            border_style="cyan"
        ))

        # Call AI for optimization
        optimization_report = self._optimize(clean_sql)
        
        console.print(Panel(
            f"[bold magenta]Architect Optimization Suggestion:[/bold magenta]\n{optimization_report}",
            border_style="green",
            title="Architect Core"
        ))

        # Extract migrations from report (looking for CREATE INDEX)
        migrations = re.findall(r"CREATE INDEX [^;]+;", optimization_report, re.IGNORECASE)
        
        # Real-world verification cycle
        res = self.verifier.verify_and_report(sql, {
            "migrations": migrations,
            "rewritten_sql": None # Let verifier handle original vs rewritten
        })
        
        if res["success"]:
            console.print(f"[bold green]Optimization Verified: {res['improvement']:.2f}% improvement.[/bold green]")
        else:
            console.print("[yellow]Optimization failed verification or improvement too low.[/yellow]")

    def _optimize(self, clean_sql: str) -> str:
        """Uses Gemini Flash to suggest indices and query rewrites."""
        prompt = (
            "As a database architect, analyze the following desensitized SQL for performance issues. "
            "Suggest missing indices or query rewrites to improve execution speed.\n\n"
            f"SQL:\n{clean_sql}\n\n"
            "REPORT (Include 'CREATE INDEX' statements if applicable):"
        )
        
        messages = [{"role": "user", "content": prompt}]
        
        try:
            with console.status("[bold magenta]Architect Optimizing SQL..."):
                response = self.factory.call_model("architect_model", messages)
                return response.choices[0].message.content.strip()
        except Exception as e:
            return f"Error during optimization: {e}"

    def _parse_log_entry(self, entry: str):
        sql = ""
        duration = "unknown"
        
        if self.db_type == "mysql":
            # Extract duration
            duration_match = re.search(r"Query_time:\s+([\d\.]+)", entry)
            if duration_match:
                duration = duration_match.group(1)
            # All lines after metadata
            parts = entry.split(";")
            if len(parts) > 1:
                sql = parts[-1].strip()
            else:
                # Fallback: lines that don't start with #
                sql = " ".join([l for l in entry.splitlines() if not l.startswith("#")]).strip()
        
        else: # postgresql
            duration_match = re.search(r"duration:\s+([\d\.]+)\s+ms", entry)
            if duration_match:
                duration = str(float(duration_match.group(1)) / 1000) # Convert to seconds
            
            stmt_match = re.search(r"statement:\s+(.*)", entry, re.DOTALL)
            if stmt_match:
                sql = stmt_match.group(1).strip()
                
        return sql, duration

    def _desensitize(self, raw_sql: str) -> str:
        """Uses Gemini Flash to mask sensitive parameters."""
        prompt = (
            "As an SQL expert, desensitize the following SQL query. "
            "Mask all sensitive parameter values (strings, numbers) with placeholders like ':val', "
            "but strictly preserve the SQL structure, clauses, and table/column names.\n\n"
            f"RAW SQL:\n{raw_sql}\n\n"
            "CLEAN SQL:"
        )
        
        messages = [{"role": "user", "content": prompt}]
        
        try:
            # Using architect_model as requested (Gemini 1.5 Flash)
            with console.status("[bold cyan]AI Desensitizing SQL..."):
                response = self.factory.call_model("architect_model", messages)
                return response.choices[0].message.content.strip()
        except Exception as e:
            return f"Error during desensitization: {e}"

if __name__ == "__main__":
    monitor = DatabaseSentinel()
    monitor.start()
