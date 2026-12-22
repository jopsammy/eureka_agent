# format_guard 报告

> ⚠️ 本报告仅代表最低限度格式性预检，不替代人工审查，不评价内容质量

- **生成时间**: 2026-07-17T20:21:23.880939
- **扫描目标**: main.tex
- **文件数**: 17
- **Error**: 1
- **Warning**: 23

## LATEX | main.tex
  - 路径: D:\opencodetext\从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界\CN\main.tex
  - Error: 1 | Warning: 1 | Pass: 17

| 级别 | 代码 | 行号 | 消息 |
|------|------|------|------|
| 🟡 warning | TEX001 | - | 缺少推荐宏包：geometry, amsmath, graphicx, booktabs, hyperref（仅警告，不影响编译判定） |
| 🟢 pass | TEX005 | - | 文件以 \end{document} 结尾 |
| 🟢 pass | TEX006 | 4 | \input{preamble/packages} 路径可解析 |
| 🟢 pass | TEX006 | 5 | \input{preamble/macros} 路径可解析 |
| 🟢 pass | TEX006 | 40 | \input{sections/00_abstract} 路径可解析 |
| 🟢 pass | TEX006 | 49 | \input{sections/01_intro} 路径可解析 |
| 🟢 pass | TEX006 | 50 | \input{sections/02_definition} 路径可解析 |
| 🟢 pass | TEX006 | 51 | \input{sections/03_evolution} 路径可解析 |
| 🟢 pass | TEX006 | 52 | \input{sections/04_prokaryon} 路径可解析 |
| 🟢 pass | TEX006 | 53 | \input{sections/05_eukaryon} 路径可解析 |
| 🟢 pass | TEX006 | 54 | \input{sections/06_cortex} 路径可解析 |
| 🟢 pass | TEX006 | 55 | \input{sections/07_long_horizon} 路径可解析 |
| 🟢 pass | TEX006 | 56 | \input{sections/08_discrete} 路径可解析 |
| 🟢 pass | TEX006 | 57 | \input{sections/09_presentation} 路径可解析 |
| 🟢 pass | TEX006 | 58 | \input{sections/10_feedback} 路径可解析 |
| 🟢 pass | TEX006 | 59 | \input{sections/11_system_agent} 路径可解析 |
| 🟢 pass | TEX006 | 60 | \input{sections/12_discussion} 路径可解析 |
| 🟢 pass | TEX006 | 61 | \input{sections/13_conclusion} 路径可解析 |
| 🔴 error | TEX008 | - | .log 文件中存在溢出信号：Overfull: 7 处（重度(>50pt): 1, 中度(20-50pt): 3, 轻度(<20pt): 3）, Underfull: 33 处——重度溢出(>50pt)必须修复 |

## LATEX | packages.tex
  - 路径: D:\opencodetext\从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界\CN\preamble\packages.tex
  - Error: 0 | Warning: 3 | Pass: 1

| 级别 | 代码 | 行号 | 消息 |
|------|------|------|------|
| 🟢 pass | TEX001 | - | 推荐宏包齐全（geometry/amsmath/graphicx/booktabs/hyperref） |
| 🟡 warning | TEX002 | 31 | hyperref 不是最后加载的宏包（后续还有：csquotes, biblatex, titlesec, titling, enumitem, cleveref, placeins, makeidx, verbatim, ulem, etoolbox），建议将 hyperref 放在导言区末尾 |
| 🟡 warning | TEX003 | - | ctex 与 fontspec 同时加载，可能存在字体配置冲突（ctex 已内置 fontspec 调用） |
| ℹ️ info | TEX005 | - | 文件无 \documentclass，跳过 \end{document} 检查（视为 \input 子文件片段） |
| 🟡 warning | TEX007 | - | 使用了 biblatex 但未声明 .bib 资源文件（\addbibresource 或 \bibliography） |
| ℹ️ info | TEX009 | - | 未找到 .log 文件，请运行 xelatex 后重检（编译后会在同目录生成 .log） |

