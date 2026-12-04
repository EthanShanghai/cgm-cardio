# 发表策略与投稿决策（v2）

> 核实日期：2026-12-04。本文取代此前的 v0.1 软件论文提纲与 v0.2 旗舰论文提纲，把「能不能发、发什么、投哪里、还差什么」写成可执行的决策表。所有外部事实附来源 URL，可追溯。

## 0. 结论先行

**能发，纯 in-silico 仿真不是障碍；但顺序和定位必须改两处，否则不是被拒，就是分量仍为 0。**

1. **可发表性已证实**：2026 年已有多篇基于 simglucose / 合成数据的论文正式发表，且标准写法就是明确声明"不证明临床安全性或疗效"。没有真人数据不是发表门槛。
2. **核心命题撞车**：`arXiv:2605.00645`《From Prediction to Practice: A Task-Aware Evaluation Framework for Blood Glucose Forecasting》（UVA，已被 ML4H 2026 Proceedings Track 接收）已经做过"预测准确 ≠ 下游效用"，并且用了真实三队列 + FDA 商业版 UVA/Padova 仿真。**直接以「首次提出任务感知评测」为主打投方法期刊，会被审稿人拿这篇拒稿。**
3. **预印本出口要改**：medRxiv 定位是人类健康研究且明确不收临床前研究，本项目不适用；**arXiv 才是正确出口**，且 arXiv 现发 DataCite DOI，可引用。
4. **JOSS 不是"现在就能投"**：免费、无 APC，但有三道硬门槛——仓库须公开满 6 个月且有活跃 commit 历史、论文不得聚焦新研究结果、**强制 AI usage disclosure**。现在投必被 desk reject。
5. **默认零成本路径**：公开 GitHub → arXiv 预印本 → 补阈值敏感性与统计严谨性 → 再决定方法期刊或 JOSS。

## 1. 已核实的外部事实（可追溯）

| # | 事实 | 来源 | 对本项目的意义 |
|---:|---|---|---|
| 1 | 《From Prediction to Practice: A Task-Aware Evaluation Framework for Blood Glucose Forecasting》，Namazi & Shakeri（UVA），**Accepted to ML4H 2026 Proceedings Track**；用 event-level recall、false alarms / patient-day、FDA-accepted UVA/Padova 反事实干预臂，结论为 forecasting accuracy 与 task-relevant usefulness 存在落差 | https://arxiv.org/abs/2605.00645v2 | **头号撞车风险**，必须重新定位并列为必引 |
| 2 | 《Tail-Risk-Aware MPC for Hypoglycemia Mitigation in AID》，simglucose 10 虚拟患者、3 seeds、5 预设工况，结论明确写 "do not establish clinical safety or efficacy"，已正式发表 | https://www.mdpi.com/2218-1989/16/10/759 | 纯仿真可发表；"不宣称临床"是标准写法，不是减分 |
| 3 | 《A Comprehensive Benchmark of ML Methods for Blood Glucose Prediction in T1D》，因数据访问受限**全部使用物理合成数据**，仍正式发表，并写明 "validation on the original clinical recordings is planned" | https://www.mdpi.com/2076-3417/16/8/3928 | 门槛下限比预估低；但也说明这类稿件属"方法学/工程"档，非临床档 |
| 4 | 2025 年 ScienceDirect 论文用 simglucose 做 CGM 降噪与长程预测；2026 年 SCITEPRESS 论文专门扩展 simglucose 的反调节激素与运动模块 | https://www.sciencedirect.com/science/article/pii/S2405959525000712 · https://www.scitepress.org/Papers/2026/151886/151886.pdf | 仿真器社群活跃，related work 充足，投稿有明确归属领域 |
| 5 | medRxiv 官方：面向 "human health research"，FAQ 明确不接收临床前研究、不接收单纯工具/算法公告 | https://www.medrxiv.org/content/about-medrxiv · https://www.medrxiv.org/about/faq | **不投 medRxiv**；此前提纲中 "arXiv / medRxiv-style" 的模糊表述作废 |
| 6 | arXiv 预印本由 DataCite 配发 DOI（`10.48550/arXiv.*`），可发现、可引用 | https://arxiv.org/abs/2605.00645 | arXiv 是低成本拿到"可引用记录"的最快出口 |
| 7 | JOSS 投稿要求：OSI 许可、公开可浏览可提 issue、**论文不得聚焦用该软件做出的新研究结果**、仓库须有公开开发历史 | https://joss.readthedocs.io/en/latest/submitting.html | JOSS 只能写软件本体，模型—效用错位这一发现必须放到主论文 |
| 8 | JOSS 预筛硬门槛：**公开满 6 个月以上且开发活跃**，"a repo dump is not a history"，会跑自动化 commit 分布检查；Research impact 可用 benchmark + reproducible materials 满足 | https://joss.readthedocs.io/en/latest/submitting.html | 仓库刚建、无 commit，**现在投必被 desk reject** |
| 9 | JOSS 要求 State of the field 提供 "build vs. contribute" 论证；论文 750–1750 words，Markdown，公开 GitHub issue 评审；**完全免费** | https://joss.theoj.org/about · https://joss.readthedocs.io/en/latest/paper.html | 与 `EXTERNAL_PR.md` 的 GluPredKit 贡献策略天然呼应，是加分项 |
| 10 | JOSS **强制 AI usage disclosure**：须披露所用工具/版本、用于代码/文档/论文何处、并声明人工已复核全部输出且核心设计由人决定；缺失或含糊可被视为伦理违规，严重时可通知机构 | https://joss.theoj.org/about · https://joss.readthedocs.io/en/latest/review_criteria.html | **本项目全部代码与文档为 AI 辅助生成，这是必须主动写的红线，不能省** |

