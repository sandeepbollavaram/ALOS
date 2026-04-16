"""
ALOS — Logger Utility
Console: WARNING and above only (keeps CLI clean)
File:    Everything (DEBUG, INFO, WARNING, ERROR)
"""

import logging
import os
import json
from logging.handlers import RotatingFileHandler


def get_logger(name: str) -> logging.Logger:
    config_path = os.path.join(os.path.dirname(__file__), '..', 'config.json')
    try:
        with open(config_path) as f:
            cfg = json.load(f)
        log_level = cfg['logging']['level']
        log_file  = cfg['logging']['file']
        max_mb    = cfg['logging']['max_size_mb']
    except Exception:
        log_level, log_file, max_mb = 'INFO', 'alos.log', 10

    logger = logging.getLogger(name)

    if not logger.handlers:
        logger.setLevel(logging.DEBUG)

        fmt = logging.Formatter(
            '[%(asctime)s] %(levelname)-8s  %(name)s — %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        # Console handler — WARNING+ only (keeps ALOS CLI clean)
        ch = logging.StreamHandler()
        ch.setLevel(logging.WARNING)
        ch.setFormatter(fmt)
        logger.addHandler(ch)

        # File handler — full detail (DEBUG+)
        fh = RotatingFileHandler(
            log_file,
            maxBytes=max_mb * 1024 * 1024,
            backupCount=3,
            encoding='utf-8'
        )
        fh.setLevel(logging.DEBUG)
        fh.setFormatter(fmt)
        logger.addHandler(fh)

    return logger
