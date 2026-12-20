# Startup Tracker

A Streamlit dashboard for exploring the public Kaggle dataset **Startups & Funding Dataset (2024–2025)** by Sufyan Anayat. The app uses the dataset's original 25 records.

## Run it

```powershell
cd outputs/startup-tracker
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

## Dashboard

- Filter by startup, industry, country and funding stage
- Compare reported funding by stage, country and industry
- Open a company profile to see its stage, industry, country, amount and listed investors
- Review completeness and duplicate checks, and download any flagged rows

## Dataset and attribution

- **Source:** [Startups & Funding Dataset (2024–2025) on Kaggle](https://www.kaggle.com/datasets/sufya6/startups-and-funding-dataset-20242025)
- **Author:** Sufyan Anayat
- **Version:** 1
- **Rows:** 25
- **Columns:** Startup Name, Industry, Country, Funding Stage, Raised Amount (USD), Investors
- **License:** CC BY-SA 4.0
- **Included file:** `data/startups_funding_dataset_2024_2025.csv`, bundled from Kaggle's public dataset download

Kaggle describes the data as covering 2024–2025. It has no date for each funding record and no incubation status or operating milestone fields, so the dashboard does not show dated trends or infer those details. Amounts are treated as unavailable when blank or not parseable as USD.