## 2. 差异化定位（最关键的一改）

| 维度 | 撞车论文 2605.00645 | 本项目 v0.2 | 可写进摘要的 claim |
|---|---|---|---|
| 评测对象 | 预测器（forecaster）本身 | **接进闭环的安全层**（controller + 固定停针策略） | 闭环侧的模型选择，不是预测器评测框架 |
| 仿真臂 | 反事实干预：预测改变胰岛素方案后葡萄糖如何响应（离线） | 24h 闭环轨迹，统计 TIR/TBR/TAR/CV、低血糖事件、暂停比例 | 下游临床终点，而非预测响应保真度 |
| 数据 | 三个真实临床队列 + FDA 接受的商业 S2008 | 纯开源 simglucose 30 例虚拟患者 + 患者级留出 | 完全可复现、零数据准入限制 |
| 对照设计 | 真实数据切片 + 干预剂量选择 | **故意做坏的 hypo-prone 压力臂** + 标准基础-大剂量基线 + 三种模型 | 明确"救回来了但没救好"，不是效果宣称 |
| 主结论 | accuracy–utility gap | 在固定阈值 0.35 停针策略下，**AUPRC 最高的 MLP 下游 TBR 降幅最小** | 闭环场景下按 AUPRC 选模型会选错 |

**修订后的工作题目（英文，二选一）**

- *Model selection for a hypoglycemia safety layer in automated insulin delivery: a closed-loop in-silico benchmark with clinical endpoints*
- *Does better hypoglycemia forecasting improve closed-loop safety? An in-silico AID benchmark*

摘要与 related work 必须显式写：*complementary to task-aware forecaster evaluation (Namazi & Shakeri, 2026)*，定位为**闭环侧独立证据 + 开源可复现实现**。

**诚实评估**：这个定位"窄而真"，分量从"提出新评测框架"降为"闭环侧补充证据 / 独立复现"，但**可发表性反而提高**，且不与已接收论文正面冲突。切勿再写 "first task-aware benchmark"。

## 3. 四条出口决策表

| 出口 | 同行评审 | 成本 | 前置条件 | 现在可否投 | 分量 | 判断 |
|---|---|---|---|---|---|---|
| **arXiv 预印本**（cs.LG + q-bio） | 否 | 免费 | 英文全文 + 公开仓库 | **可以，写完即投** | 中等：有 DOI、可引用，但须标注未评审 | **首选，立即做** |
| **JOSS** | 是（公开 issue 评审） | 免费 | 公开满 6 个月 + 软件论文不写新结果 + AI disclosure | 现在不行 | 中等偏上：正式期刊论文、Crossref DOI | 6 个月后 |
| **JBHI / JBI / DTT 方法栏** | 是 | 多数混合期刊无 APC，逐刊确认 | 补实验 + 差异化 + 必引文献 | 现在不建议 | 中上 | 补完第 4 节再说 |
| MDPI 系列（Appl Sci / Metabolites 等） | 是 | **有 APC，价格敏感不推荐** | 门槛相对低 | 可投但不优 | 中 | 备选，不优先 |
| medRxiv | 否 | 免费 | 不适用（临床前/无人类数据） | **不要投** | — | 排除 |
| 临床疗效期刊 | 是 | — | 真实队列 + 伦理 + 前瞻 | 不可及 | 高但远期 | 不列入当前计划 |

