# Public evidence status

This file separates what is already completed locally from what still requires an external account or review.

## Completed locally

- Runnable `cgm-cardio` v0.2 source repository with signal and AID modules.
- CGM and ECG-derived beat adapters.
- General time-alignment utility with provenance and timezone checks.
- CGM/HRV feature extraction and participant-day quality control.
- Participant-grouped out-of-fold benchmark.
- Unit tests and GitHub Actions workflow.
- Real-data run on PhysioNet BUT CGM v1.0.0.
- Saved metrics, row-level predictions, plots and run manifest.
- Data card, protocol, external-PR package and software-paper outline.
- simglucose 0.2.11 AID closed-loop benchmark: 30 virtual patients, three forecasters, patient-level split, AI insulin-suspension safety layer, consensus CGM endpoints and task-aware alarm metrics.
- AID protocol, simulator data card, flagship methods-paper outline and GluPredKit-focused external PR plan.
- Pre-registered threshold-sensitivity sweep (0.20–0.50, 700 clinical rows, two added baselines): prediction–utility discordance judged **robust** — the AUPRC-best model is utility-worst at all five thresholds; the non-learned persistence baseline becomes utility-best at the three higher thresholds.
- Paired 24 h CGM/insulin trace figure; serial execution fallback documented after a 6-worker pool hit MemoryError on the host.

## Public update (2026-12-05)

- Remote HEAD: `6967e16` (`Add multi-seed and scenario robustness results plus preprint draft`), 17 files changed.
- Newly public: `paper/main.tex`, `paper/refs.bib`, `paper/preview.html` (English preprint draft); `results/aid_extended/seeds/` (4 files) and `results/aid_extended/scenarios/` (4 files); updated `RESULTS.md`, `EVIDENCE_CARD.md`, `PAPER_OUTLINE.md`, `README.md`; scenario-column bug fix in `extended.py`.
- GitHub Actions: run `47447590690` — success on Python 3.10 / 3.11 / 3.12.
- Claim discipline: draft is **not submitted, not peer reviewed, no DOI**; do not write "published / accepted / DOI obtained".

## Public (verified 2026-12-04)

- Public repository: https://github.com/EthanShanghai/cgm-cardio (public, default branch `main`).
- Public commit history: initial commit `e484f82`; CI-fix commit `fdf7cec`.
- Release: https://github.com/EthanShanghai/cgm-cardio/releases/tag/v0.2.0
- GitHub Actions: https://github.com/EthanShanghai/cgm-cardio/actions/runs/47383999503 — success on Python 3.10 / 3.11 / 3.12.
- Note: the first CI run on `e484f82` failed because Ubuntu 26.04 runners no longer provide Python 3.9; fixed in `fdf7cec` by moving to a 3.10–3.12 matrix and making simulator imports lazy. Both failures and the fix are public in the Actions history.

## Not yet completed

- External issue or pull request to another project.
- Zenodo DOI.
- arXiv preprint (with DataCite DOI).
- Journal submission or peer-review record.
- Hospital cohort and cardiovascular outcome validation.
- Real-patient AID data, ethics approval and prospective clinical validation.
- External-use evidence for the benchmark beyond the author.

## Publication steps

1. Confirm the repository name and public visibility.
2. Create an empty GitHub repository without README/license.
3. From this directory run (a local `.git` already exists but has no commits yet):

```bash
git add .
git commit -m "v0.2.0: CGM signal pipeline and task-aware AID AI safety benchmark"
git branch -M main
git remote add origin https://github.com/YOUR_ACCOUNT/cgm-cardio.git
git push -u origin main
```

4. Create a GitHub release `v0.2.0`.
5. Enable GitHub Actions and confirm the test matrix passes.
6. Archive a release in Zenodo and replace the placeholder URL in `CITATION.cff`.
7. Submit the focused issue/PR described in `EXTERNAL_PR.md`.
8. Post an English methods preprint on **arXiv** (cs.LG / q-bio), clearly labelled in-silico. The head-to-head required robustness rerun (threshold sensitivity) is now complete and judged robust; remaining optional strengthening items are multi-seed CIs and meal-scenario perturbations (see `PAPER_OUTLINE.md` section 4 status column).

## Publication route constraints (verified 2026-12-04)

See `PAPER_OUTLINE.md` for full decision table and source URLs. Three constraints must not be skipped:

1. **arXiv, not medRxiv.** medRxiv is scoped to human health research and excludes preclinical work; our evidence is entirely in-silico. arXiv issues a citable DataCite DOI.
2. **JOSS is not immediately available.** It requires more than six months of public, active commit history, forbids a paper focused on new research results, and mandates an AI usage disclosure. A repository made public immediately before submission receives a desk rejection. Plan JOSS for after the six-month history exists.
3. **Core framing must change.** arXiv:2605.00645 (UVA, accepted to ML4H 2026) already published the task-aware "prediction accuracy does not imply downstream utility" result. Any submission must reposition as **closed-loop safety-layer model selection**, cite that work explicitly, and must not claim "first task-aware benchmark".

## Safe claims by state

| State | Accurate claim |
|---|---|
| Local repository only | “已建立并运行可复现研究仓库” |
| Public repository + commit | “已公开可复现代码与真实数据实验结果” |
| External PR open | “已向开源项目提交贡献并进入评审” |
| PR merged | “贡献已被项目合并” |
| Preprint posted | “方法学预印本已公开” |
| Journal accepted | “论文已录用”；此前只能写投稿/返修状态 |
| AID benchmark local run | “已完成 30 例虚拟患者的 in-silico AID 安全基准；三种模型使 TBR<70 相对不安全控制器下降 26.4–30.1 个百分点，并观察到预测指标与下游效用不一致”；不得写真实患者疗效、优于标准治疗或注册结论 |
| AID methods paper submitted | “AID 方法学论文已投稿”；不得写临床验证完成 |
