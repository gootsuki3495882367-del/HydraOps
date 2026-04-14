from hydra_ops.dispatcher.factory import ModelFactory
from hydra_ops.integrations.database import DatabaseClient
from hydra_ops.integrations.github import GitHubClient
from hydra_ops.skills.diagnose.engine import DiagnoseSkill
from hydra_ops.architect.reasoner import ArchitectReasoner
from hydra_ops.architect.verifier import ArchitectVerifier
from rich.console import Console

console = Console()

class ArchitectWorkflow:
    def __init__(self, config_path: str = "config.yaml"):
        self.factory = ModelFactory(config_path)
        self.config = self.factory.config
        
        # Setup Clients
        self.db_client = DatabaseClient(self.config['database'])
        self.github_client = None
        try:
            gh_conf = self.config.get("integrations", {}).get("github", {})
            self.github_client = GitHubClient(gh_conf.get("token"), gh_conf.get("repo"))
        except:
            pass
            
        # Setup Skills/Agents
        self.diagnose = DiagnoseSkill(self.db_client)
        self.reasoner = ArchitectReasoner(self.factory)
        self.verifier = ArchitectVerifier(self.db_client, self.github_client)

    def run_optimization_cycle(self, sql: str):
        """
        Runs the full Architect-Verifier cycle.
        """
        console.rule("[bold gold1]HydraOps Database Optimizer[/bold gold1]")
        
        # 1. Diagnose
        package = self.diagnose.diagnose_sql(sql)
        
        # 2. Reason
        analysis_result = self.reasoner.analyze(package)
        
        # 3. Verify & PR
        verification_result = self.verifier.verify_and_report(sql, analysis_result)
        
        return verification_result

if __name__ == "__main__":
    workflow = ArchitectWorkflow()
    # workflow.run_optimization_cycle("SELECT * FROM orders JOIN components ...")
