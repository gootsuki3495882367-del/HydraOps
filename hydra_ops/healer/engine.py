import re
from typing import Optional
from hydra_ops.dispatcher.factory import ModelFactory
from hydra_ops.healer.prompts import HEALER_SYSTEM_PROMPT, HEALER_USER_PROMPT_TEMPLATE
from hydra_ops.utils.memory import NeuralMemory

class Healer:
    def __init__(self, factory: ModelFactory):
        self.factory = factory
        self.memory = NeuralMemory()

    def generate_patch(self, report: str, context: str) -> tuple[Optional[str], Optional[str], dict]:
        """
        Communicates with the healer_model to generate a Git Diff patch.
        Returns (patch, reasoning, usage).
        """
        user_prompt = HEALER_USER_PROMPT_TEMPLATE.format(report=report, context=context)
        
        # Inject Memory & Local Skills
        past_experiences = self.memory.get_relevant_experiences(report)
        custom_skills = self._load_local_skills()
        
        system_content = HEALER_SYSTEM_PROMPT
        if past_experiences:
            system_content += f"\n{past_experiences}"
        if custom_skills:
            system_content += f"\n\n### ADDITIONAL PROJECT SKILLS:\n{custom_skills}"
        
        messages = [
            {"role": "system", "content": system_content},
            {"role": "user", "content": user_prompt}
        ]
        
        response = self.factory.call_model("healer_model", messages)
        patch_content = response.choices[0].message.content
        usage = getattr(response, 'usage', {})
        if hasattr(usage, 'dict'): usage = usage.dict()
        
        # Extract reasoning and diff content
        patch = self._extract_diff(patch_content)
        reasoning = patch_content.replace(patch, "").strip() if patch else patch_content
        
        # Clean up reasoning (remove empty code blocks if they remained)
        reasoning = re.sub(r"```(diff)?\s*?```", "", reasoning, flags=re.IGNORECASE).strip()
        
        return patch, reasoning, usage

    def _extract_diff(self, content: str) -> Optional[str]:
        """
        Extracts the Git Diff content from the LLM response.
        """
        # Look for code blocks with diff or just the content if no blocks
        diff_match = re.search(r"```(?:diff)?\s*?\n(.*?)\n\s*?```", content, re.DOTALL | re.IGNORECASE)
        if diff_match:
            return diff_match.group(1).strip()
        
        # If no code blocks, look for patterns starting with '---' or 'index '
        if "---" in content and "+++" in content:
            # Simple heuristic to extract from the first --- to the end or next logical break
            start_idx = content.find("---")
            return content[start_idx:].strip()
            
        return content.strip()
            
    def _load_local_skills(self) -> str:
        """Checks for local skill definitions in the project root."""
        import os
        patterns = ["skills.yaml", ".hydraskills", "hydra_skills.txt"]
        for p in patterns:
            if os.path.exists(p):
                try:
                    with open(p, "r", encoding="utf-8") as f:
                        return f.read()
                except:
                    pass
        return ""
