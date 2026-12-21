from pathlib import Path
p = Path(r'D:\eureka_agent\modules\模块0_核适配层\u0_task_subagent_synthesizer.py')
s = p.read_text(encoding='utf-8')
s = s.replace(
'''                    "status": status,
                }
            ]
        record = self._started.pop''',
'''                    "status": status,
                    **({"failureKind": failure_kind} if failure_kind is not None else {}),
                }
            ]
        record = self._started.pop'''
)
s = s.replace(
'''                "status": _finish_status,
            }
        ]''',
'''                "status": _finish_status,
                **({"failureKind": failure_kind} if failure_kind is not None else {}),
            }
        ]'''
)
s = s.replace(
'''                    "status": "failed",
                    "correction": True,
                    "cause": cause,''',
'''                    "status": "failed",
                    "failureKind": failure_kind,
                    "correction": True,
                    "cause": cause,'''
)
p.write_text(s, encoding='utf-8')
print('synth failureKind added')
