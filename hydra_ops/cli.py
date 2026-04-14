import os
import sys
import subprocess
import argparse
import webbrowser
import glob
import shutil
from hydra_ops.sentinel.monitor import start_sentinel
from hydra_ops.dispatcher.tui import run_tui_config
from hydra_ops.dispatcher.factory import ModelFactory
from hydra_ops.utils.projects import ProjectManager
from rich.console import Console
from rich.prompt import Prompt
from dotenv import load_dotenv
from hydra_ops.utils.health import HealthCheck

GLOBAL_CONFIG_DIR = os.path.expanduser("~/.hydra_ops")
GLOBAL_CONFIG_PATH = os.path.join(GLOBAL_CONFIG_DIR, "config.yaml")

console = Console()

def run_as_daemon():
    """Restarts the process in the background (Windows specific approximation)."""
    console.print("[bold yellow]Starting Hydra Ops in Daemon Mode...[/bold yellow]")
    with open("hydra_ops.log", "a") as log:
        subprocess.Popen(
            [sys.executable, "-m", "hydra_ops.cli", "--sentinel"],
            stdout=log,
            stderr=log,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS if sys.platform == "win32" else 0
        )
    console.print("[green]Daemon started! PID file: hydra_ops.pid (simulated). Check hydra_ops.log for output.[/green]")

def discover_log_file(target_dir):
    """Auto-detect common log files in a directory."""
    patterns = ["server.log", "app.log", "error.log", "logs/server.log", "*.log"]
    found_logs = []
    for p in patterns:
        path = os.path.join(target_dir, p)
        matches = glob.glob(path)
        for match in matches:
            if match not in found_logs and os.path.isfile(match):
                found_logs.append(match)
    
    if not found_logs:
        return None
    elif len(found_logs) == 1:
        console.print(f"[green]Auto-detected log file: {found_logs[0]}[/green]")
        return found_logs[0]
    else:
        console.print("\n[cyan]Multiple log files detected in project:[/cyan]")
        for i, log in enumerate(found_logs):
            console.print(f"  {i+1}. {log}")
        choice = Prompt.ask("\nSelect log file to monitor", choices=[str(i+1) for i in range(len(found_logs))], default="1")
        return found_logs[int(choice)-1]

def install_global_command():
    console.print("\n[bold green]=== Global Installation ===[/bold green]")
    console.print("This will register 'hydra-ops' as a system-wide command.")
    confirm = Prompt.ask("Proceed with installation?", choices=["y", "n"], default="y")
    
    if confirm == "y":
        console.print("[cyan]Running: pip install -e .[/cyan]")
        try:
            # Get the path to the root of the project (where setup.py/pyproject.toml is)
            root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-e", root_dir])
            console.print("[bold green]Installation successful![/bold green]")
            console.print("You can now launch it from anywhere by typing: [bold yellow]hydra-ops[/bold yellow]")
        except Exception as e:
            console.print(f"[red]Installation failed: {e}[/red]")
            console.print("Try running [bold]pip install -e .[/bold] manually in the project root.")
    else:
        console.print("[yellow]Installation cancelled.[/yellow]")
    Prompt.ask("\nPress Enter to return to menu")

def launch_dashboard():
    """Launch the streamlit dashboard."""
    import hydra_ops.dispatcher
    dashboard_path = os.path.join(os.path.dirname(hydra_ops.dispatcher.__file__), "dashboard.py")
    
    if not os.path.exists(dashboard_path):
        console.print(f"[red]Error: Dashboard script not found at {dashboard_path}[/red]")
        return
        
    console.print(f"[bold cyan]Launching Hydra Ops Dashboard...[/bold cyan]")
    try:
        # Use subprocess with proper shell handling
        import platform
        cmd = [sys.executable, "-m", "streamlit", "run", dashboard_path, "--server.port=8501", "--server.headless=true"]
        subprocess.Popen(cmd, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if platform.system() == "Windows" else 0)
        
        url = "http://localhost:8501"
        console.print(f"[bold green]Success![/bold green] Access the hub at: [underline]{url}[/underline]")
        console.print("[dim]The dashboard is running in the background.[/dim]")
        
        # Explicitly open browser for better UX
        webbrowser.open(url)
        
        console.print("\n[yellow]Press ENTER to close this window (Server will stay active in background)[/yellow]")
        input()
    except Exception as e:
        console.print(f"[red]Failed to launch dashboard: {e}[/red]")

