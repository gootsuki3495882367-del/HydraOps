import re
import json
from typing import Dict, Any, List
from hydra_ops.integrations.database import DatabaseClient
from rich.console import Console

console = Console()

class DiagnoseSkill:
    """
    DiagnoseSkill gathers database execution plans and schema information
    to provide a comprehensive context for the reasoning engine.
    """
    def __init__(self, db_client: DatabaseClient):
        self.db_client = db_client

    def diagnose_sql(self, sql: str) -> Dict[str, Any]:
        """
        Runs the full diagnostic pipeline for a given SQL query.
        """
        console.print(f"[bold cyan]Diagnosing SQL:[/bold cyan] [dim]{sql[:100]}...[/dim]")
        
        # 1. Run EXPLAIN (FORMAT JSON) ANALYZE
        execution_plan = self.db_client.execute_explain_analyze(sql)
        
        # 2. Extract involved tables (simple regex-based extraction for now)
        table_names = self._extract_table_names(sql)
        
        # 3. Aggregate Schema Information
        schemas = {}
        for table in table_names:
            schemas[table] = self.db_client.get_table_schema(table)
            
        # 4. Prepare the Diagnostic Context Package
        context_package = {
            "query": sql,
            "execution_plan": execution_plan,
            "schema_info": schemas,
            "metadata": {
                "db_type": self.db_client.db_type,
                "diagnosed_at": "2026-04-13T13:26:00" # Placeholder timestamp
            }
        }
        
        console.print("[bold green]Diagnostic Context Package Prepared.[/bold green]")
        return context_package

    def _extract_table_names(self, sql: str) -> List[str]:
        """
        Extracts table names from the FROM and JOIN clauses.
        """
        # Improved regex to find tables in FROM/JOIN
        pattern = re.compile(r'\b(?:FROM|JOIN)\s+([a-zA-Z0-9_]+)', re.IGNORECASE)
        matches = pattern.findall(sql)
        # Remove duplicates and return
        return list(set(matches))

if __name__ == "__main__":
    # Test execution
    from hydra_ops.integrations.database import DatabaseClient
    mock_config = {"type": "postgresql"}
    client = DatabaseClient(mock_config)
    skill = DiagnoseSkill(client)
    
    test_sql = "SELECT * FROM users WHERE email = 'test@example.com' JOIN orders ON users.id = orders.user_id"
    pkg = skill.diagnose_sql(test_sql)
    
    print(json.dumps(pkg, indent=2))
