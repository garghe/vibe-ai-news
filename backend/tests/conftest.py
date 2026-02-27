"""Pytest configuration – adds backend root to sys.path."""

from __future__ import annotations

import os
import sys

# Ensure the backend package root is importable
sys.path.insert(0, os.path.dirname(__file__) + "/..")
