import sys
import os

# Add the project root and examples directory to sys.path
# This allows tests to import from hydra_ops and examples
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
examples_path = os.path.join(project_root, "examples")

if project_root not in sys.path:
    sys.path.insert(0, project_root)
if examples_path not in sys.path:
    sys.path.insert(0, examples_path)
