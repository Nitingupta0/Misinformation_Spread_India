"""Names for where a knowledge-base point came from (the ``dataset`` payload field).

Kept apart from the importers so ``rag.evidence`` can use them without importing the ingester."""

from __future__ import annotations

FAKECOVID_TAG = "fakecovid (CC0-1.0)"
HINDI_TAG = "hindi-fake-news (MIT)"
CURATED_TAG = "curated-by-hand"
FACTCHECK_API_TAG = "google-fact-check-api"

# Historical bulk datasets: their dates are old, and the first importer stamped the import day on rows that had
# none. Curated and API items always carry a real publication date and are often only a day or two old.
HISTORICAL_DATASETS = (FAKECOVID_TAG, HINDI_TAG)
IMPORT_DATASETS = (FAKECOVID_TAG, HINDI_TAG, CURATED_TAG, FACTCHECK_API_TAG)
