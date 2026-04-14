from rich.console import Console
from rich.layout import Layout
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.live import Live
from rich.prompt import Prompt, Confirm
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.box import ROUNDED, HEAVY_EDGE
import time
import os
import requests
from hydra_ops.utils.constants import MODEL_LIBRARY, PROVIDER_ENV_MAP

console = Console()

HYDRA_LOGO_ASCII = r"""
[bold cyan]    __  __            __               ____               [/bold cyan]
[bold cyan]   / / / /_  ______  / /__________ _  / __ \____  _____   [/bold cyan]
[bold green]  / /_/ / / / / __ \/ ___/ __  / / / / / / / __ \/ ___/   [/bold green]
[bold green] / __  / /_/ / /_/ / /  / /_/ / /_/ / /_/ / /_/ (__  )    [/bold green]
[bold cyan]/_/ /_/\__, / .___/_/   \__,_/\__, /\____/ .___/____/     [/bold cyan]
[bold cyan]      /____/_/               /____/     /_/               [/bold cyan]
"""

def run_tui_config(config_path: str = "config.yaml"):
    """
    Interactive Configuration Wizard with Hydra.Ops Visuals.
    """
    while True:
        console.clear()
        console.print(HYDRA_LOGO_ASCII)
        console.print(Panel(
            Text("SYSTEM INITIALIZATION: MODEL SELECTION & AUTH", justify="center", style="bold green"),
            border_style="cyan",
            box=ROUNDED
        ))

        console.print("\n[bold cyan]>> SELECT COGNITIVE PROVIDER[/bold cyan]")
        providers = {
            "1": "Google (Gemini) [dim]- Great for Flash performance[/dim]",
            "2": "Anthropic (Claude) [dim]- Top-tier reasoning[/dim]",
            "3": "OpenAI (GPT) [dim]- The industry standard[/dim]",
            "4": "DeepSeek [dim]- High performance, low cost[/dim]",
            "5": "Groq [dim]- Ultra-fast llama/mixtral inference[/dim]",
            "6": "Ollama (Local) [dim]- Free & Private[/dim]"
        }
        for k, v in providers.items():
            console.print(f"  {k}. {v}")
        
        choice_idx = Prompt.ask("\nSelect Provider", choices=list(providers.keys()), default="1")
        provider_name = providers[choice_idx].split("[")[0].strip()

        config = {"models": {}, "providers": {}, "integrations": {"github": {}}}
        
        # Use shared Model Lists Mapping
        model_library = MODEL_LIBRARY

        if "Ollama" in provider_name:
            base_url = Prompt.ask("Ollama URL", default="http://localhost:11434")
            config["providers"]["ollama"] = {"base_url": base_url}
            # ... existing Ollama logic ...
            try:
                response = requests.get(f"{base_url}/api/tags", timeout=5)
                if response.status_code == 200:
                    available_models = [m['name'] for m in response.json().get('models', [])]
                    if available_models:
                        console.print(f"[green]Detected {len(available_models)} local models.[/green]")
                        for i, m in enumerate(available_models):
                            console.print(f"  {i+1}. {m}")
                        choices_indices = [str(i+1) for i in range(len(available_models))]
                        s_idx = Prompt.ask("Sentinel Model", choices=choices_indices, default="1")
                        h_idx = Prompt.ask("Healer Model", choices=choices_indices, default="1")
                        sentinel_m = f"ollama/{available_models[int(s_idx)-1]}"
                        healer_m = f"ollama/{available_models[int(h_idx)-1]}"
                        verifier_m = sentinel_m
                        architect_m = healer_m
                    else:
                        sentinel_m = f"ollama/{Prompt.ask('Sentinel Model', default='llama3')}"
                        healer_m = f"ollama/{Prompt.ask('Healer Model', default='codellama')}"
                        verifier_m, architect_m = sentinel_m, healer_m
                else: raise Exception("API Error")
            except:
                sentinel_m = f"ollama/{Prompt.ask('Sentinel Model', default='llama3')}"
                healer_m = f"ollama/{Prompt.ask('Healer Model', default='codellama')}"
                verifier_m, architect_m = sentinel_m, healer_m
        else:
            console.print(f"\n[bold yellow]Configuring {provider_name}.[/bold yellow]")
            key = Prompt.ask(f"[bold green]ENTER API_KEY[/bold green]", password=True)
            if key.lower() == "back": continue
            
            env_key = PROVIDER_ENV_MAP.get(provider_name.split()[0], "API_KEY")
            with open(".env", "a") as f: f.write(f"\n{env_key}={key}\n")
            
            # Sub-menu for models
            models_in_provider = model_library.get(provider_name, {})
            console.print(f"\n[bold cyan]Select Models for {provider_name}:[/bold cyan]")
            m_options = list(models_in_provider.keys()) + ["Custom String"]
            for i, opt in enumerate(m_options):
                m_val = models_in_provider.get(opt, "Manual Entry")
                console.print(f"  {i+1}. [bold white]{opt}[/bold white] ({m_val})")
            
            m_choices = [str(i+1) for i in range(len(m_options))]
            
            s_idx = Prompt.ask("Select Sentinel Model (Monitor)", choices=m_choices, default="1")
            h_idx = Prompt.ask("Select Healer Model (Repair)", choices=m_choices, default=str(len(m_options)-1) if "Advanced" in m_options else "2")
            
            def get_m(idx_str):
                idx = int(idx_str) - 1
                if m_options[idx] == "Custom String":
                    return Prompt.ask("Enter custom litellm model string (e.g. anthropic/claude-3-5-sonnet-latest)")
                return models_in_provider[m_options[idx]]

            sentinel_m = get_m(s_idx)
            healer_m = get_m(h_idx)
            verifier_m = sentinel_m
            architect_m = healer_m

        config["models"] = {
            "sentinel_model": sentinel_m,
            "healer_model": healer_m,
            "verifier_model": verifier_m,
            "architect_model": architect_m
        }

        # Confirmation
        console.print("\n[bold cyan]>> PROPOSED CONFIGURATION[/bold cyan]")
        for k, v in config["models"].items():
            console.print(f"  {k}: [green]{v}[/green]")
        
        if Confirm.ask("\nApply this configuration?", default=True):
            break # Exit loop and save

    console.print("\n[bold cyan]>> CONFIGURE PROJECT TARGETS[/bold cyan]")
    project_root = Prompt.ask("Project Root Path", default=os.getcwd())
    if not os.path.exists(project_root):
        console.print(f"[yellow]Warning: {project_root} does not exist. Hydra Ops will create it if needed.[/yellow]")
    
    log_path = Prompt.ask("Log target (Absolute path recommended)", default=os.path.join(project_root, "server.log"))
    
    config["target"] = {
        "project_root": project_root,
        "log_path": log_path
    }
    
    # Save YAML
    with open(config_path, "w", encoding="utf-8") as f:
        yaml.dump(config, f, default_flow_style=False)

    with Progress(SpinnerColumn(style="green"), TextColumn("[bold cyan]{task.description}"), transient=True) as progress:
        progress.add_task(description="Syncing Hydra core...", total=None)
        time.sleep(1.5)

    console.print("\n[bold green]STATUS: HYDRA.OPS READY.[/bold green]\n")
    time.sleep(1)

