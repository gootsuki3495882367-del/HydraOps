from rich.layout import Layout
from rich.panel import Panel
from rich.live import Live
from rich.console import Console
from rich.table import Table
from rich.text import Text
from datetime import datetime
import time

class SentinelTUI:
    def __init__(self, log_path, model_name):
        self.log_path = log_path
        self.model_name = model_name
        self.console = Console()
        self.layout = Layout()
        self.start_time = time.time()
        self.events = []
        self.stats = {
            "scanned": 0,
            "detected": 0,
            "fixed": 0,
            "tokens": 0
        }
        self._setup_layout()

    def _setup_layout(self):
        self.layout.split(
            Layout(name="header", size=3),
            Layout(name="main"),
            Layout(name="footer", size=3)
        )
        self.layout["main"].split_row(
            Layout(name="body", ratio=3),
            Layout(name="sidebar", ratio=1)
        )

    def _get_header(self):
        return Panel(
            Text(f"🛡️ HYDRA OPS - LIVE MONITORING: {self.log_path}", justify="center", style="bold cyan"),
            style="blue"
        )

    def _get_footer(self):
        uptime = int(time.time() - self.start_time)
        return Panel(
            Text(f"Uptime: {uptime}s | Model: {self.model_name} | Press Ctrl+C to stop", justify="center", style="dim"),
            style="blue"
        )

    def _get_sidebar(self):
        table = Table(box=None, expand=True)
        table.add_column("Stat", style="yellow")
        table.add_column("Value", style="bold white")
        
        table.add_row("Lines Scanned", str(self.stats["scanned"]))
        table.add_row("Issues Found", str(self.stats["detected"]))
        table.add_row("Auto-Fixed", str(self.stats["fixed"]))
        table.add_row("Total Tokens", f"{self.stats['tokens']:,}")
        
        pulse = "●" if int(time.time()) % 2 == 0 else "○"
        return Panel(table, title=f" {pulse} SYSTEM PULSE", border_style="green")

    def _get_body(self):
        display_events = self.events[-10:]  # Show last 10 events
        content = ""
        for ev in display_events:
            content += f"[{ev['time']}] {ev['msg']}\n"
        
        return Panel(content, title="ACTIVITY LOG", border_style="cyan")

    def log_event(self, message, style="white"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.events.append({"time": timestamp, "msg": f"[{style}]{message}[/{style}]"})

    def update_stats(self, **kwargs):
        for k, v in kwargs.items():
            if k in self.stats:
                if k == "tokens":
                    self.stats[k] += v
                else:
                    self.stats[k] = v

    def render(self):
        self.layout["header"].update(self._get_header())
        self.layout["footer"].update(self._get_footer())
        self.layout["sidebar"].update(self._get_sidebar())
        self.layout["body"].update(self._get_body())
        return self.layout
