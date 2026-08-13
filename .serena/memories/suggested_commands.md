# Suggested Commands
- Run ML pipeline baseline: `python scripts/train_baseline.py`
- Run Root Tests: `python -m unittest discover -s tests -v`
- Run Platform Tests: `cd capstone && python -m pytest tests/ -v`
- Run Platform Backend: `cd capstone && python run.py --seed-demo`
- Run Platform Dashboard: `cd capstone && streamlit run dashboard/streamlit_app.py`