from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import EMBEDDING_MODEL
DEFAULT_INPUT = PROJECT_ROOT / "data" / "datasets" / "combined_train.csv"
DEFAULT_OUTPUT = PROJECT_ROOT / "models" / "trained" / "content_classifier.joblib"


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train the multilingual content classifier.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--model-name", default=EMBEDDING_MODEL)
    return parser.parse_args()


def _load_dataset(path: Path) -> tuple[list[str], list[str]]:
    if not path.is_file():
        raise FileNotFoundError(f"Training dataset not found: {path}")

    texts: list[str] = []
    labels: list[str] = []
    aliases = {
        "fake": "fake",
        "false": "fake",
        "misleading": "fake",
        "real": "real",
        "true": "real",
        "verified": "real",
    }
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"text", "label"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError("Dataset must contain text and label columns")
        for row in reader:
            text = (row.get("text") or "").strip()
            label = aliases.get((row.get("label") or "").strip().lower())
            if not text or label is None:
                continue
            texts.append(text)
            labels.append(label)

    if not texts:
        raise ValueError("Dataset contains no valid labelled rows")
    if len(set(labels)) < 2:
        raise ValueError("Dataset must contain both fake and real labels")
    return texts, labels


def train(input_path: Path, output_path: Path, model_name: str) -> Path:
    import joblib
    from sentence_transformers import SentenceTransformer
    from sklearn.linear_model import LogisticRegression

    texts, labels = _load_dataset(input_path)
    encoder = SentenceTransformer(model_name)
    embeddings = encoder.encode(
        texts,
        batch_size=32,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True,
    )
    classifier = LogisticRegression(
        class_weight="balanced",
        max_iter=1000,
        random_state=42,
    )
    classifier.fit(embeddings, labels)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "schema_version": 1,
            "classifier": classifier,
            "model_name": model_name,
            "fake_label": "fake",
        },
        output_path,
    )
    print(f"Trained content classifier on {len(texts)} rows -> {output_path}")
    return output_path


def main() -> None:
    args = _parse_args()
    train(args.input, args.output, args.model_name)


if __name__ == "__main__":
    main()
