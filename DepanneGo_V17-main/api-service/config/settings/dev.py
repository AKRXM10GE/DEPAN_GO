"""Development settings for DepanneGo."""
import os
from .base import *  # noqa: F403, F401

DEBUG = os.getenv("DEBUG", "True").lower() in ("true", "1", "yes")