## LATEX | macros.tex
  - 路径: D:\opencodetext\从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界\CN\preamble\macros.tex
  - Error: 0 | Warning: 1 | Pass: 0

| 级别 | 代码 | 行号 | 消息 |
|------|------|------|------|
| 🟡 warning | TEX001 | - | 缺少推荐宏包：geometry, amsmath, graphicx, booktabs, hyperref（仅警告，不影响编译判定） |
| ℹ️ info | TEX005 | - | 文件无 \documentclass，跳过 \end{document} 检查（视为 \input 子文件片段） |
| ℹ️ info | TEX009 | - | 未找到 .log 文件，请运行 xelatex 后重检（编译后会在同目录生成 .log） |

## LATEX | 00_abstract.tex
  - 路径: D:\opencodetext\从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界\CN\sections\00_abstract.tex
  - Error: 0 | Warning: 1 | Pass: 0

| 级别 | 代码 | 行号 | 消息 |
|------|------|------|------|
| 🟡 warning | TEX001 | - | 缺少推荐宏包：geometry, amsmath, graphicx, booktabs, hyperref（仅警告，不影响编译判定） |
| ℹ️ info | TEX005 | - | 文件无 \documentclass，跳过 \end{document} 检查（视为 \input 子文件片段） |
| ℹ️ info | TEX009 | - | 未找到 .log 文件，请运行 xelatex 后重检（编译后会在同目录生成 .log） |

## LATEX | 01_intro.tex
  - 路径: D:\opencodetext\从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界\CN\sections\01_intro.tex
  - Error: 0 | Warning: 1 | Pass: 0

| 级别 | 代码 | 行号 | 消息 |
|------|------|------|------|
| 🟡 warning | TEX001 | - | 缺少推荐宏包：geometry, amsmath, graphicx, booktabs, hyperref（仅警告，不影响编译判定） |
| ℹ️ info | TEX005 | - | 文件无 \documentclass，跳过 \end{document} 检查（视为 \input 子文件片段） |
| ℹ️ info | TEX009 | - | 未找到 .log 文件，请运行 xelatex 后重检（编译后会在同目录生成 .log） |

## LATEX | 02_definition.tex
  - 路径: D:\opencodetext\从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界\CN\sections\02_definition.tex
  - Error: 0 | Warning: 3 | Pass: 0

| 级别 | 代码 | 行号 | 消息 |
|------|------|------|------|
| 🟡 warning | TEX001 | - | 缺少推荐宏包：geometry, amsmath, graphicx, booktabs, hyperref（仅警告，不影响编译判定） |
| ℹ️ info | TEX005 | - | 文件无 \documentclass，跳过 \end{document} 检查（视为 \input 子文件片段） |
| 🟡 warning | TEX006 | 61 | \input{figures/fig_prokaryon_eukaryon_cortex} 引用的文件无法解析（请确认文件存在且路径正确） |
| 🟡 warning | TEX006 | 95 | \input{figures/fig_prokaryon_cycle} 引用的文件无法解析（请确认文件存在且路径正确） |
| ℹ️ info | TEX009 | - | 未找到 .log 文件，请运行 xelatex 后重检（编译后会在同目录生成 .log） |

## LATEX | 03_evolution.tex
  - 路径: D:\opencodetext\从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界\CN\sections\03_evolution.tex
  - Error: 0 | Warning: 2 | Pass: 0

| 级别 | 代码 | 行号 | 消息 |
|------|------|------|------|
| 🟡 warning | TEX001 | - | 缺少推荐宏包：geometry, amsmath, graphicx, booktabs, hyperref（仅警告，不影响编译判定） |
| ℹ️ info | TEX005 | - | 文件无 \documentclass，跳过 \end{document} 检查（视为 \input 子文件片段） |
| 🟡 warning | TEX006 | 30 | \input{tables/seven_systems_detail.tex} 引用的文件无法解析（请确认文件存在且路径正确） |
| ℹ️ info | TEX009 | - | 未找到 .log 文件，请运行 xelatex 后重检（编译后会在同目录生成 .log） |

