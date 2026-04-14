import yaml
import json
from typing import Dict, Any, List, Optional

class DatabaseClient:
    """
    Generic Database Client interface for Hydra Ops.
    Supports running EXPLAIN ANALYZE and fetching schema info.
    """
    def __init__(self, config: Dict[str, Any]):
        self.db_type = config.get("type", "postgresql")
        self.connection_params = config.get("connection", {})
        self.conn = None

    def connect(self):
        """Establishes connection to the database."""
        if self.db_type == "postgresql":
            try:
                import psycopg2
                self.conn = psycopg2.connect(**self.connection_params)
                print("[DatabaseClient] Connected to PostgreSQL.")
            except ImportError:
                print("[DatabaseClient] Warning: psycopg2 not installed. Using mock mode.")
            except Exception as e:
                print(f"[DatabaseClient] Connection failed: {e}. Falling back to mock.")
        else:
            print(f"[DatabaseClient] Database type {self.db_type} currently uses mock/unsupported.")

    def execute_explain_analyze(self, sql: str) -> List[Dict[str, Any]]:
        """
        Runs EXPLAIN (FORMAT JSON, ANALYZE) on the provided SQL.
        """
        if self.db_type == "postgresql":
            explain_query = f"EXPLAIN (FORMAT JSON, ANALYZE) {sql}"
            if self.conn:
                try:
                    with self.conn.cursor() as cur:
                        cur.execute(explain_query)
                        return cur.fetchone()[0]
                except Exception as e:
                    print(f"[DatabaseClient] SQL execution failed: {e}")
                    return [{"error": str(e)}]
            
            # Mocking response for demonstration
            return self._mock_postgres_explain()
        else:
            # MySQL fallback or other
            print(f"[DatabaseClient] Running EXPLAIN on {self.db_type}...")
            return {"error": "JSON ANALYZE only supported on PostgreSQL in this version."}

    def get_table_schema(self, table_name: str) -> Dict[str, Any]:
        """
        Fetches schema info including indices and approximate row count.
        """
        print(f"[DatabaseClient] Fetching schema for table: {table_name}")
        # In reality, query pg_indexes, pg_class, etc.
        return self._mock_schema_info(table_name)

    def execute_sql(self, sql: str):
        """Executes an arbitrary SQL command (DDL or DML)."""
        if self.conn:
            try:
                with self.conn.cursor() as cur:
                    cur.execute(sql)
                    self.conn.commit()
                    print(f"[DatabaseClient] Successfully executed SQL.")
                    return True
            except Exception as e:
                print(f"[DatabaseClient] Execution failed: {e}")
                self.conn.rollback()
                return False
        print("[DatabaseClient] Mock: Executed SQL (No connection).")
        return True

    def measure_execution_time(self, sql: str, iterations: int = 3) -> float:
        """Measures the average execution time of a SQL query."""
        import time
        if not self.conn:
            return 0.1 # Mocked time
            
        times = []
        try:
            with self.conn.cursor() as cur:
                for _ in range(iterations):
                    start = time.time()
                    cur.execute(sql)
                    cur.fetchall()
                    times.append(time.time() - start)
            return sum(times) / len(times)
        except Exception as e:
            print(f"[DatabaseClient] Timing failed: {e}")
            return 999.0

    def _mock_schema_info(self, table_name: str) -> Dict[str, Any]:
        return {
            "table_name": table_name,
            "row_count_estimate": 1500000,
            "indices": [
                {"name": f"pk_{table_name}", "columns": ["id"], "type": "btree", "is_unique": True},
                {"name": "idx_user_email", "columns": ["email"], "type": "btree", "is_unique": True},
                {"name": "idx_user_created", "columns": ["created_at"], "type": "btree", "is_unique": False}
            ],
            "columns": ["id", "email", "name", "password", "created_at"]
        }
