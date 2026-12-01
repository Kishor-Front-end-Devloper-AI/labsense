from __future__ import annotations

import os
import sys

# On Windows environments with strict Application Control policies on unsigned
# Cython wheels, fall back gracefully to SQLAlchemy's pure-Python implementation.
if sys.platform == "win32":
    os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT", "1")
