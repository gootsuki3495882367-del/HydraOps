import os
import yaml
from typing import Dict, Any, List, Optional
from litellm import completion

class ModelFactory:
    """
    ModelFactory uses LiteLLM to dispatch completions to various providers
    (OpenAI, Anthropic, Google, Ollama) based on configuration.
    """
    
    def __init__(self, config_path: str = None):
        if config_path is None:
            # Optimal lookup: 1. Local env 2. Current Dir 3. Global AppData
            config_path = os.getenv("HYDRA_CONFIG") or "config.yaml"
            if not os.path.exists(config_path):
                global_path = os.path.expanduser("~/.hydra_ops/config.yaml")
                if os.path.exists(global_path):
                    config_path = global_path

        self.config_path = config_path
        self.config = self._load_config()
        self.models = self.config.get("models", {})

    def _load_config(self) -> Dict[str, Any]:
        if not os.path.exists(self.config_path):
            return {"models": {}}
        with open(self.config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {"models": {}}

    def get_model_name(self, slot: str) -> str:
        """Retrieve the configured model name for a specific slot (e.g., sentinel_model)."""
        return self.models.get(slot, "gpt-3.5-turbo")

    def call_model(self, slot: str, messages: list, **kwargs) -> Any:
        """
        Calls the model assigned to the given slot using litellm.completion.
        Includes exponential backoff retry logic.
        """
        model_name = self.get_model_name(slot)
        import time
        import random
        
        max_retries = 3
        base_delay = 2
        
        for attempt in range(max_retries):
            try:
                print(f"[ModelFactory] Dispatching to '{slot}': {model_name} (Attempt {attempt+1})")
                response = completion(
                    model=model_name,
                    messages=messages,
                    **kwargs
                )
                return response
            except Exception as e:
                error_str = str(e).lower()
                is_transient = any(k in error_str for k in ["rate limit", "timeout", "connection", "overloaded", "503", "502"])
                
                if is_transient and attempt < max_retries - 1:
                    delay = (base_delay ** attempt) + random.uniform(0, 1)
                    print(f"[ModelFactory] Transient error detected: {e}. Retrying in {delay:.2f}s...")
                    time.sleep(delay)
                else:
                    print(f"[ModelFactory] Terminal error calling model {model_name}: {e}")
                    raise

    def info(self):
        """Display current model mapping."""
        return self.models

if __name__ == "__main__":
    # Quick test
    factory = ModelFactory()
    print("Available Slots:", factory.info())
