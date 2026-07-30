.PHONY: setup generate-data quality reports test dbt-parse api app all
setup:
	python -m pip install -r requirements.txt
generate-data:
	python src/generate_data.py
quality:
	python src/data_quality.py
reports:
	python src/reports.py
test:
	python -m compileall src app api
	python -m pytest
dbt-parse:
	dbt parse --project-dir dbt --profiles-dir dbt
api:
	python -m uvicorn api.main:app --reload
app:
	python -m streamlit run app/streamlit_app.py
all:
	python scripts/run_pipeline.py
	python -m compileall src app api
	python -m pytest