def run_init_wizard():
    """Interactive wizard to setup the neural environment."""
    console.clear()
    console.print("\n[bold blue]>>> Hydra Ops // Neural Initialization Wizard[/bold blue]")
    console.print("[dim]This wizard will scan your environment and prepare the AI stack.[/dim]\n")
    
    # 1. Environment Check
    hc = HealthCheck(GLOBAL_CONFIG_PATH)
    with console.status("[cyan]Scanning for local AI engines...[/cyan]"):
        is_up, models = hc.check_ollama()
    
    if is_up:
        console.print(f"[green][OK] Local Ollama Engine detected.[/green] Found {len(models)} models.")
    else:
        console.print("[yellow][!] Local Ollama not found.[/yellow] You will need Cloud API keys (Gemini/OpenAI).")

    # 2. Config Generation
    config = {
        "integrations": {"github": {}},
        "models": {
            "sentinel_model": "ollama/gemma2:2b" if is_up else "gemini/gemini-1.5-flash",
            "healer_model": "ollama/gemma2:2b" if is_up else "gemini/gemini-1.5-flash",
            "verifier_model": "ollama/gemma2:2b" if is_up else "gemini/gemini-1.5-flash",
            "architect_model": "ollama/gemma2:2b" if is_up else "gemini/gemini-1.5-flash"
        },
        "providers": {
            "ollama": {"base_url": "http://localhost:11434"}
        }
    }
    
    with open(GLOBAL_CONFIG_PATH, "w") as f:
        import yaml
        yaml.dump(config, f)
    
    console.print(f"\n[bold green][OK] Configuration synchronized at {GLOBAL_CONFIG_PATH}[/bold green]")
    console.print("[cyan]Tip: Use 'hydra-ops dash' to manage keys via the GUI.[/cyan]")
    
    if Prompt.ask("\nWould you like to create a Desktop Shortcut now?", choices=["y", "n"], default="y") == "y":
        create_desktop_shortcut()
    
    console.print("\n[bold magenta]Initialization Complete. Hydra is ready to operate.[/bold magenta]")
    Prompt.ask("Press Enter to continue")

def create_desktop_shortcut():
    """Create a proper desktop entry for Hydra Ops with icon support across Windows, Linux, and macOS."""
    icon_name = "Hydra Ops"
    assets_dir = os.path.join(os.path.dirname(__file__), "assets")
    ico_path = os.path.join(assets_dir, "logo.ico")
    png_path = os.path.join(assets_dir, "logo.png")
    
    # Check if installed globally
    hydra_cmd = "hydra-ops"
    if not shutil.which(hydra_cmd):
        hydra_exe = sys.executable
        hydra_args = "-m hydra_ops.cli --dashboard"
    else:
        hydra_exe = shutil.which(hydra_cmd)
        hydra_args = "--dashboard"

    # --- WINDOWS (.lnk) ---
    if sys.platform == "win32":
        desktop = os.path.join(os.environ["USERPROFILE"], "Desktop")
        shortcut_path = os.path.join(desktop, f"{icon_name}.lnk")
        icon_path = ico_path if os.path.exists(ico_path) else (png_path if os.path.exists(png_path) else "")
        
        vbs_script = f"""
        Set oWS = WScript.CreateObject("WScript.Shell")
        sLinkFile = "{shortcut_path}"
        Set oLink = oWS.CreateShortcut(sLinkFile)
        oLink.TargetPath = "{hydra_exe}"
        oLink.Arguments = "{hydra_args}"
        oLink.Description = "Hydra Ops Control Panel"
        oLink.WorkingDirectory = "{os.getcwd()}"
        If "{icon_path}" <> "" Then
            oLink.IconLocation = "{icon_path}"
        End If
        oLink.Save
        """
        temp_vbs = os.path.join(os.environ["TEMP"], "create_hydra_shortcut.vbs")
        try:
            with open(temp_vbs, "w", encoding="utf-16") as f:
                f.write(vbs_script)
            subprocess.run(["cscript", "//nologo", temp_vbs], check=True)
            os.remove(temp_vbs)
            console.print(f"[bold green][OK] Windows shortcut created at:[/bold green] {shortcut_path}")
        except Exception as e:
            console.print(f"[red]Failed to create Windows shortcut: {e}[/red]")

    # --- LINUX (.desktop) ---
    elif sys.platform.startswith("linux"):
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        if not os.path.exists(desktop): # Handle localized desktop names
            desktop = os.path.expanduser("~")
        
        shortcut_path = os.path.join(desktop, "hydra-ops.desktop")
        icon_path = png_path if os.path.exists(png_path) else "utilities-terminal"
        
        content = f"""[Desktop Entry]
Name=Hydra Ops
Comment=Autonomous AI-SRE Control Hub
Exec={hydra_exe} {hydra_args}
Icon={icon_path}
Terminal=true
Type=Application
Categories=Development;
"""
        try:
            with open(shortcut_path, "w") as f:
                f.write(content)
            os.chmod(shortcut_path, 0o755)
            console.print(f"[bold green][OK] Linux .desktop entry created at:[/bold green] {shortcut_path}")
        except Exception as e:
            console.print(f"[red]Failed to create Linux shortcut: {e}[/red]")

    # --- MACOS (.command) ---
    elif sys.platform == "darwin":
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        shortcut_path = os.path.join(desktop, "Hydra-Ops.command")
        
        content = f"""#!/bin/bash
cd "{os.getcwd()}"
{hydra_exe} {hydra_args}
"""
        try:
            with open(shortcut_path, "w") as f:
                f.write(content)
            os.chmod(shortcut_path, 0o755)
            console.print(f"[bold green][OK] macOS .command launcher created at:[/bold green] {desktop}/Hydra-Ops.command")
        except Exception as e:
            console.print(f"[red]Failed to create macOS launcher: {e}[/red]")

