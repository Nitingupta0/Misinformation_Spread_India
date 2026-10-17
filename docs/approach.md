# NetSentry Capstone Approach

## Plan
1. Consolidate the problem framing, novelty claims, and requirements from the two project docs.
2. Ground the approach in published work on temporal GNN rumor detection, coordination detection, and dataset standards.
3. Define the unified temporal graph representation and the dual outputs (virality and coordination).
4. Specify data, training, and evaluation protocols with early-window and LOEO consistency.
5. Produce a phased build plan with milestones, risks, and open questions.

## Todo
- Run and summarize the Phase 1A LOEO baseline across the matched early-window settings.
- Inspect `data/processed/baseline_metrics.json` once produced and decide whether feature schema tweaks are needed.
- Keep the temporal graph and coordination outputs aligned to the same truncated snapshot.
- Move to the temporal GNN only after the baseline metrics and calibration gaps are clear.
- Build the dashboard view and early-window replay controls after model outputs are stable.
- Validate on PHEME and optionally extend with FakeNewsNet and Hindi/Hinglish.

## Decisions (Phase 0 defaults)
- TTT baseline: use the 2025 PLOS TTT paper as the reproducible baseline; add the earlier TTT lineage citation once verified.
- Dataset: start with the PHEME 5-event figshare release; add the 9-event veracity set after the pipeline is stable.
- Early-window defaults: time windows = 30 min, 1 hr, 2 hr; count windows = K=10, 25, 50 interactions.
- Virality bins: per-event tertiles (33/33/34) for balanced classes.

## Current iteration scope
Phase 1A is no longer the active task: LOEO baseline metrics are recorded in `data/processed/baseline_metrics.json` across the configured early windows. The immediate goal is a truthful mentor demo, not claiming completion of the full research roadmap. The live temporal signal remains a deterministic heuristic; the bounded TGN benchmark underperformed the baseline and stays research-only. Track demo readiness in `progress.md` and `todos.md`; return to Phase 1B only with a full, comparable evaluation plan.

## Problem framing
NetSentry is an early-warning system for misinformation cascades that unifies two signals in one workflow: (a) early virality forecasting from a temporal diffusion graph, and (b) coordinated amplification detection from user-behavior similarity graphs. This is aligned with the identified gaps in the literature that treat these tasks separately, use mismatched evaluation protocols, and largely ignore multilingual or Indian social media contexts.

## Research synthesis (what we must respect)
### Temporal rumor detection and temporal GNNs
- Song et al. propose a temporally evolving graph neural network for fake news detection that fuses structure, content semantics, and temporal information on a dynamic diffusion graph, showing that temporal modeling improves detection compared to static graph baselines [1].
- The Temporal Tree Transformer (TTT) models rumor propagation as trees across time windows and uses GRU-based aggregation, reporting LOEO evaluation on PHEME and strong Macro-F1 performance [2]. The earlier TTT lineage cited in the project docs will be added once the exact source is verified.
- Peng et al. introduce a temporal propagation structure approach that applies structural entropy to denoise weighted propagation trees before classification, highlighting that early rumor graphs are noisy and benefit from structure-preserving denoising [3].
- A 2023 survey of graph-based fake news detection emphasizes propagation-based modeling and identifies early detection as an urgent open problem [6].

### Coordination detection
- Pacheco et al. present an unsupervised framework to uncover coordinated networks by building coordination graphs from shared behavioral traces and applying community detection, validated across multiple case studies [4].
- Cinelli et al. show that coordinated accounts tend to act closer to the root of cascades, spread faster, and measurably increase cascade reach, motivating early coordination signals as predictors of virality risk [5].

### Datasets and multilingual context
- PHEME provides rumor and non-rumor Twitter threads with event-level separation; the figshare release documents five breaking-news events and dataset structure down to source tweets and reactions [7].
- PHEME also has extended variants with more events and veracity labels (true, false, unverified) listed by the dataset authors [8]. For Phase 0, start with the 5-event figshare release and add the 9-event veracity set later.
- FakeNewsNet provides two datasets (PolitiFact and GossipCop) with news content plus social context and dynamic propagation signals, explicitly designed for early detection tasks [10].
- MuRIL and IndicBERT provide Indian-language representations and are suitable for Hindi and code-mixed text, a core requirement for the India-focused extension [11, 12].

