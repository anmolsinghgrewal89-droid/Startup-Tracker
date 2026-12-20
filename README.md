# Startup Tracker

An interactive dashboard for exploring reported startup funding from the public Kaggle **Startups & Funding Dataset (2024–2025)**.

## Live dashboard

**[Open Startup Tracker on Streamlit Community Cloud](https://startup-tracker-anmolsinghgrewal89-droid.streamlit.app/)**

The app is deployed from this repository's `main` branch.

## Features

- **Explore records:** Search by startup name and filter by industry, country, and funding stage. The overview metrics and charts respond to the active filters.
- **Compare funding:** See total reported funding, number of startups, countries, and funding stages. Interactive charts compare reported USD amounts by stage, country, and industry.
- **Review a company:** Open the company profile view for a startup's industry, location, funding stage, reported amount, and listed investors.
- **Manage records:** Add startups or edit existing records in the shared working dataset. The app labels Kaggle records, new records, and edited records separately.
- **Check data quality:** Review missing startup, industry, country, stage, amount, or investor fields, unparseable USD amounts, and exact duplicate records. Quality checks run against the full working dataset and identify rows for review.
- **Export reports:** Download the filtered records as CSV or a multi-sheet Excel summary with key metrics, funding breakdowns, visible records, and full-dataset quality checks. Flagged rows can also be downloaded from the data-quality view.

## Dataset and attribution

- **Source:** [Startups & Funding Dataset (2024–2025) on Kaggle](https://www.kaggle.com/datasets/sufya6/startups-and-funding-dataset-20242025)
- **Author:** Sufyan Anayat
- **Version:** 1
- **Initial records:** 25
- **Fields:** Startup Name, Industry, Country, Funding Stage, Raised Amount (USD), and Investors
- **License:** CC BY-SA 4.0
- **Bundled CSV:** `data/startups_funding_dataset_2024_2025.csv`

Kaggle describes the dataset as covering 2024–2025, but it does not provide a date for each funding record, incubation status, or operating milestones. The dashboard reports the fields supplied by the source and does not infer those details. Blank or unparseable funding amounts are treated as unavailable.

## Record storage

Startup additions and edits are saved in a local SQLite database file. This demo is public, so anyone with the app link can add or edit the shared records. Streamlit Community Cloud's local filesystem is temporary; changes can be lost when the app restarts or redeploys. Use an external hosted database for durable multi-user storage.

## Modeling note

This dashboard currently uses descriptive analysis and interactive charts; it does not make predictions. XGBoost could be added for a defined prediction task, but this source has only 25 records and no outcome or per-record date field. A model trained on it would be prone to overfitting and would not support dependable conclusions. For a useful model, first collect a larger dataset and define an outcome to predict, such as follow-on funding or exit status. XGBoost can produce predictions and feature-importance values; those results can then be visualized with charts.