def start_monitoring(target_log, config_file, headless=False):
    pm = ProjectManager()
    pm.add_project(target_log)
    
    target_dir = os.path.dirname(target_log)
    if target_dir and os.path.exists(target_dir):
        os.chdir(target_dir)
    console.print(f"[green]Switched working directory to: {os.getcwd()}[/green]")
    
    try:
        start_sentinel(target_log, config_file, headless=headless)
    except KeyboardInterrupt:
        console.print("\n[bold yellow]Sentinel stopped.[/bold yellow]")

def run_demo():
    """Sets up a demo project with a bug and starts monitoring."""
    demo_dir = os.path.abspath("hydra_demo")
    os.makedirs(demo_dir, exist_ok=True)
    
    app_py = os.path.join(demo_dir, "app.py")
    test_py = os.path.join(demo_dir, "test_app.py")
    log_file = os.path.join(demo_dir, "server.log")
    
    console.print(f"[bold cyan]Initializing Demo Project in {demo_dir}...[/bold cyan]")
    
    with open(app_py, "w") as f:
        f.write('def divide(a, b):\n    return a / b\n\nif __name__ == "__main__":\n    print(divide(10, 0))\n')
    
    with open(test_py, "w") as f:
        f.write('from app import divide\ndef test_divide():\n    assert divide(10, 2) == 5\n')
    
    with open(log_file, "w") as f:
        f.write("System started...\n")
        
    console.print("[green]Demo environment ready![/green]")
    console.print("[yellow]Triggering bug in 3 seconds...[/yellow]")
    
    # Start monitoring in a separate thread if possible, or just start it now
    # For demo simplicity, we'll start monitoring and the user can run the bug
    console.print(f"\n[bold green]STEP 1:[/bold green] Monitoring started on {log_file}")
    console.print(f"[bold green]STEP 2:[/bold green] In another terminal, run: [bold white]python {app_py}[/bold white]")
    
    # Ensure config exists for demo
    config_file = os.path.join(os.path.expanduser("~/.hydra_ops"), "config.yaml")
    start_monitoring(log_file, config_file)

