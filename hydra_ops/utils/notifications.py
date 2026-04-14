import os
import sys
from rich.console import Console

console = Console()

def send_notification(title: str, message: str, status: str = "info"):
    """
    Sends a system notification. 
    On Windows, it uses a fallback to powershell for zero-dependency toast.
    """
    # Console log as primary
    style = "bold green" if status == "success" else "bold red" if status == "error" else "bold cyan"
    console.print(f"\n[bold underline]{title}[/bold underline]")
    console.print(f"[{style}]{message}[/{style}]\n")

    # Windows Toast Notification (Zero-dependency via PowerShell)
    if sys.platform == "win32":
        try:
            # Simple escape for quotes
            clean_title = title.replace('"', "'")
            clean_msg = message.replace('"', "'")
            
            # Use PowerShell to show notification
            ps_script = f"""
            [void] [System.Reflection.Assembly]::LoadWithPartialName('System.Windows.Forms');
            $notification = New-Object System.Windows.Forms.NotifyIcon;
            $notification.Icon = [System.Drawing.SystemIcons]::Information;
            $notification.BalloonTipIcon = 'Info';
            $notification.BalloonTipTitle = '{clean_title}';
            $notification.BalloonTipText = '{clean_msg}';
            $notification.Visible = $True;
            $notification.ShowBalloonTip(5000);
            """
            
            # Using Popen to not block
            import subprocess
            subprocess.Popen(["powershell", "-NoProfile", "-Command", ps_script], 
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass # Silently fail for notifications
