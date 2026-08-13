# Tech Stack
- ML Pipeline (root): PyTorch, PyTorch Geometric (PyG), scikit-learn, NetworkX, feedparser.
- Platform Backend (`capstone/`): FastAPI, PostgreSQL (asyncpg), Redis, Qdrant (for RAG vector search), Groq API, aiohttp.
- Platform Frontend (`capstone/dashboard/`): Streamlit, Plotly.
- Language: Python (typically tested with `pytest`, managed by `uv` or `pip`).