## LATEX | 04_prokaryon.tex
  - 路径: D:\opencodetext\从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界\CN\sections\04_prokaryon.tex
  - Error: 0 | Warning: 1 | Pass: 0

| 级别 | 代码 | 行号 | 消息 |
|------|------|------|------|
| 🟡 warning | TEX001 | - | 缺少推荐宏包：geometry, amsmath, graphicx, booktabs, hyperref（仅警告，不影响编译判定） |
| ℹ️ info | TEX005 | - | 文件无 \documentclass，跳过 \end{document} 检查（视为 \input 子文件片段） |
| ℹ️ info | TEX009 | - | 未找到 .log 文件，请运行 xelatex 后重检（编译后会在同目录生成 .log） |

## LATEX | 05_eukaryon.tex
  - 路径: D:\opencodetext\从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界\CN\sections\05_eukaryon.tex
  - Error: 0 | Warning: 2 | Pass: 0

| 级别 | 代码 | 行号 | 消息 |
|------|------|------|------|
| 🟡 warning | TEX001 | - | 缺少推荐宏包：geometry, amsmath, graphicx, booktabs, hyperref（仅警告，不影响编译判定） |
| ℹ️ info | TEX005 | - | 文件无 \documentclass，跳过 \end{document} 检查（视为 \input 子文件片段） |
| ℹ️ info | TEX009 | - | 未找到 .log 文件，请运行 xelatex 后重检（编译后会在同目录生成 .log） |
| 🟡 warning | TEX012 | 156 | 使用了 \resizebox{\textwidth} 强制缩放（可能导致字体不一致） |

## LATEX | 06_cortex.tex
  - 路径: D:\opencodetext\从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界\CN\sections\06_cortex.tex
  - Error: 0 | Warning: 1 | Pass: 0

| 级别 | 代码 | 行号 | 消息 |
|------|------|------|------|
| 🟡 warning | TEX001 | - | 缺少推荐宏包：geometry, amsmath, graphicx, booktabs, hyperref（仅警告，不影响编译判定） |
| ℹ️ info | TEX005 | - | 文件无 \documentclass，跳过 \end{document} 检查（视为 \input 子文件片段） |
| ℹ️ info | TEX009 | - | 未找到 .log 文件，请运行 xelatex 后重检（编译后会在同目录生成 .log） |

## LATEX | 07_long_horizon.tex
  - 路径: D:\opencodetext\从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界\CN\sections\07_long_horizon.tex
  - Error: 0 | Warning: 1 | Pass: 0

| 级别 | 代码 | 行号 | 消息 |
|------|------|------|------|
| 🟡 warning | TEX001 | - | 缺少推荐宏包：geometry, amsmath, graphicx, booktabs, hyperref（仅警告，不影响编译判定） |
| ℹ️ info | TEX005 | - | 文件无 \documentclass，跳过 \end{document} 检查（视为 \input 子文件片段） |
| ℹ️ info | TEX009 | - | 未找到 .log 文件，请运行 xelatex 后重检（编译后会在同目录生成 .log） |

## LATEX | 08_discrete.tex
  - 路径: D:\opencodetext\从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界\CN\sections\08_discrete.tex
  - Error: 0 | Warning: 1 | Pass: 0

| 级别 | 代码 | 行号 | 消息 |
|------|------|------|------|
| 🟡 warning | TEX001 | - | 缺少推荐宏包：geometry, amsmath, graphicx, booktabs, hyperref（仅警告，不影响编译判定） |
| ℹ️ info | TEX005 | - | 文件无 \documentclass，跳过 \end{document} 检查（视为 \input 子文件片段） |
| ℹ️ info | TEX009 | - | 未找到 .log 文件，请运行 xelatex 后重检（编译后会在同目录生成 .log） |

