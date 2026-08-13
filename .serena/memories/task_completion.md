# Task Completion
- A task is considered complete when tests in the respective directory pass:
  - Root: `python -m unittest discover -s tests -v`
  - Capstone: `cd capstone && python -m pytest tests/ -v`
- Ensure tests validate data shapes (for ML) and feature fallback logic (for Platform).