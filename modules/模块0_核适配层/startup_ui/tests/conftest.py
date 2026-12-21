import pathlib
import sys

_PKG_PARENT = pathlib.Path(__file__).resolve().parents[2]  # .../modules/模块0_核适配层
if str(_PKG_PARENT) not in sys.path:
    sys.path.insert(0, str(_PKG_PARENT))
