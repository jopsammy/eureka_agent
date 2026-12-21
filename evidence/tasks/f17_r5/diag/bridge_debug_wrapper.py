# -*- coding: utf-8 -*-
"""桥调试包装器：预置 DEBUG 级 root logging（使模块内 basicConfig(INFO) 变为 no-op），
再以 __main__ 方式运行桥模块。零产品码改动（仅测试侧包装）。"""
import logging
import runpy
import sys

logging.basicConfig(level=logging.DEBUG, format="%(asctime)s [%(levelname)s] %(message)s")
runpy.run_module("modules.模块0_核适配层.u0_http_bridge", run_name="__main__")
