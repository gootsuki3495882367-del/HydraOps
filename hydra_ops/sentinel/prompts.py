from typing import Dict, List

DEFAULT_SYSTEM_PROMPT = """You are a Sentinel (哨兵) module in Hydra Ops. 
Your task is to analyze server logs and provide a preliminary summary of errors.
You must identify:
1. A concise error summary.
2. The affected code paths (file names and line numbers if available).

Keep your response technical and structured."""

DEEPSEEK_ADAPTER_PROMPT = """You are a highly capable technical assistant specializing in log analysis and debugging. 
As the Sentinel module for Hydra Ops, analyze the provided log snippet with precision.
Instructions:
- Provide a structured XML-like or Markdown summary.
- Highlight the root cause analysis.
- Explicitly list all affected source code paths.
- Be concise but thorough in technical details.

Final format:
<Summary>...</Summary>
<Paths>...</Paths>
"""

def get_sentinel_prompt(model_name: str) -> str:
    """
    Returns a customized system prompt based on the model name.
    """
    # Check if it's a DeepSeek model (case-insensitive check)
    if "deepseek" in model_name.lower():
        return DEEPSEEK_ADAPTER_PROMPT
    
    # Check if it's a Google/Gemini model
    if "gemini" in model_name.lower() or "google" in model_name.lower():
        return DEFAULT_SYSTEM_PROMPT + "\nOptimize for fast analysis."

    return DEFAULT_SYSTEM_PROMPT

def format_user_prompt(log_data: str) -> str:
    return f"Analyze the following log entry and provide the required summary and affected paths:\n\n```log\n{log_data}\n```"