## Proposed system approach
### 1) Data pipeline and temporal graph construction
- Parse each story thread into an event log: (user, action, target, timestamp).
- Early-window truncation is applied before graph construction, with two modes: first X minutes or first K interactions. This ensures consistent early-window evaluation across modules.
- Build a directed temporal graph where nodes are users and posts, and edges represent retweet, reply, and mention actions with timestamps and inter-arrival deltas.
- For sparse early windows, apply a denoising step inspired by structural entropy modeling to reduce noise while preserving propagation structure [3].

### 2) Virality forecasting model (temporal GNN)
- Use a temporal GNN backbone (TGN or TGAT) to embed the early-window graph. If compute is limited, start with a GraphSAGE + GRU baseline and upgrade to TGN/TGAT after the pipeline is stable.
- Multi-head outputs:
  - Virality class head: 3 classes (low, medium, high), with class boundaries defined by event-specific quantiles to avoid imbalance.
  - Time-to-peak head: regression for the estimated time to peak in hours.
- Optional: a veracity classification head can be added if labels are available (PHEME provides rumor vs non-rumor; veracity variants exist in extended datasets).

### 3) Coordination detection pipeline
- Construct per-user behavioral traces using URLs, hashtags, retweeted post IDs, and activity bins.
- Compute TF-IDF or frequency-normalized vectors and build a similarity graph using cosine similarity.
- Retain only the top similarity edges to limit noise and apply Louvain community detection [4].
- Produce per-cluster suspicion scores using size, similarity, and event breadth; expose cluster details in the dashboard.

### 4) Unified outputs and dashboard
- A single story-level view should show virality risk, time-to-peak, and coordination clusters for the same early-window snapshot.
- The early-window slider should re-run both the temporal GNN and coordination pipeline on the truncated graph to keep outputs comparable.
- Add a cascade replay view to visualize how the risk score and coordination clusters evolve over time.

## Evaluation plan
- Protocol: Leave-One-Event-Out (LOEO) on PHEME, with matched early-window truncation for both virality and coordination heads [2, 7].
- Metrics:
  - Virality head: Macro-F1, accuracy, calibration error.
  - Time-to-peak: MAE and coverage of a prediction interval.
  - Coordination: cluster-level precision using proxy labels (e.g., high-similarity clusters vs. background) plus qualitative case studies from known coordinated events [4, 5].
- Ablations:
  - Remove temporal edge features.
  - Remove denoising.
  - Swap the coordination traces (hashtags-only vs URL-only vs combined).

## Implementation roadmap
Phase 0: Data preparation and baselines
- Build PHEME loader, early-window truncator, and graph builder.
- Reproduce TTT-style LOEO evaluation on the PHEME 5-event release as a baseline [2, 7].

Phase 1A: Baseline metrics and calibration
- Run `scripts/train_baseline.py` against the cached PHEME data.
- Write and inspect `data/processed/baseline_metrics.json` for every LOEO fold and early-window setting.
- Summarize Macro-F1, accuracy, calibration error, and time-to-peak MAE before changing the encoder.
- Decide whether the baseline feature schema needs any targeted changes.

Phase 1B: Temporal GNN upgrade
- Replace the baseline encoder with TGN/TGAT after the baseline metrics are recorded.
- Add multi-head outputs for virality class and time-to-peak.
- Validate early-window performance and calibrate thresholds against the Phase 1A baseline.
- **Result (2026-10-17):** the graph encoder underperformed (pure-graph LOEO macro-F1 0.17–0.19; hybrid head 0.181–0.325, mean 0.259) while a plain logistic regression on the existing handcrafted features reached mean 0.690 — so the cheapest real upgrade is a stronger *classifier* on the current features (`scripts/baseline_stronger.py`), not a temporal GNN. Any GNN work must first beat 0.690 on the identical folds.
- **Shipped (2026-10-17, §K):** the logistic classifier is now a live, served artifact — `ml/temporal/virality.py` + `POST /v1/virality` + `GET /v1/virality/benchmark` + the `/evaluator` 'Virality Research' panel; the committed benchmark reproduces 0.6900 vs 0.3935. It forecasts **virality class, not veracity** (labels are event-relative tertiles), so the production veracity detector is unchanged.

