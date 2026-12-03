import sys
from pathlib import Path

# Ensure root workspace directory is in python path for all test invocations
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
