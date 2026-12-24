"""Maintenance agent: evidence-based fault diagnosis with human approval."""

import os

# NumPy reserves memory for every CPU thread. Two are plenty for a few thousand vectors.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
