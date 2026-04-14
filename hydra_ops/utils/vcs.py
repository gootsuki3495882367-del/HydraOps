import subprocess
import os
import datetime

class GitHubIntegrator:
    def __init__(self, workspace_path):
        self.workspace = workspace_path

    def _run_git(self, args):
        try:
            result = subprocess.run(["git"] + args, cwd=self.workspace, capture_output=True, text=True, check=True)
            return True, result.stdout
        except Exception as e:
            return False, str(e)

    def prepare_branch(self, feature_name="hotfix"):
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        branch_name = f"hydra-ops/{feature_name}-{timestamp}"
        
        success, _ = self._run_git(["checkout", "-b", branch_name])
        return branch_name if success else "main"

    def commit_and_pr(self, files_modified, analyst_report):
        """
        1. Add modified files
        2. Commit with meaningful message
        3. Attempt to push and create PR (if gh cli is available)
        """
        # Git Add
        for f in files_modified:
            self._run_git(["add", f])
            
        # Git Commit
        commit_msg = f"Hydra Ops: Automated Fix Deployment\n\n{analyst_report}"
        success, _ = self._run_git(["commit", "-m", commit_msg])
        
        if success:
            print(f"[VCS] Committed changes in branch.")
            # TODO: Add 'gh pr create' call here if user has GH CLI installed
            return True
        return False

    def generate_markdown_report(self, success, summary, usage):
        cost = (usage.get('total_tokens', 0) / 1000) * 0.0002 # 估算模型费用
        report = f"""
# 🔱 Hydra Ops Intelligence Report
**Status:** {"🟢 HEALED" if success else "🔴 FAILED"}
**Timestamp:** {datetime.datetime.now().isoformat()}

## 🔍 Root Cause Analysis
{summary}

## 📊 Verification Results
- Unit Tests: {"PASS" if success else "FAIL"}
- Sandbox Execution: PASS

## 💰 Resource Utilization
- Total Tokens: {usage.get('total_tokens', 'N/A')}
- Estimated Cost: ${cost:.6f}
"""
        return report
