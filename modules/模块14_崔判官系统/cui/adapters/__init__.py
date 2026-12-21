"""Adapter namespace.

Adapters implement the protocols in :mod:`cui.ports` and must never import
:mod:`cui.core`.  Concrete adapters are imported explicitly by the composition
roots (``cui.api`` / ``cui.cli`` / ``cui.compat``); this package intentionally
does not import child modules so that optional dependencies stay optional.
"""
