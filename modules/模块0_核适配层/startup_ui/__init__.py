"""Eureka Agent startup UI (bringup event consumer).

NOTE: this package MUST NOT import tkinter at import time.  The GUI layer
(``render_tk``) is imported lazily by :mod:`startup_ui.app` so that headless
tests / the event reader never drag a GUI toolkit into the process.
"""

__all__ = ["__version__"]

__version__ = "0.1.0"