# --- Redesigned Dashboard TUI ---

class HydraOpsDashboard:
    def __init__(self, log_path="server.log"):
        self.log_path = log_path
        self.layout = self._make_layout()
        self.fixes_count = 0
        self.tokens_spent = 0
        self.healer_reasoning = "[dim]Awaiting anomalous log signals...[/dim]"
        self.is_running = True

    def _make_layout(self) -> Layout:
        layout = Layout(name="root")
        layout.split(
            Layout(name="header", size=3),
            Layout(name="body", ratio=1),
            Layout(name="footer", size=3),
        )
        layout["body"].split_row(
            Layout(name="left", ratio=1),
            Layout(name="right", ratio=1),
        )
        return layout

    def get_header(self) -> Panel:
        return Panel(
            Text("HYDRA.OPS // NEURAL OPERATIONS HUB", justify="center", style="bold cyan"),
            box=HEAVY_EDGE,
            border_style="green"
        )

    def get_footer(self) -> Panel:
        time_saved = self.fixes_count * 0.5
        grid = Table.grid(expand=True)
        grid.add_column(justify="left", ratio=1)
        grid.add_column(justify="right", ratio=1)
        grid.add_row(
            f"[bold cyan]UPTIME: ONLINE[/bold cyan] | [bold green]REPAIRED: {self.fixes_count}[/bold green] | [bold green]SAVED: {time_saved:.1f}h[/bold green]",
            f"[bold cyan]TOKEN_BURN: {self.tokens_spent}[/bold cyan] | [dim]Press Ctrl+C to disconnect[/dim]"
        )
        return Panel(grid, border_style="cyan", box=ROUNDED)

    def get_left_panel(self) -> Panel:
        content = ""
        if os.path.exists(self.log_path):
            with open(self.log_content_path if hasattr(self, 'log_content_path') else self.log_path, "r", encoding="utf-8") as f:
                lines = f.readlines()[-15:]
                content = "".join(lines)
        
        return Panel(
            content or "[dim]Waiting for log data stream...[/dim]",
            title="[bold green]SENTINEL STREAM[/bold green]",
            border_style="cyan",
            box=ROUNDED
        )

    def get_right_panel(self) -> Panel:
        return Panel(
            self.healer_reasoning,
            title="[bold cyan]NEURAL REASONER[/bold cyan]",
            border_style="green",
            box=ROUNDED
        )

    def run(self):
        with Live(self.layout, refresh_per_second=4, screen=True) as live:
            try:
                while self.is_running:
                    self.layout["header"].update(self.get_header())
                    self.layout["left"].update(self.get_left_panel())
                    self.layout["right"].update(self.get_right_panel())
                    self.layout["footer"].update(self.get_footer())
                    time.sleep(0.5)
            except KeyboardInterrupt:
                pass

def run_tui_config_v2(config_path: str = "config.yaml"):
    run_tui_config(config_path)

if __name__ == "__main__":
    run_tui_config()
