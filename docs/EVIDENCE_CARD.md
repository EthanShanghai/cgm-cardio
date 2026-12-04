# 技术证据卡（对外一页）

> **状态：已公开（GitHub 仓库 + v0.2.0 release + CI 绿灯），尚未有 DOI / 外部 PR / 论文。** 现在起仓库链接可作为可核验证据使用；但 DOI、PR、论文仍为未完成状态，不得提前表述。

## 一句话可陈述的版本

- **中文：** 搭建了一个 30 例虚拟 1 型糖尿病患者的 AID（自动胰岛素输注）AI 安全层任务感知基准，比较三种低血糖预测模型及其对 TIR/TBR、低血糖事件与胰岛素暂停的影响；发现预测指标（AUPRC）与下游安全效用不一致。
- **English:** *"I built a task-aware in-silico benchmark for AI hypoglycemia safety layers in automated insulin delivery, and showed that forecast discrimination alone can select the wrong model for downstream clinical utility."*
- **性质限定语（必须紧跟）：** `in-silico methodological benchmark` / `in-silico 方法学研究`，不是临床验证。

## 可核验事实

| 项目 | 内容 |
|---|---|
| 仓库 | `cgm-cardio` v0.2.0（MIT）；两个模块：signal（v0.1）+ AID（v0.2，旗舰） |
| 真实数据 | PhysioNet BUT CGM v1.0.0，DOI 10.13026/hv8f-3w60，CC BY 4.0；63 条测量、58 名参与者、579 参与者日 |
| 仿真器 | simglucose 0.2.11（MIT），UVA/Padova S2008 的开源 Python 实现；**不等同于**被 FDA 接受的商业版 S2008 |
| 虚拟队列 | 30 名 T1D 虚拟患者（10 青少年 / 10 成人 / 10 儿童）；24 小时、3 分钟采样；seed 42 |
| 划分 | 20 例训练 / 10 例患者级留出；训练集只用 nominal，测试集含 nominal + meal_size_shift |
| 预测任务 | 未来 30 分钟内 CGM <70 mg/dL；Logistic / Random Forest / MLP |
| 安全动作 | 预测风险 ≥0.35 或当前 CGM <70 时暂停胰岛素 |
| 评测体系 | 2019 国际共识终点（TIR 70–180、TBR <70/<54、TAR >180/>250、CV ≤36%）+ 事件召回、误报/患者日 + 控制代价 |
| 防泄漏 | 按虚拟患者划分；特征只用当前/过去 CGM、胰岛素、进餐、时钟；闭环评测期间模型冻结 |
| 规模 | 主运行：训练 4,733 行、留出预测 4,758 行、闭环评测 100 条轨迹；阈值扫描：700 条临床行（5 阈值 × 7 臂 × 20 轨迹） |
| 可复现 | 运行清单、逐行留出预测、完整 CGM/胰岛素轨迹、三张图、23 项单元测试、GitHub Actions、SHA256 校验清单（28 个结果文件） |
| 边界 | in-silico；无真实患者、无伦理、无注册、无 MACE/卒中硬结局 |

## 关键结果（正式全队列运行）

| 模型 | ROC-AUC | AUPRC | 事件召回 | 误报/患者日 | 下游 TBR<70 降幅 |
|---|---:|---:|---:|---:|---:|
| Logistic | 0.921 | 0.649 | **0.873** | 5.04 | **30.1 个百分点** |
| Random Forest | 0.916 | 0.629 | 0.825 | 4.94 | 28.0 个百分点 |
| MLP | 0.917 | **0.655** | 0.603 | **3.33** | 26.4 个百分点 |

| 控制器 | TIR | TBR<70 | TBR<54 | 严重低血糖事件/轨迹 |
|---|---:|---:|---:|---:|
| 激进控制器，无安全层 | 48.9% | 49.1% | 34.2% | 3.60 |
| + AI Logistic 安全层 | 61.7% | 19.0% | 12.5% | 1.80 |
| + AI RF 安全层 | 59.5% | 21.0% | 13.3% | 1.75 |
| + AI MLP 安全层 | 59.2% | 22.6% | 12.6% | 1.85 |
| 标准基础-大剂量基线 | **85.2%** | **5.9%** | **1.7%** | **0.70** |