> 成本口径按"零成本、单人可执行"排序；不为了"看起来像论文"去付 APC。

## 4. 投稿前必补清单（审稿人必挑，按优先级）

状态口径（2026-12-04）：✅ 已完成并记录 ｜ 🟡 代码就绪、实验待运行 ｜ ⬜ 待写

| # | 缺口 | 为什么会被挑 | 补法 | 状态 |
|---:|---|---|---|---|
| 1 | **阈值 0.35 敏感性** | 结论可能随阈值反转，会被质疑"预测—效用错位只是阈值假象" | 扫 0.20/0.30/0.35/0.40/0.50 重跑闭环，报告 TBR 降幅与排序是否稳定。**头号必补** | ✅ 已完成。700 条临床行；按预注册规则判定 **robust**：AUPRC 最优的 MLP 在 5 个阈值下效用排名**全部第 5（最差）**，rank_gap 恒为 +4，非阈值假象。见 `results/RESULTS.md` 扩展章节与 `threshold_rank_stability.csv` |
| 2 | 多 seed / 置信区间 | 现只有点估计，无 CI、无显著性检验 | 至少 5 个 seed，bootstrap CI，配对比较 | ✅ 已完成 7/13/21 三个额外划分 + 主 42，2000-draw bootstrap：logistic 31.5 pp [30.4, 33.5] vs MLP 28.0 pp [26.4, 29.8]，区间不重叠。n=3，区间为描述性；配对显著性检验列为 future work |
| 3 | 对照模型偏弱 | 仅三个 sklearn 模型，说服力有限 | 加 persistence、一个梯度提升或 LSTM 基线 | ✅ 已完成。新增 `hist_gb`（梯度提升）与非学习 `persistence`；后者 AUPRC 最低却在 0.35–0.50 三个高阈值下效用最高，进一步支持"准确率≠效用" |
| 4 | 场景覆盖窄 | 仅 nominal + meal_size_shift | 补 meal_timing_shift、漏餐、CGM 缺失、运动扰动 | ✅ meal_timing_shift / missed_meal / late_snack 三场景已完成（150 条临床行），AI 臂降 TBR 26.4–35.1 pp，logistic 两场景最优；CGM 缺失与运动扰动仍未纳入，已写入论文 Limitations |
| 5 | Figure 2 缺失 | 旧提纲列了 "CGM traces for unsafe vs AI-safety controller"，结果目录里没有 | 补单患者 24h 对照轨迹图 | ✅ 已完成。`results/aid_trace_comparison.png`，数据已核对（早期重合、后期分叉） |
| 6 | State of the field | JOSS 与期刊都会问"为何不直接贡献给现有项目" | 写清 build vs. contribute，呼应 `EXTERNAL_PR.md` 的 GluPredKit 策略 | ✅ 已写入 `paper/main.tex` §5.4 / `preview.html` §5.4 |
| 7 | **AI usage disclosure** | JOSS 强制；其他期刊也日益要求 | 写明工具/版本/用途，声明人工复核全部输出、核心设计决策由人做出 | ✅ 已写入 §8（含"无伪造数据/引文/结果"声明与人工复核范围） |
| 8 | 必引文献 | 漏掉 2605.00645 会被直接指出"未对比同期工作" | 见第 5 节 | ✅ 9 篇全部核准书目信息并写入 `paper/refs.bib`；2605.00645 在 §1/§2/§5.1 显式对比 |
| 9 | 投稿元数据 | 缺一即退修 | 单位、ORCID、数据/代码可用性声明、伦理 "not applicable"、利益冲突、funding "none" | 🟡 数据/伦理/利益冲突/funding 已写入 §7–8；**姓名、单位、邮箱、ORCID为占位符，须由作者填写后才能上传 arXiv** |

**投稿就绪度判断（2026-12-05 更新）**：1–8 项全部完成。阈值稳健性、多 seed CI、场景扰动三项加固实验均已跑完并落盘；仓库已公开（v0.2.0 release + CI 全绿）；英文全文草稿已完成于 `paper/main.tex`（含 9 篇核准引文、全部图表、AI usage disclosure、§5.4 build vs. contribute）。**唯一剩余阻塞项是第 9 项：作者姓名、单位、邮箱、ORCID 需由本人填写**，填完即可上传 arXiv（cs.LG + q-bio.QM）。本地无 LaTeX 编译器，可用 Overleaf 免费在线编译；`paper/preview.html` 为即时可读的全文预览。

