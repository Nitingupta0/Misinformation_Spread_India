# Conventions
- ML Pipeline: Object-oriented components, pipeline abstraction (`Pipeline` base class), docstrings for datasets and models. Use scikit-learn style interfaces where applicable.
- Platform: Type hints on all FastAPI endpoints. Separation of concerns (Dashboard has zero business logic). 
- Fallbacks: Ensure graceful degradation (e.g. if Qdrant is down, fall back to heuristic). 
- Languages: India-specific multilingual text processing. RAG confidence is multiplied by language coverage (strong/partial/weak/none).