**核心论点：** MLP 的 AUPRC 最高、Brier 最低、误报最少，但事件召回最低、下游 TBR 降幅最小；Logistic 的 AUPRC 略低，却有最高事件召回与最大临床效用。只看预测指标会选错模型。同时必须如实保留两点代价：安全层使 CV 升至约 59–62%（血糖变异增大），且标准基础-大剂量基线仍显著更安全。

**阈值稳健性（投稿前必补，已完成）：** 在 0.20/0.30/0.35/0.40/0.50 全部五个阈值重跑闭环后，AUPRC 最优的 MLP 下游效用排名**始终第 5（最差）**，TBR 降幅 25.1–28.2 个百分点，rank_gap 恒为 +4——错位不是阈值假象。新增的非学习 persistence 基线 AUPRC 最低（0.521），却在 0.35–0.50 三个高阈值下效用第一（30.1–30.6 pp），进一步坐实"预测准确率≠临床效用"。

## 禁述清单

| 不能写 | 原因 |
|---|---|
| 验证了真实患者低血糖预警有效性 | 全部为虚拟患者仿真 |
| 算法优于标准治疗 / 可替代临床决策 | 标准基线 TIR 85.2% 明显更优 |
| FDA 批准 / 完成注册 / 可用于临床 | simglucose 是 MIT 开源复现，非被 FDA 接受的商业软件 |
| 心梗 / 卒中预警模型 | 公共数据无 MACE、卒中、心血管死亡等硬结局 |
| 论文已发表 / 已录用 | 无投稿记录；仓库已公开不等于论文已发表 |
| 已有 DOI / 已被引用 | 尚未申请 Zenodo DOI，无外部引用 |
| 医学博士（学历表述） | 对外仅写"博士研究生学历/博士毕业"，不虚构学位 |

## 对外提交哪一部分

| 对象 | 提交内容 | 意义 |
|---|---|---|
| 自建公开仓库 | 整个 `cgm-cardio` v0.2.0（signal + aid、测试、协议、结果、图表）+ release | 代表作；v0.1 降为其中一个子模块 |
| GluPredKit 外部 PR | 一个事件级低血糖报警 Metric，或一个 simglucose trace Parser | 外部 review 记录；该项目已有 JOSS 论文 |
| 方法学论文 | 任务感知 AID 安全基准（目标 JBHI/JBI/DTT，非临床疗效期刊） | 可引用记录；软件伴生论文可投 JOSS |
| 求职 / BP | 本证据卡 + 仓库 / PR / DOI / 论文状态链接 | 把技术能力翻译成对方能核验的语言 |

## 链接位（截至 2026-12-04）

| 项目 | 链接 / 编号 | 状态 |
|---|---|---|
| 公开仓库 URL | https://github.com/EthanShanghai/cgm-cardio | ✅ 已公开 |
| v0.2.0 release | https://github.com/EthanShanghai/cgm-cardio/releases/tag/v0.2.0 | ✅ 已发布 |
| 首个 commit | `e484f82`；CI 修复 commit `fdf7cec` | ✅ 可查 |
| GitHub Actions 通过记录 | https://github.com/EthanShanghai/cgm-cardio/actions/runs/47383999503 | ✅ 通过（Python 3.10/3.11/3.12） |
| Zenodo DOI | 待填 | 未申请 |
| 外部 issue / PR | 待填 | 未提交 |
| 预印本 / 投稿编号 | 待填 | 未投稿 |

> 填写规则：只有状态变为"已公开/已合并/已录用"后，才可在简历或 BP 中使用对应措辞。仓库现已公开，但 DOI、PR、论文仍未完成，不得写"已发表/已录用"。详见 `PUBLIC_EVIDENCE.md`。
