# -*- coding: utf-8 -*-
"""W78 red-team v2 (>=24 adversarial scenarios, groups A-H).

Pure in-process replay / mock. No shared kernel / bridge / Cherry / ports.
The oracle lives in :mod:`rtv2_cases`; the adapter entry is
:mod:`rtv2_run_case`.  Base helpers (workspace, frames, fixed policy, producer
builders, four-value plumbing) are reused verbatim from the proven ``w68_oracle``.
"""