## 5. 最小必引文献集

| 主题 | 文献 |
|---|---|
| **同期撞车（必引且须显式对比）** | Namazi & Shakeri, *From Prediction to Practice*, arXiv:2605.00645, ML4H 2026 |
| 仿真器 | Xie, simglucose (2018)；Dalla Man et al. 2014（UVA/Padova 扩展） |
| FDA 语境 | Kovatchev et al. 2008/2009（**原始商业 S2008 被接受用于临床前测试；须与 MIT 开源复现严格区分**） |
| 临床终点 | Battelino et al. 2019 Time-in-Range 国际共识 |
| 同类软件 | GluPredKit JOSS 软件论文 |
| 同领域 in-silico 工作 | Metabolites 2026 Tail-Risk MPC；Appl Sci 2026 血糖预测 benchmark；ScienceDirect 2025 simglucose 降噪预测；SCITEPRESS 2026 扩展 simglucose |
| 真实数据（v0.1 模块） | PhysioNet BUT CGM v1.0.0, DOI 10.13026/hv8f-3w60, CC BY 4.0 |

## 6. 禁述与状态措辞

| 不能写 | 正确写法 |
|---|---|
| 论文已发表 / 成果已公开 | 按真实状态逐级写：未投稿 → 预印本已公开（未经同行评审）→ 已投稿 → 返修中 → 已录用 |
| 首次提出任务感知血糖预测评测 | "在闭环安全层的模型选择上提供互补的 in-silico 证据"，并引用 2605.00645 |
| 验证了真实患者低血糖预警有效性 | in-silico methodological benchmark / 虚拟患者方法学研究 |
| AI 优于标准治疗 | 标准基础-大剂量基线 TIR 85.2%、TBR<70 5.9%，仍显著更安全（AI 组 59–62% / 19–23%） |
| FDA 批准 / 完成注册 | 原始商业 S2008 曾被接受用于临床前测试；simglucose 是 MIT 开源复现 |
| 代码由我独立编写 | 按 JOSS 要求披露 AI 辅助生成，并说明人工复核范围 |
| 医学博士（学历表述） | 对外仅写"博士研究生学历/博士毕业" |

## 7. 默认执行顺序（零成本、单人）

1. **公开 GitHub + `v0.2.0` release + Actions 绿灯** —— 唯一能让分量从 ≈0 变非零的动作，其他一切的前提。
2. **补第 4 节第 1–2 项实验**（阈值扫描优先，多 seed 次之），把"错位"从单点观察变成稳健结论。
3. **写英文全文并挂 arXiv**（cs.LG / q-bio），明确标注 in-silico，必引 2605.00645，拿到 DOI。
4. **向 GluPredKit 提最小 PR**，留下外部 review 记录。
5. **公开满 6 个月后投 JOSS**：只写软件本体，附 AI usage disclosure 与 build vs. contribute 论证。
6. 方法期刊投稿，视补实验后的差异化强度再定；不预先承诺。
7. 真实队列、伦理、前瞻验证属于另一量级，当前不列入。

## 8. 一句话

> **能发，但先把题目改了、把阈值扫描补上、把仓库公开——否则不是被拒，是分量仍为 0。**

---

## 附：旧提纲归档要点（保留可追溯）

- **v0.1 软件论文**：`cgm-cardio: an open-source pipeline for synchronized CGM–ECG/PPG feature extraction and exploratory cardiometabolic signal analysis`；JOSS / Bioinformatics Advances / SoftwareX；结构为 Summary → Statement of need → Methods → Architecture → Benchmark → Results（负 R²）→ Limitations → Conclusion。JOSS readiness checklist 中的 "stable public repo / Zenodo DOI / external-use evidence" 现已被第 1、8 条事实升级为硬门槛。
- **v0.2 旗舰论文旧题**：`A task-aware in-silico benchmark for AI hypoglycemia safety layers in automated insulin delivery` —— **该题因撞车已停用**，改用第 2 节修订题目；其余 Main sections（Background / Simulator / Controllers / Forecasting protocol / Clinical endpoints / Results / Discussion / Conclusion）与 Claim discipline（in-silico、virtual patients、methodological benchmark；不写 clinical validation / approved algorithm / patient safety demonstrated）继续有效。