def main():
    parser = argparse.ArgumentParser(description="Hydra Ops - Automated Issue Resolution")
    parser.add_argument("args", nargs="*", help="Subcommand and/or project path")
    parser.add_argument("--sentinel", action="store_true", help="Start the log monitor loop")
    parser.add_argument("--db-monitor", action="store_true", help="Start the Architect-Sentinel DB monitor")
    parser.add_argument("--daemon", action="store_true", help="Run the sentinel in background daemon mode")
    parser.add_argument("--init", action="store_true", help="Re-initialize model configuration")
    parser.add_argument("--target-log", type=str, help="Target log file to monitor")
    parser.add_argument("--dashboard", action="store_true", help="Launch the Operations Dashboard")
    parser.add_argument("--check", action="store_true", help="Run system diagnostics")
    parser.add_argument("--demo", action="store_true", help="Launch interactive demo")
    parser.add_argument("--headless", action="store_true", help="Run Sentinel without TUI")
    args = parser.parse_args()

    # Process positional arguments
    pos_args = args.args
    if pos_args:
        # Check if first arg is a subcommand
        if pos_args[0] in ["sentinel", "sent", "dashboard", "dash", "check", "demo", "init", "setup", "monitor"]:
            cmd = pos_args[0]
            if cmd in ["sentinel", "sent", "monitor"]: args.sentinel = True
            elif cmd in ["dashboard", "dash"]: args.dashboard = True
            elif cmd == "check": args.check = True
            elif cmd == "demo": args.demo = True
            elif cmd in ["init", "setup"]: args.init = True
            
            # Remaining args (if any) is the path
            args.path = pos_args[1] if len(pos_args) > 1 else None
        else:
            # First arg is not a subcommand, so it's a path
            args.path = pos_args[0]
    else:
        args.path = None

    load_dotenv()
    
    os.makedirs(GLOBAL_CONFIG_DIR, exist_ok=True)
    config_file = GLOBAL_CONFIG_PATH
    pm = ProjectManager()
    
    if args.dashboard:
        launch_dashboard()
        return

    if args.check:
        hc = HealthCheck(config_file)
        hc.verify_all()
        return

    if args.demo:
        run_demo()
        return

    if args.daemon:
        run_as_daemon()
        return

    # Handle quick-start path argument
    if args.path:
        target = os.path.abspath(args.path)
        target_log = None
        if os.path.isfile(target):
            target_log = target
        elif os.path.isdir(target):
            console.print(f"[cyan]Scanning directory for logs: {target}[/cyan]")
            target_log = discover_log_file(target)
            if not target_log:
                console.print(f"[red]No common log files found in {target}.[/red]")
                return
        else:
            console.print(f"[red]Path not found: {target}[/red]")
            return
            
        if target_log:
            start_monitoring(target_log, config_file)
        return

    if args.sentinel:
        target_log = args.target_log or os.path.join(os.getcwd(), 'server.log')
        start_monitoring(target_log, config_file, headless=args.headless)
        return

    if args.db_monitor:
        from hydra_ops.sentinel.db_monitor import DatabaseSentinel
        db_sentinel = DatabaseSentinel(config_file)
        db_sentinel.start()
        return

    if args.init or not os.path.exists(config_file):
        run_init_wizard()
        return
    
    while True:
        console.clear()
        console.print("\n[bold blue]Hydra Ops Control Panel[/bold blue]")
        factory = ModelFactory(config_file)
        
        console.print("[green]Ready to operate Hydra Ops stages:[/green]")
        for slot, model in factory.info().items():
            console.print(f"  - [cyan]{slot}[/cyan]: {model}")

        recent = pm.load_projects()

        console.print("\n[bold yellow]MENU:[/bold yellow]")
        options = []
        idx = 1
        
        console.print(f"  {idx}. [bold green]Start New Sentinel[/bold green] (Monitor new log or directory)")
        options.append("new")
        idx += 1
        
        if recent:
            console.print(f"\n  [cyan]Recent Projects:[/cyan]")
            for proj in recent:
                console.print(f"  {idx}. Monitor [bold]{proj['name']}[/bold] ({proj['log_path']})")
                options.append(proj['log_path'])
                idx += 1
        
        console.print(f"\n  [bold cyan]EXTENSIONS:[/bold cyan]")
        console.print(f"  {idx}. [bold white]Launch Operations Dashboard[/bold white]")
        options.append("dashboard")
        idx += 1
        console.print(f"  {idx}. [bold white]Create Desktop Shortcut[/bold white]")
        options.append("shortcut")
        idx += 1
        
        console.print(f"\n  [bold yellow]SYSTEM:[/bold yellow]")
        console.print(f"  {idx}. [bold cyan]Reconfigure Models[/bold cyan] (Change LLM providers/models)")
        options.append("reconfig")
        idx += 1
        console.print(f"  {idx}. [bold magenta]Make Hydra Ops Global[/bold magenta] (Install as global command)")
        options.append("global")
        idx += 1
        console.print(f"  {idx}. [bold red]Exit[/bold red]")
        options.append("exit")
        
        choices_str = [str(i+1) for i in range(len(options))]
        choice_idx = Prompt.ask("\nSelect option", choices=choices_str, default="1")
        selected_option = options[int(choice_idx)-1]
        
        if selected_option == "new":
            target_str = Prompt.ask("\n[bold cyan]Enter file path or project directory to monitor[/bold cyan]", default=os.getcwd())
            target = os.path.abspath(target_str)
            target_log = None
            if os.path.isfile(target):
                target_log = target
            elif os.path.isdir(target):
                target_log = discover_log_file(target)
            
            if target_log:
                start_monitoring(target_log, config_file)
                break
            else:
                Prompt.ask("\n[red]No valid log target found. Press Enter to continue.[/red]")
        elif selected_option == "dashboard":
            launch_dashboard()
            console.print("\n[green]Dashbord launched! Access it at http://localhost:8501[/green]")
            Prompt.ask("Press Enter to return to main menu")
        elif selected_option == "shortcut":
            create_desktop_shortcut()
            Prompt.ask("\n[green]Execution completed. Press Enter to return to menu.[/green]")
        elif selected_option == "reconfig":
            run_tui_config(config_file)
        elif selected_option == "global":
            install_global_command()
        elif selected_option == "exit":
            console.print("[yellow]Exiting Hydra Ops...[/yellow]")
            break
        else:
            # It's a recent project log path
            start_monitoring(selected_option, config_file)
            break

if __name__ == "__main__":
    main()
