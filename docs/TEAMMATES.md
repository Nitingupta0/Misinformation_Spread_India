# Team Task Assignments

> **Historical task sheet (June 2026):** Current implementation status is in `docs/progress.md`. The supported frontend is the API-served vanilla `web/` implementation; the classifier training path now exists but still needs the labelled dataset/artifact.

## Project: India Fake News Detection Platform
**Deadline:** End of July 2026
**Eval:** Report + Presentation + Live Demo + Viva

---

## Current State (as of June 22, 2026)

- Phases 1–4 complete (config, NLP, RAG, DB, API, dashboard, 71 tests passing; superseded — current: 473)
- Qdrant running with **~22,962 fact-check vectors** as of 2026-10-16 (originally "1,600+"; backfill ongoing → targeting 30K+)
- FastAPI backend with `/v1/check` (live claim verification) and `/v1/stories/top`
- Streamlit dashboard with evaluator mode
- **No trained ML classifier yet** — content scoring falls back to weak heuristic when RAG has no match

---

## TASK 1: Dataset Collection & Preparation (2 teammates)

### Goal
Download, clean, and prepare labeled fake news datasets for:
1. **Training a classifier** (replaces weak caps/exclamation heuristic)
2. **Expanding the RAG knowledge base** (embed samples into Qdrant)

### Datasets to Get

