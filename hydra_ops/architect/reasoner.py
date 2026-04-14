import re
import json
import os
from typing import Dict, Any, List, Optional
from hydra_ops.dispatcher.factory import ModelFactory
from hydra_ops.architect.prompts import ARCHITECT_SYSTEM_PROMPT, ARCHITECT_USER_PROMPT_TEMPLATE
from rich.console import Console
from rich.panel import Panel

console = Console()

class ArchitectReasoner:
    def __init__(self, factory: ModelFactory):
        self.factory = factory

    def analyze(self, diagnostic_package: Dict[str, Any]) -> Dict[str, Any]:
        """
        Submits the diagnostic package to the architect_model and parses the results.
        """
        console.print("[bold purple]Architect-Reasoner is analyzing performance...[/bold purple]")
        
        user_prompt = ARCHITECT_USER_PROMPT_TEMPLATE.format(
            context_package=json.dumps(diagnostic_package, indent=2)
        )
        
        messages = [
            {"role": "system", "content": ARCHITECT_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt}
        ]
        
        response = self.factory.call_model("architect_model", messages)
        analysis_text = response.choices[0].message.content
        
        # Parse output for Migrations and Benchmarks
        migrations = self._extract_migrations(analysis_text)
        benchmarks = self._extract_benchmarks(analysis_text)
        
        result = {
            "analysis": analysis_text,
            "migrations": migrations,
            "benchmarks": benchmarks
        }
        
        self._display_summary(result)
        return result

    def _extract_migrations(self, text: str) -> List[str]:
        """Extracts SQL migration blocks."""
        matches = re.findall(r"```sql\n(.*?)\n```", text, re.DOTALL)
        return [m.strip() for m in matches if "CREATE INDEX" in m.upper()]

    def _extract_benchmarks(self, text: str) -> List[Dict[str, Any]]:
        """Extracts JSON benchmark prediction blocks."""
        matches = re.findall(r"```json\n(.*?)\n```", text, re.DOTALL)
        benchmarks = []
        for m in matches:
            try:
                data = json.loads(m)
                if "benchmark_prediction" in data:
                    benchmarks.append(data["benchmark_prediction"])
            except:
                pass
        return benchmarks

    def _display_summary(self, result: Dict[str, Any]):
        console.print(Panel(result["analysis"], title="Architect Full Analysis", border_style="purple"))
        
        if result["migrations"]:
            console.print("[bold yellow]Detected New Migrations:[/bold yellow]")
            for i, m in enumerate(result["migrations"]):
                console.print(f"[dim]Migration {i+1}:[/dim]\n{m}")
                
        if result["benchmarks"]:
            console.print("[bold green]Benchmark Predictions:[/bold green]")
            for b in result["benchmarks"]:
                console.print(f"  - Improvement: [bold green]{b.get('improvement')}[/bold green]")
                console.print(f"    (Cost Reduced: {b.get('current_cost')} -> {b.get('optimized_cost')})")
