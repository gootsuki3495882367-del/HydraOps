import pytest
from hydra_ops.utils.patcher import _identify_target_file

def test_identify_target_file():
    # Pattern 1: Standard diff headers
    # +++ b/(.*)
    assert _identify_target_file("+++ b/hydra_ops/utils/patcher.py") == "hydra_ops/utils/patcher.py"

    # --- .*\n+++ (.*)
    assert _identify_target_file("--- a/hydra_ops/utils/patcher.py\n+++ b/hydra_ops/utils/patcher.py") == "hydra_ops/utils/patcher.py"

    # Target File: (.*)
    assert _identify_target_file("Target File: hydra_ops/utils/patcher.py") == "hydra_ops/utils/patcher.py"

    # File: (.*)
    assert _identify_target_file("File: hydra_ops/utils/patcher.py") == "hydra_ops/utils/patcher.py"

    # Pattern 2: Regex for any .py file mentioned
    # Fallback for .py files
    assert _identify_target_file("Check this file hydra_ops/utils/patcher.py for details") == "hydra_ops/utils/patcher.py"

    # First .py file fallback
    assert _identify_target_file("First file.py and second.py") == "file.py"

    # No match case
    assert _identify_target_file("No python file here") == ""
