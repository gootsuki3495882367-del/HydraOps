MODEL_LIBRARY = {
    "Google (Gemini)": {"Efficient": "gemini/gemini-1.5-flash", "Advanced": "gemini/gemini-1.5-pro", "Latest": "gemini/gemini-2.0-flash-exp"},
    "Anthropic (Claude)": {"Efficient": "anthropic/claude-3-haiku-20240307", "Advanced": "anthropic/claude-3-5-sonnet-20240620", "Maximum": "anthropic/claude-3-opus-20240229"},
    "OpenAI (GPT)": {"Efficient": "gpt-4o-mini", "Advanced": "gpt-4o", "Reasoner": "o1-preview"},
    "DeepSeek": {"General": "deepseek/deepseek-chat", "Coder": "deepseek/deepseek-coder"},
    "Groq": {"Fast-Large": "groq/llama-3.3-70b-versatile", "Ultra-Fast": "groq/llama-3.1-8b-instant", "Mixtral": "groq/mixtral-8x7b-32768"}
}

PROVIDER_ENV_MAP = {
    "Google": "GEMINI_API_KEY",
    "Anthropic": "ANTHROPIC_API_KEY",
    "OpenAI": "OPENAI_API_KEY",
    "DeepSeek": "DEEPSEEK_API_KEY",
    "Groq": "GROQ_API_KEY"
}
