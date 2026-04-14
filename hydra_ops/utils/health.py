import requests
import os
from hydra_ops.dispatcher.factory import ModelFactory
from rich.console import Console
from rich.table import Table

console = Console()

class HealthCheck:
    def __init__(self, config_path: str = "config.yaml"):
        self.factory = ModelFactory(config_path)
        self.config = self.factory.config

    def check_ollama(self):
        """Checks if Ollama is running and has the required models."""
        ollama_config = self.config.get("providers", {}).get("ollama", {})
        base_url = ollama_config.get("base_url", "http://localhost:11434").rstrip('/')
        
        try:
            response = requests.get(f"{base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                models = [m['name'] for m in response.json().get('models', [])]
                return True, models
            else:
                return False, f"Ollama returned status code {response.status_code}"
        except Exception as e:
            return False, str(e)

    def verify_all(self):
        """Runs a full diagnostic suite."""
        table = Table(title="Hydra Ops System Diagnostics")
        table.add_column("Component", style="cyan")
        table.add_column("Status", style="bold")
        table.add_column("Details", style="dim")

        # 1. Ollama Check
        is_up, result = self.check_ollama()
        if is_up:
            table.add_row("Ollama Service", "[green]ONLINE[/green]", "Connected successfully")
            
            # Check configured models
            configured_models = set(self.factory.models.values())
            for m in configured_models:
                if m.startswith("ollama/"):
                    short_name = m.replace("ollama/", "")
                    # Ollama tags often have :latest or similar
                    if any(short_name in existing or existing in short_name for existing in result):
                        table.add_row(f"Model: {short_name}", "[green]FOUND[/green]", "Ready for inference")
                    else:
                        table.add_row(f"Model: {short_name}", "[red]MISSING[/red]", "Needs to be pulled")
        else:
            table.add_row("Ollama Service", "[red]OFFLINE[/red]", f"Cannot connect to {result}")

        # 2. API Key Checks
        api_providers = [
            ("Gemini", "GEMINI_API_KEY"), 
            ("OpenAI", "OPENAI_API_KEY"), 
            ("Anthropic", "ANTHROPIC_API_KEY"),
            ("DeepSeek", "DEEPSEEK_API_KEY"),
            ("Groq", "GROQ_API_KEY")
        ]
        
        for provider, env_var in api_providers:
            # Check if any configured model uses this provider
            relevant = False
            for m in self.factory.models.values():
                if provider.lower() in m.lower():
                    relevant = True
                    break
            
            if relevant:
                if os.getenv(env_var):
                    table.add_row(f"{provider} Auth", "[green]CONFIGURED[/green]", f"{env_var} found")
                else:
                    table.add_row(f"{provider} Auth", "[yellow]MISSING[/yellow]", f"{env_var} not set")

        console.print(table)
        return is_up

    def pull_model(self, model_name: str):
        """Attempts to pull a model in Ollama."""
        ollama_config = self.config.get("providers", {}).get("ollama", {})
        base_url = ollama_config.get("base_url", "http://localhost:11434").rstrip('/')
        short_name = model_name.replace("ollama/", "")
        
        console.print(f"[yellow]Pulling model {short_name}... This may take a while.[/yellow]")
        try:
            response = requests.post(f"{base_url}/api/pull", json={"name": short_name}, stream=True)
            for line in response.iter_lines():
                if line:
                    console.print(f"[dim]Ollama: {line.decode()}[/dim]", end="\r")
            console.print(f"\n[green]Model {short_name} pulled successfully![/green]")
            return True
        except Exception as e:
            console.print(f"[red]Failed to pull model: {e}[/red]")
            return False
