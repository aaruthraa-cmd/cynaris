"""
logger.py
─────────
Centralised logging setup for the analytics pipeline.

Every module imports get_logger(__name__) rather than configuring
logging independently, so all output flows through one handler chain.
"""

import logging
import os
import sys
from datetime import datetime
import yaml


def get_logger(name: str) -> logging.Logger:
    """
    Return a named logger configured from settings.yaml.
    Safe to call multiple times — returns the existing logger if already set up.
    """
    logger = logging.getLogger(name)

    # Only add handlers once (prevents duplicate messages on re-import)
    if logger.handlers:
        return logger

    # ── Load config ───────────────────────────────────────────────────────────
    config_path = os.path.join(
        os.path.dirname(__file__), "..", "config", "settings.yaml"
    )
    try:
        with open(config_path) as f:
            config = yaml.safe_load(f)
        log_config = config.get("logging", {})
        log_dir = config.get("output", {}).get("logs_dir", "logs")
        log_filename = log_config.get("log_filename", "analytics_run.log")
        level_str = log_config.get("level", "INFO")
        to_file = log_config.get("log_to_file", True)
        to_console = log_config.get("log_to_console", True)
    except Exception:
        # Fallback if config file is not yet present
        log_dir = "logs"
        log_filename = "analytics_run.log"
        level_str = "INFO"
        to_file = True
        to_console = True

    level = getattr(logging, level_str.upper(), logging.INFO)
    logger.setLevel(level)

    fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)-30s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # ── Console handler ───────────────────────────────────────────────────────
    if to_console:
        ch = logging.StreamHandler(sys.stdout)
        ch.setLevel(level)
        ch.setFormatter(fmt)
        logger.addHandler(ch)

    # ── File handler ──────────────────────────────────────────────────────────
    if to_file:
        # Resolve log_dir relative to project root (one level up from src/)
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        abs_log_dir = os.path.join(project_root, log_dir)
        os.makedirs(abs_log_dir, exist_ok=True)
        log_path = os.path.join(abs_log_dir, log_filename)
        fh = logging.FileHandler(log_path, encoding="utf-8")
        fh.setLevel(level)
        fh.setFormatter(fmt)
        logger.addHandler(fh)

    # Prevent messages bubbling to the root logger (avoids duplicates)
    logger.propagate = False

    return logger