Phase 2: Coordination detection
- Implement trace extraction, similarity graph, and Louvain clustering [4].
- Validate on historical cascades with known coordinated behavior [5].

Phase 3: Dashboard and replay
- Integrate a monitoring view with early-window slider and cascade replay.
- Ensure consistent latency for analyst use.

Phase 4: Multilingual extension
- Add MuRIL or IndicBERT embeddings for Hindi and code-mixed text [11, 12].
- Evaluate on any available Indian-language corpus or a pilot annotation set.

## Risks and open questions
- TGNF naming and versioning: verify if there is a 2022 variant distinct from the 2021 IPM paper [1].
- Coordination ground truth: limited labels for coordinated campaigns may require qualitative evaluation.
- Dataset access constraints: some social data cannot be redistributed; build loaders that respect platform policies [10].
- Multilingual data availability: the Hindi/Hinglish extension depends on dataset access beyond PHEME.

## References
[1] Chenguang Song, Kai Shu, Bin Wu. "Temporally evolving graph neural network for fake news detection." Information Processing and Management, 2021. https://doi.org/10.1016/j.ipm.2021.102712
[2] Sirong Wu, Yuhui Deng, Junjie Liu, Xi Luo, Gengchen Sun. "Rumor detection on social networks based on Temporal Tree Transformer." PLOS ONE, 2025. https://doi.org/10.1371/journal.pone.0320333
[3] Xingyu Peng, Junran Wu, Ruomei Liu, Ke Xu. "Rumor Detection on Social Media with Temporal Propagation Structure Optimization." COLING 2025. https://aclanthology.org/2025.coling-main.261/
[4] Diogo Pacheco, Pik-Mai Hui, Christopher Torres-Lugo, Bao Tran Truong, Alessandro Flammini, Filippo Menczer. "Uncovering Coordinated Networks on Social Media: Methods and Case Studies." ICWSM 2021 (arXiv:2001.05658). https://arxiv.org/abs/2001.05658
[5] Matteo Cinelli, Stefano Cresci, Walter Quattrociocchi, Maurizio Tesconi, Paola Zola. "Coordinated Inauthentic Behavior and Information Spreading on Twitter." Decision Support Systems 2022 (arXiv:2503.15720). https://arxiv.org/abs/2503.15720
[6] Shuzhi Gong, Richard O. Sinnott, Jianzhong Qi, Cecile Paris. "Fake News Detection Through Graph-based Neural Networks: A Survey." arXiv:2307.12639, 2023. https://arxiv.org/abs/2307.12639
[7] Arkaitz Zubiaga, Geraldine Wong Sak Hoi, Maria Liakata, Rob Procter. "PHEME dataset of rumours and non-rumours." Figshare, 2016. https://doi.org/10.6084/m9.figshare.4010619
[8] Arkaitz Zubiaga. "Datasets" (PHEME dataset for Rumour Detection and Veracity Classification description). https://www.zubiaga.org/datasets/
[9] Arkaitz Zubiaga, Maria Liakata, Rob Procter. "Learning Reporting Dynamics during Breaking News for Rumour Detection in Social Media." arXiv:1610.07363, 2016. https://arxiv.org/abs/1610.07363
[10] Kai Shu, Deepak Mahudeswaran, Suhang Wang, Dongwon Lee, Huan Liu. "FakeNewsNet: A Data Repository with News Content, Social Context and Spatialtemporal Information for Studying Fake News on Social Media." arXiv:1809.01286, 2018. https://arxiv.org/abs/1809.01286
[11] Simran Khanuja et al. "MuRIL: Multilingual Representations for Indian Languages." arXiv:2103.10730, 2021. https://arxiv.org/abs/2103.10730
[12] AI4Bharat. "IndicBERT" (model page and pretraining details). https://indicnlp.ai4bharat.org/pages/indic-bert/
