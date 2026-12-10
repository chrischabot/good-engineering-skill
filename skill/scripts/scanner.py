#!/usr/bin/env python3
"""Deterministic repository scanner, engineering posture analyzer, and state manager.

Zero external dependencies (Python 3.8+ standard library only). The implementation
lives in the goodeng package next to this file.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from goodeng.cli import main

if __name__ == "__main__":
    sys.exit(main())