## LATEX | 09_presentation.tex
  - 路径: D:\opencodetext\从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界\CN\sections\09_presentation.tex
  - Error: 0 | Warning: 1 | Pass: 0

| 级别 | 代码 | 行号 | 消息 |
|------|------|------|------|
| 🟡 warning | TEX001 | - | 缺少推荐宏包：geometry, amsmath, graphicx, booktabs, hyperref（仅警告，不影响编译判定） |
| ℹ️ info | TEX005 | - | 文件无 \documentclass，跳过 \end{document} 检查（视为 \input 子文件片段） |
| ℹ️ info | TEX009 | - | 未找到 .log 文件，请运行 xelatex 后重检（编译后会在同目录生成 .log） |

## LATEX | 10_feedback.tex
  - 路径: D:\opencodetext\从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界\CN\sections\10_feedback.tex
  - Error: 0 | Warning: 1 | Pass: 0

| 级别 | 代码 | 行号 | 消息 |
|------|------|------|------|
| 🟡 warning | TEX001 | - | 缺少推荐宏包：geometry, amsmath, graphicx, booktabs, hyperref（仅警告，不影响编译判定） |
| ℹ️ info | TEX005 | - | 文件无 \documentclass，跳过 \end{document} 检查（视为 \input 子文件片段） |
| ℹ️ info | TEX009 | - | 未找到 .log 文件，请运行 xelatex 后重检（编译后会在同目录生成 .log） |

## LATEX | 11_system_agent.tex
  - 路径: D:\opencodetext\从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界\CN\sections\11_system_agent.tex
  - Error: 0 | Warning: 1 | Pass: 0

| 级别 | 代码 | 行号 | 消息 |
|------|------|------|------|
| 🟡 warning | TEX001 | - | 缺少推荐宏包：geometry, amsmath, graphicx, booktabs, hyperref（仅警告，不影响编译判定） |
| ℹ️ info | TEX005 | - | 文件无 \documentclass，跳过 \end{document} 检查（视为 \input 子文件片段） |
| ℹ️ info | TEX009 | - | 未找到 .log 文件，请运行 xelatex 后重检（编译后会在同目录生成 .log） |
| ℹ️ info | TEX016 | 88 | TikZ 图 #1 (行 88): standalone 编译失败，跳过重叠检测 |

## LATEX | 12_discussion.tex
  - 路径: D:\opencodetext\从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界\CN\sections\12_discussion.tex
  - Error: 0 | Warning: 1 | Pass: 0

| 级别 | 代码 | 行号 | 消息 |
|------|------|------|------|
| 🟡 warning | TEX001 | - | 缺少推荐宏包：geometry, amsmath, graphicx, booktabs, hyperref（仅警告，不影响编译判定） |
| ℹ️ info | TEX005 | - | 文件无 \documentclass，跳过 \end{document} 检查（视为 \input 子文件片段） |
| ℹ️ info | TEX009 | - | 未找到 .log 文件，请运行 xelatex 后重检（编译后会在同目录生成 .log） |

## LATEX | 13_conclusion.tex
  - 路径: D:\opencodetext\从黑圣杯到令咒系统_长程实践的离散本质与Agent治理边界\CN\sections\13_conclusion.tex
  - Error: 0 | Warning: 1 | Pass: 0

| 级别 | 代码 | 行号 | 消息 |
|------|------|------|------|
| 🟡 warning | TEX001 | - | 缺少推荐宏包：geometry, amsmath, graphicx, booktabs, hyperref（仅警告，不影响编译判定） |
| ℹ️ info | TEX005 | - | 文件无 \documentclass，跳过 \end{document} 检查（视为 \input 子文件片段） |
| ℹ️ info | TEX009 | - | 未找到 .log 文件，请运行 xelatex 后重检（编译后会在同目录生成 .log） |
