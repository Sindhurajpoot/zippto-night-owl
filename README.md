# Zippto Night Owl
Late-night orders lose money (Rs -21.52 per order since launch). See report.pdf.

    pip install -r requirements.txt -r requirements-analysis.txt
    python run.py          # cleaning + 12 questions (sql/*.sql, DuckDB) -> answers.txt
    python experiment.py   # experiment, economics, bonus
    python report.py       # report.pdf
    streamlit run app.py   # dashboard