| Dataset | Source | Language | Size | Labels | Priority |
|---------|--------|----------|------|--------|----------|
| GonzaloA/fake_news | [HuggingFace](https://huggingface.co/datasets/GonzaloA/fake_news) | English | ~45K | true/false | HIGH |
| BharatFakeNewsKosh | [Kaggle](https://www.kaggle.com/datasets/man2191989/bharatfakenewskosh) | Hindi + English | varies | fake/real | HIGH |
| Hindi Fake News Challenge | [Kaggle](https://www.kaggle.com/competitions/hindi-fake-news-detection-challenge/data) | Hindi | ~8K+ | fake/not-fake | HIGH |
| fake_news_english | [HuggingFace](https://huggingface.co/datasets/community-datasets/fake_news_english) | English | varies | 0/1 | MEDIUM |
| Indian Fake News | [Kaggle](https://www.kaggle.com/datasets/imbikramsaha/fake-real-news) | English (India) | varies | fake/real | MEDIUM |
| Fake News Classification | [Kaggle](https://www.kaggle.com/datasets/saurabhshahane/fake-news-classification) | English | varies | labeled | LOW |

### Output Format

Save all datasets as CSV files in `data/datasets/` with this unified schema:

```csv
text,label,language,source_dataset
"Full article or claim text here",fake,en,gonzalo_fake_news
"Hindi claim text here",real,hi,bharat_kosh
```

**Labels must be normalized to:** `fake` or `real` (binary)
**Language codes:** `en`, `hi`, `bn`, `ta`, `te`, `mr`, `gu`, `pa`

Create one combined file: `data/datasets/combined_train.csv`

### Steps
1. Download each dataset
2. Map original labels → `fake`/`real` (drop ambiguous rows if needed)
3. Detect language if not provided (use `nlp/language_detector.py`)
4. Deduplicate across datasets (same text = drop duplicate)
5. Save to `data/datasets/combined_train.csv`
6. Push to repo

### What NOT to do
- Don't change any existing code
- Don't install new dependencies without discussing
- Don't train models — that's Task 2

---

## TASK 2: Classifier Training (after Task 1 is done)

### Goal
Train a lightweight classifier that replaces the caps/exclamation heuristic in `models/detector.py`.

### Approach: Linear Probe on Frozen Embeddings

**Why not fine-tune MuRIL?** No GPU, 16GB RAM laptop. Fine-tuning would take 12+ hours and likely crash.

**Instead:**
1. Load `combined_train.csv` from Task 1
2. Embed all texts using the SAME model already in the project: `paraphrase-multilingual-MiniLM-L12-v2` (384-dim)
3. Train `sklearn.linear_model.LogisticRegression` on the embeddings
4. Save model to `models/trained/content_classifier.joblib`

### Script location
Create: `models/train_classifier.py`

```python
# Pseudocode — adapt as needed
import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import joblib

# Load data
df = pd.read_csv("data/datasets/combined_train.csv")
texts = df["text"].tolist()
labels = (df["label"] == "fake").astype(int).tolist()  # 1=fake, 0=real

# Embed (this takes ~20 min for 50K samples on CPU)
model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
vectors = model.encode(texts, show_progress_bar=True, batch_size=64)

# Train/test split
X_train, X_test, y_train, y_test = train_test_split(vectors, labels, test_size=0.2, random_state=42)

# Train
clf = LogisticRegression(max_iter=1000, C=1.0)
clf.fit(X_train, y_train)

# Evaluate
print(classification_report(y_test, clf.predict(X_test)))

# Save
joblib.dump(clf, "models/trained/content_classifier.joblib")
```

### Integration Point
The classifier replaces the heuristic in `models/detector.py` → `ContentScorer.score()`.
When RAG returns None and no Tier 0 item exists, instead of:
```python
caps_ratio = sum(1 for c in text if c.isupper()) / max(len(text), 1)
score = min(caps_ratio * 2 + exclamation_count * 0.05, 1.0)
```
It should:
```python
vector = embed_single(text)  # already available
score = classifier.predict_proba([vector])[0][1]  # probability of fake
```

**Don't touch the frozen score weights** (0.35/0.20/0.30/0.15).

### Bonus: Upsert into Qdrant
After training, also embed the dataset samples and upsert into Qdrant to expand RAG coverage.
Use `rag/ingester.py`'s `upsert_items()` function as reference.

---

## TASK 3: Backfill + RAG Expansion (Nitin — already running)

- Full historical backfill running: `python -m rag.backfill`
- Targeting 30K+ fact-check articles from AltNews, Factly, Newschecker, BOOM, Vishvas
- Checkpointed — can be stopped/resumed safely
- Logs: `logs/backfill_full.log`

---

## How to Run the Project

```bash
# 1. Clone
git clone https://github.com/Nitingupta0/Misinformation_Spread_India.git
cd Misinformation_Spread_India

# 2. Install dependencies
pip install -r requirements.txt

# 3. Copy env file
copy .env.example .env
# Edit .env: set API_MASTER_KEY=your-key

# 4. Start Qdrant (Docker required)
docker run -d --name qdrant -p 6333:6333 qdrant/qdrant

# 5. Run platform with demo data
python run.py --seed-demo

# 6. Open the monitoring dashboard in a browser
# http://localhost:8000/monitoring
```

---

## Architecture Quick Reference

```
User claim → POST /v1/check
  → pipeline.process_item()
    → annotate_language()        (nlp/language_detector.py)
    → FakeNewsDetector.detect()  (models/detector.py)
      → ContentScorer            ← RAG primary, classifier fallback, heuristic last resort
      → TemporalScorer           ← burst detection
      → SourceScorer             ← credibility weighting
      → CrossSourceScorer        ← tier disagreement
    → Score fusion (frozen weights: 0.35/0.20/0.30/0.15)
    → Tier 0 hard overrides
    → Source gate (high-risk topics)
    → PublicVerdict serializer (strips internals)
  → JSON response
```

## Rules — Don't Break These
1. **Score weights are frozen** (0.35/0.20/0.30/0.15) — don't change without team approval
2. **Tier 0 overrides** — AltNews/BOOM/Factly/Vishvas hard-override scores
3. **PIB Fact Check ≠ Tier 0** — government-run, signal only
4. **Weak-language honesty** — ta/mr/gu/pa must show coverage warnings
5. **`shared_store` singleton** — pipeline.py and api/main.py MUST share the same instance
