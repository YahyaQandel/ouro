import sys
from pathlib import Path

# Make `lib.agentpipeline` importable however the tests are launched.
_ROOT = str(Path(__file__).resolve().parents[1])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
