"""
Very simple logger so we can see what's happening in the terminal
while the app runs (uploads, chunking, embedding, chat calls, errors).
"""

import logging
import sys

logger = logging.getLogger("rag_app")
logger.setLevel(logging.INFO)

if not logger.handlers:
    handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s", datefmt="%H:%M:%S"
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
