"""F38 external oracle executable fixtures (O-1 / O-2 static subset).

This package turns the W2-D3 structural registry into real, executable
fixtures for the subset of oracles that can be exercised against the
module-14 implementation without live instances, benchmark rigs, or raw-run
datasets.  It never fabricates a PASS: every fixture runs the real library and
records a counterfactual (RED) plus a positive (GREEN) assertion.

Layout:
  executable.py          per-(case_id, assertion_id) oracle callables
  run_oracle_fixture.py  single-case CLI executed through the F40 adapter
  verify_fixture_report.py  read-only pipeline check through the registry
"""
