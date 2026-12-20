from __future__ import annotations

from datetime import datetime, timezone
from html import escape
from io import BytesIO
from pathlib import Path
import sqlite3

import pandas as pd
import plotly.express as px
import streamlit as st
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


APP_DIR = Path(__file__).resolve().parent
DATA_FILE = APP_DIR / "data" / "startups_funding_dataset_2024_2025.csv"
DB_FILE = APP_DIR / "data" / "startup_tracker.sqlite3"
KAGGLE_URL = "https://www.kaggle.com/datasets/sufya6/startups-and-funding-dataset-20242025"

NAME = "Startup Name"
INDUSTRY = "Industry"
COUNTRY = "Country"
STAGE = "Funding Stage"
AMOUNT = "Raised Amount (USD)"
INVESTORS = "Investors"
SOURCE_COLUMNS = [NAME, INDUSTRY, COUNTRY, STAGE, AMOUNT, INVESTORS]
MISSING_TOKENS = {"", "nan", "n/a", "na", "none", "null", "unknown", "undisclosed"}

st.set_page_config(
    page_title="Startup tracker | Global funding 2024–25",
    page_icon="◉",
    layout="wide",
    initial_sidebar_state="expanded",
)


def add_styles() -> None:
    st.markdown(
        """
        <style>
        :root { --ink:#17343a; --muted:#6b7d80; --line:#e4ece9; --paper:#f7faf8; --green:#147b68; --green-soft:#e6f4ef; }
        .stApp { background:var(--paper); color:var(--ink); }
        .block-container { padding-top:2rem; padding-bottom:3.5rem; max-width:1440px; }
        section[data-testid="stSidebar"] { background:#eef4f1; border-right:1px solid var(--line); }
        section[data-testid="stSidebar"] .block-container { padding-top:1.6rem; }
        h1,h2,h3 { color:var(--ink); letter-spacing:-.035em; }
        h1 { font-weight:720; }
        div[data-testid="stMetric"] { background:#fff; border:1px solid var(--line); border-radius:15px; padding:17px 19px; min-height:110px; box-shadow:0 2px 10px rgba(23,52,58,.025); }
        div[data-testid="stMetricLabel"] { color:var(--muted); font-size:.8rem; font-weight:650; white-space:normal; }
        div[data-testid="stMetricValue"] { color:var(--ink); font-size:clamp(1.15rem,1.8vw,1.65rem); font-weight:720; }
        .hero { display:flex; justify-content:space-between; align-items:center; gap:24px; padding:25px 28px; margin:0 0 22px; border-radius:20px; background:linear-gradient(112deg,#143a40 0%,#1c5655 100%); color:#fff; box-shadow:0 12px 32px rgba(21,69,68,.12); }
        .hero h1 { color:#fff; font-size:clamp(2rem,4vw,2.75rem); margin:0; line-height:1.08; }
        .hero p { color:#d4e7e2; margin:9px 0 0; font-size:.98rem; }
        .eyebrow { color:#a6d8c8; text-transform:uppercase; font-size:.72rem; font-weight:760; letter-spacing:.16em; margin-bottom:8px; }
        .hero-badge { min-width:180px; padding:12px 15px; border:1px solid rgba(255,255,255,.2); background:rgba(255,255,255,.08); border-radius:13px; color:#e5f3ef; font-size:.81rem; line-height:1.45; }
        .hero-badge strong { color:#fff; display:block; font-size:.9rem; margin-bottom:2px; }
        .section-heading { font-size:1.18rem; font-weight:720; margin:.25rem 0 .18rem; color:var(--ink); }
        .section-sub { color:var(--muted); font-size:.86rem; margin:0 0 12px; }
        .source-note { background:#fff; border:1px solid var(--line); border-radius:13px; padding:14px 16px; color:var(--muted); font-size:.85rem; }
        .source-note strong { color:var(--ink); }
        .quality-card { border:1px solid var(--line); border-radius:13px; background:#fff; padding:13px 15px; margin-bottom:9px; }
        .quality-card .q-title { color:var(--ink); font-weight:680; }
        .quality-card .q-detail { color:var(--muted); font-size:.83rem; margin-top:3px; }
        .stCaption { color:var(--muted); }
        @media(max-width:680px) { .hero { align-items:flex-start; flex-direction:column; } .hero-badge { min-width:0; } }
        </style>
        """,
        unsafe_allow_html=True,
    )


def clean_text(values: pd.Series) -> pd.Series:
    cleaned = values.astype("string").str.strip().str.strip('"')
    return cleaned.mask(cleaned.str.casefold().isin(MISSING_TOKENS))


@st.cache_data(show_spinner=False)
def read_seed(path: str) -> pd.DataFrame:
    return pd.read_csv(path, dtype="string", keep_default_na=False, encoding="utf-8-sig")


def prepare_records(frame: pd.DataFrame) -> pd.DataFrame:
    absent = [column for column in SOURCE_COLUMNS if column not in frame.columns]
    if absent:
        raise ValueError(f"Kaggle CSV is missing expected columns: {', '.join(absent)}")

    frame = frame.copy()
    if "_record_id" not in frame.columns:
        frame["_record_id"] = range(1, len(frame) + 1)
    if "Record source" not in frame.columns:
        frame["Record source"] = "Kaggle"
    frame["_row_number"] = range(1, len(frame) + 1)
    frame["_name"] = clean_text(frame[NAME])
    frame["_industry"] = clean_text(frame[INDUSTRY])
    frame["_country"] = clean_text(frame[COUNTRY])
    frame["_stage"] = clean_text(frame[STAGE])
    frame["_investors"] = clean_text(frame[INVESTORS])

    amount_text = frame[AMOUNT].astype("string").str.strip()
    amount_text = amount_text.str.replace(",", "", regex=False).str.replace("$", "", regex=False)
    amount_text = amount_text.str.replace(r"\s+", "", regex=True)
    frame["_amount_usd"] = pd.to_numeric(amount_text, errors="coerce")
    return frame


def initialize_database(db_path: Path, seed_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    seed = read_seed(str(seed_path))
    with sqlite3.connect(db_path, timeout=30) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS startups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                origin TEXT NOT NULL,
                startup_name TEXT,
                industry TEXT,
                country TEXT,
                funding_stage TEXT,
                raised_amount_usd TEXT,
                investors TEXT
            )
            """
        )
        count = connection.execute("SELECT COUNT(*) FROM startups").fetchone()[0]
        if count == 0:
            rows = [
                ("Kaggle", *(None if pd.isna(value) else str(value) for value in row))
                for row in seed[SOURCE_COLUMNS].itertuples(index=False, name=None)
            ]
            connection.executemany(
                """
                INSERT INTO startups
                    (origin, startup_name, industry, country, funding_stage, raised_amount_usd, investors)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )


def load_records(db_path: Path, seed_path: Path) -> pd.DataFrame:
    initialize_database(db_path, seed_path)
    with sqlite3.connect(db_path, timeout=30) as connection:
        frame = pd.read_sql_query(
            """
            SELECT
                id AS _record_id,
                origin AS "Record source",
                startup_name AS "Startup Name",
                industry AS "Industry",
                country AS "Country",
                funding_stage AS "Funding Stage",
                raised_amount_usd AS "Raised Amount (USD)",
                investors AS "Investors"
            FROM startups
            ORDER BY id
            """,
            connection,
        )
    return prepare_records(frame)


def add_record(values: tuple[str | None, ...]) -> None:
    with sqlite3.connect(DB_FILE, timeout=30) as connection:
        connection.execute(
            """
            INSERT INTO startups
                (origin, startup_name, industry, country, funding_stage, raised_amount_usd, investors)
            VALUES ('User added', ?, ?, ?, ?, ?, ?)
            """,
            values,
        )


def update_record(record_id: int, values: tuple[str | None, ...]) -> None:
    with sqlite3.connect(DB_FILE, timeout=30) as connection:
        connection.execute(
            """
            UPDATE startups
            SET origin = 'User edited',
                startup_name = ?,
                industry = ?,
                country = ?,
                funding_stage = ?,
                raised_amount_usd = ?,
                investors = ?
            WHERE id = ?
            """,
            (*values, record_id),
        )


def optional_text(value: str) -> str | None:
    cleaned = value.strip()
    return cleaned or None


def display_text(value: object) -> str:
    return "" if pd.isna(value) else str(value)


def money(value: float | int | None) -> str:
    if value is None or pd.isna(value):
        return "—"
    amount = float(value)
    if abs(amount) >= 1_000_000_000:
        return f"${amount / 1_000_000_000:,.2f}B"
    if abs(amount) >= 1_000_000:
        return f"${amount / 1_000_000:,.1f}M"
    if abs(amount) >= 1_000:
        return f"${amount / 1_000:,.0f}K"
    return f"${amount:,.0f}"


def chart_style(fig, height: int = 340):
    fig.update_layout(
        height=height,
        margin=dict(l=6, r=12, t=10, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Segoe UI, Arial, sans-serif", color="#607477", size=12),
        showlegend=False,
        hoverlabel=dict(bgcolor="#17343a", font_color="#ffffff"),
    )
    fig.update_xaxes(showgrid=True, gridcolor="#edf2f0", zeroline=False, linecolor="#e4ece9")
    fig.update_yaxes(showgrid=False, zeroline=False, linecolor="rgba(0,0,0,0)")
    return fig


def get_filtered(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str | None]]:
    st.sidebar.markdown("### Explore the records")
    st.sidebar.caption(f"The working set has {len(frame):,} startup records and no per-round dates.")
    query = st.sidebar.text_input("Startup name", placeholder="Search a company")

    industries = sorted(frame["_industry"].dropna().unique().tolist())
    countries = sorted(frame["_country"].dropna().unique().tolist())
    stages = sorted(frame["_stage"].dropna().unique().tolist())
    industry = st.sidebar.selectbox("Industry", ["All industries", *industries])
    country = st.sidebar.selectbox("Country", ["All countries", *countries])
    stage = st.sidebar.selectbox("Funding stage", ["All stages", *stages])

    filtered = frame.copy()
    if query.strip():
        filtered = filtered[filtered["_name"].str.contains(query.strip(), case=False, na=False, regex=False)]
    if industry != "All industries":
        filtered = filtered[filtered["_industry"] == industry]
    if country != "All countries":
        filtered = filtered[filtered["_country"] == country]
    if stage != "All stages":
        filtered = filtered[filtered["_stage"] == stage]

    return filtered, {
        "startup": query.strip() or None,
        "industry": None if industry == "All industries" else industry,
        "country": None if country == "All countries" else country,
        "stage": None if stage == "All stages" else stage,
    }


def funding_breakdown(frame: pd.DataFrame, field: str) -> pd.DataFrame:
    label = {
        "_stage": "Funding stage",
        "_country": "Country",
        "_industry": "Industry",
    }[field]
    if frame.empty:
        return pd.DataFrame(columns=[label, "Record count", "Startup count", "Reported amount (USD)"])
    grouped = frame.dropna(subset=[field]).groupby(field).agg(
        record_count=("_record_id", "count"),
        startup_count=("_name", "nunique"),
        reported_amount_usd=("_amount_usd", lambda amounts: amounts.sum(min_count=1)),
    ).reset_index()
    return grouped.rename(
        columns={
            field: label,
            "record_count": "Record count",
            "startup_count": "Startup count",
            "reported_amount_usd": "Reported amount (USD)",
        }
    ).sort_values("Reported amount (USD)", ascending=False, na_position="last")


def quality_summary(source: pd.DataFrame) -> pd.DataFrame:
    duplicate_mask = source.duplicated(subset=SOURCE_COLUMNS, keep=False)
    checks = [
        ("Startup name", int(source["_name"].isna().sum()), "Required company identifier"),
        ("Industry", int(source["_industry"].isna().sum()), "Blank or unavailable source value"),
        ("Country", int(source["_country"].isna().sum()), "Blank or unavailable source value"),
        ("Funding stage", int(source["_stage"].isna().sum()), "Blank or unavailable source value"),
        ("Raised amount", int(source["_amount_usd"].isna().sum()), "Blank, unavailable or unparseable USD amount"),
        ("Investor information", int(source["_investors"].isna().sum()), "Blank or unavailable source value"),
        ("Exact duplicate records", int(duplicate_mask.sum()), "Rows repeated across all source fields"),
    ]
    return pd.DataFrame(checks, columns=["Check", "Issue count", "Details"])


def build_summary_report(
    frame: pd.DataFrame,
    full_source: pd.DataFrame,
    active_filters: dict[str, str | None],
) -> bytes:
    total = frame["_amount_usd"].sum(min_count=1)
    filter_text = "; ".join(f"{label}: {value}" for label, value in active_filters.items() if value) or "None"
    summary = pd.DataFrame(
        [
            ("Generated (UTC)", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")),
            ("Report scope", "Records matching the selected filters"),
            ("Active filters", filter_text),
            ("Startup records", len(frame)),
            ("Unique startups", frame["_name"].nunique()),
            ("Countries", frame["_country"].nunique()),
            ("Funding stages", frame["_stage"].nunique()),
            ("Records with parseable USD amounts", int(frame["_amount_usd"].notna().sum())),
            ("Reported funding total (USD)", None if pd.isna(total) else float(total)),
        ],
        columns=["Metric", "Value"],
    )
    records = frame[[*SOURCE_COLUMNS, "Record source"]].copy()
    records["Parsed amount (USD)"] = frame["_amount_usd"]
    sheets = {
        "Summary": summary,
        "Funding by stage": funding_breakdown(frame, "_stage"),
        "Funding by country": funding_breakdown(frame, "_country"),
        "Funding by industry": funding_breakdown(frame, "_industry"),
        "Records": records,
        "Data quality": quality_summary(full_source),
    }

    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        for sheet_name, data in sheets.items():
            data.to_excel(writer, sheet_name=sheet_name, index=False)
        for worksheet in writer.book.worksheets:
            worksheet.freeze_panes = "A2"
            worksheet.auto_filter.ref = worksheet.dimensions
            for cell in worksheet[1]:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill(fill_type="solid", fgColor="143A40")
            for column in worksheet.columns:
                width = min(52, max(12, max(len(str(cell.value or "")) for cell in column) + 2))
                worksheet.column_dimensions[get_column_letter(column[0].column)].width = width
    return buffer.getvalue()


def show_overview(
    frame: pd.DataFrame,
    full_source: pd.DataFrame,
    active_filters: dict[str, str | None],
) -> None:
    total = frame["_amount_usd"].sum(min_count=1)
    startups = frame["_name"].nunique()
    countries = frame["_country"].nunique()
    stages = frame["_stage"].nunique()
    disclosed = int(frame["_amount_usd"].notna().sum())

    first_row = st.columns(2)
    second_row = st.columns(2)
    first_row[0].metric("Reported funding", money(total), help="Sum of amounts parsed from the source's USD field.")
    first_row[1].metric("Startups", f"{startups:,}")
    second_row[0].metric("Countries", f"{countries:,}")
    second_row[1].metric("Funding stages", f"{stages:,}")
    st.caption(f"{disclosed:,} of {len(frame):,} visible records have a parseable USD amount.")
    report = build_summary_report(frame, full_source, active_filters)
    st.download_button(
        "Download summary report (Excel)",
        report,
        file_name="startup_tracker_summary.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        help="Includes summary metrics, funding breakdowns, visible records, and full-dataset quality checks.",
    )

    left, right = st.columns(2)
    with left:
        st.markdown('<div class="section-heading">Funding by stage</div>', unsafe_allow_html=True)
        st.markdown('<div class="section-sub">Reported amount in USD, grouped by the source stage label</div>', unsafe_allow_html=True)
        by_stage = frame.dropna(subset=["_stage"]).groupby("_stage", as_index=False)["_amount_usd"].sum(min_count=1)
        by_stage = by_stage.dropna(subset=["_amount_usd"]).sort_values("_amount_usd")
        if by_stage.empty:
            st.info("No funding amounts match these filters.")
        else:
            fig = px.bar(by_stage, x="_amount_usd", y="_stage", orientation="h", color_discrete_sequence=["#218b75"])
            fig.update_traces(marker_line_width=0, hovertemplate="%{y}<br>$%{x:,.0f}<extra></extra>")
            fig.update_xaxes(title=None, tickprefix="$", tickformat="~s")
            fig.update_yaxes(title=None)
            st.plotly_chart(chart_style(fig, max(310, 34 * len(by_stage))), width="stretch", config={"displayModeBar": False})

    with right:
        st.markdown('<div class="section-heading">Funding by country</div>', unsafe_allow_html=True)
        st.markdown('<div class="section-sub">Countries represented in the source records</div>', unsafe_allow_html=True)
        by_country = frame.dropna(subset=["_country"]).groupby("_country", as_index=False)["_amount_usd"].sum(min_count=1)
        by_country = by_country.dropna(subset=["_amount_usd"]).nlargest(10, "_amount_usd").sort_values("_amount_usd")
        if by_country.empty:
            st.info("No country funding amounts match these filters.")
        else:
            fig = px.bar(by_country, x="_amount_usd", y="_country", orientation="h", color_discrete_sequence=["#d4a14c"])
            fig.update_traces(marker_line_width=0, hovertemplate="%{y}<br>$%{x:,.0f}<extra></extra>")
            fig.update_xaxes(title=None, tickprefix="$", tickformat="~s")
            fig.update_yaxes(title=None)
            st.plotly_chart(chart_style(fig, max(310, 34 * len(by_country))), width="stretch", config={"displayModeBar": False})

    st.markdown('<div class="section-heading">Industries by reported funding</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Top industries by total disclosed USD amount</div>', unsafe_allow_html=True)
    by_industry = frame.dropna(subset=["_industry"]).groupby("_industry", as_index=False)["_amount_usd"].sum(min_count=1)
    by_industry = by_industry.dropna(subset=["_amount_usd"]).nlargest(10, "_amount_usd").sort_values("_amount_usd")
    if by_industry.empty:
        st.info("No industry funding amounts match these filters.")
    else:
        fig = px.bar(by_industry, x="_amount_usd", y="_industry", orientation="h", color_discrete_sequence=["#397f89"])
        fig.update_traces(marker_line_width=0, hovertemplate="%{y}<br>$%{x:,.0f}<extra></extra>")
        fig.update_xaxes(title=None, tickprefix="$", tickformat="~s")
        fig.update_yaxes(title=None)
        st.plotly_chart(chart_style(fig, max(340, 34 * len(by_industry))), width="stretch", config={"displayModeBar": False})

    st.markdown('<div class="section-heading">Startup funding records</div>', unsafe_allow_html=True)
    view = frame.copy().sort_values("_amount_usd", ascending=False, na_position="last")
    view["Reported amount (USD)"] = view["_amount_usd"].map(lambda value: f"${value:,.0f}" if pd.notna(value) else "Unavailable")
    st.dataframe(
        view[[NAME, INDUSTRY, COUNTRY, STAGE, "Reported amount (USD)", INVESTORS, "Record source"]],
        hide_index=True,
        width="stretch",
        height=440,
    )
    export = view[[*SOURCE_COLUMNS, "Record source"]].to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "Download visible records (CSV)",
        export,
        "startup_tracker_visible_records.csv",
        "text/csv",
    )


def show_company_profile(frame: pd.DataFrame) -> None:
    record_ids = sorted(int(value) for value in frame["_record_id"].dropna().unique().tolist())
    if not record_ids:
        st.info("No startup names match these filters.")
        return
    rows_by_id = {int(row["_record_id"]): row for _, row in frame.iterrows()}
    selected_id = st.selectbox(
        "Choose a startup",
        record_ids,
        format_func=lambda record_id: f"{display_text(rows_by_id[record_id]['_name']) or 'Unnamed startup'} · record {record_id}",
        label_visibility="collapsed",
    )
    row = rows_by_id[selected_id]
    selected = display_text(row["_name"]) or "Unnamed startup"
    st.markdown(f"<div class='section-heading' style='font-size:1.55rem'>{escape(selected)}</div>", unsafe_allow_html=True)
    a, b = st.columns(2)
    c, d = st.columns(2)
    a.metric("Funding stage", str(row["_stage"]) if pd.notna(row["_stage"]) else "Not provided")
    b.metric("Industry", str(row["_industry"]) if pd.notna(row["_industry"]) else "Not provided")
    c.metric("Country", str(row["_country"]) if pd.notna(row["_country"]) else "Not provided")
    d.metric("Reported funding", money(row["_amount_usd"]))

    st.caption(f"Record source: {display_text(row['Record source'])}")
    st.markdown("#### Investors listed")
    investor_value = row["_investors"]
    if pd.isna(investor_value):
        st.caption("Investor information was not provided.")
    else:
        investors = [value.strip() for value in str(investor_value).split(",") if value.strip()]
        st.write(" · ".join(investors))
    st.caption("The source has no per-round dates, so it cannot provide a dated funding timeline.")


def show_manage_records(source: pd.DataFrame) -> None:
    st.markdown('<div class="section-heading">Manage startup records</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-sub">Add a new startup or update an existing record. Changes are shared with everyone using this app.</div>',
        unsafe_allow_html=True,
    )
    st.info(
        "Records are saved in a local SQLite file. Streamlit Community Cloud storage is temporary, so edits may be lost after an app restart or redeploy. "
        "For durable shared data, connect a hosted database."
    )
    add_tab, edit_tab = st.tabs(["Add startup", "Edit startup"])

    with add_tab:
        with st.form("add_startup_form", clear_on_submit=True):
            startup_name = st.text_input(NAME, placeholder="Company name")
            industry = st.text_input(INDUSTRY, placeholder="Industry")
            country = st.text_input(COUNTRY, placeholder="Country")
            funding_stage = st.text_input(STAGE, placeholder="Funding stage")
            amount = st.text_input(AMOUNT, placeholder="e.g. 25000000", help="Optional. Commas and a leading dollar sign are accepted.")
            investors = st.text_input(INVESTORS, placeholder="Investor names")
            submitted = st.form_submit_button("Add startup")
        if submitted:
            if not startup_name.strip():
                st.error("Enter a startup name before saving.")
            else:
                add_record(tuple(optional_text(value) for value in (startup_name, industry, country, funding_stage, amount, investors)))
                st.success("Startup added to the working dataset.")
                st.rerun()

    with edit_tab:
        if source.empty:
            st.info("There are no records to edit.")
            return
        record_ids = sorted(int(value) for value in source["_record_id"].dropna().unique().tolist())
        rows_by_id = {int(row["_record_id"]): row for _, row in source.iterrows()}
        selected_id = st.selectbox(
            "Choose a startup to edit",
            record_ids,
            format_func=lambda record_id: f"{display_text(rows_by_id[record_id]['_name']) or 'Unnamed startup'} · record {record_id}",
        )
        row = rows_by_id[selected_id]
        with st.form(f"edit_startup_{selected_id}"):
            startup_name = st.text_input(NAME, value=display_text(row[NAME]), key=f"edit_name_{selected_id}")
            industry = st.text_input(INDUSTRY, value=display_text(row[INDUSTRY]), key=f"edit_industry_{selected_id}")
            country = st.text_input(COUNTRY, value=display_text(row[COUNTRY]), key=f"edit_country_{selected_id}")
            funding_stage = st.text_input(STAGE, value=display_text(row[STAGE]), key=f"edit_stage_{selected_id}")
            amount = st.text_input(
                AMOUNT,
                value=display_text(row[AMOUNT]),
                key=f"edit_amount_{selected_id}",
                help="Optional. Commas and a leading dollar sign are accepted.",
            )
            investors = st.text_input(INVESTORS, value=display_text(row[INVESTORS]), key=f"edit_investors_{selected_id}")
            submitted = st.form_submit_button("Save changes")
        if submitted:
            if not startup_name.strip():
                st.error("Enter a startup name before saving.")
            else:
                update_record(
                    selected_id,
                    tuple(optional_text(value) for value in (startup_name, industry, country, funding_stage, amount, investors)),
                )
                st.success("Startup changes saved.")
                st.rerun()


def build_review_rows(source: pd.DataFrame) -> pd.DataFrame:
    duplicate_mask = source.duplicated(subset=SOURCE_COLUMNS, keep=False)
    issue_mask = (
        source["_name"].isna()
        | source["_industry"].isna()
        | source["_country"].isna()
        | source["_stage"].isna()
        | source["_amount_usd"].isna()
        | source["_investors"].isna()
        | duplicate_mask
    )
    review = source.loc[issue_mask].copy()
    if review.empty:
        review["Quality flags"] = pd.Series(index=review.index, dtype="string")
        return review
    review["Quality flags"] = review.apply(
        lambda row: "; ".join(
            flag
            for flag, flagged in [
                ("Startup name missing", pd.isna(row["_name"])),
                ("Industry missing", pd.isna(row["_industry"])),
                ("Country missing", pd.isna(row["_country"])),
                ("Funding stage missing", pd.isna(row["_stage"])),
                ("Amount unavailable or unparseable", pd.isna(row["_amount_usd"])),
                ("Investor information missing", pd.isna(row["_investors"])),
                ("Exact duplicate row", bool(duplicate_mask.loc[row.name])),
            ]
            if flagged
        ),
        axis=1,
    )
    return review


def show_data_quality(source: pd.DataFrame) -> None:
    duplicate_mask = source.duplicated(subset=SOURCE_COLUMNS, keep=False)
    checks = [
        ("Startup name", int(source["_name"].isna().sum()), "Required company identifier"),
        ("Industry", int(source["_industry"].isna().sum()), "Blank or unavailable source value"),
        ("Country", int(source["_country"].isna().sum()), "Blank or unavailable source value"),
        ("Funding stage", int(source["_stage"].isna().sum()), "Blank or unavailable source value"),
        ("Raised amount", int(source["_amount_usd"].isna().sum()), "Blank, unavailable or unparseable USD amount"),
        ("Investor information", int(source["_investors"].isna().sum()), "Blank or unavailable source value"),
        ("Exact duplicate records", int(duplicate_mask.sum()), "Rows repeated across all source fields"),
    ]
    st.markdown('<div class="section-heading">Data quality checks</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Checks run against every working record, including user additions and edits.</div>', unsafe_allow_html=True)
    st.info("The original Kaggle dataset provides company, funding stage, amount, country, industry and investors. It contains no per-round dates, incubation status or operating milestones.", icon="ℹ️")

    left, right = st.columns(2)
    for index, (label, count, detail) in enumerate(checks):
        container = left if index % 2 == 0 else right
        status = "✓ Clear" if count == 0 else "! Review"
        color = "#147b68" if count == 0 else "#9a671b"
        container.markdown(
            f"<div class='quality-card'><div style='display:flex;justify-content:space-between;gap:12px'>"
            f"<span class='q-title'>{escape(label)}</span><span style='color:{color};font-size:.75rem;font-weight:720'>{status}</span></div>"
            f"<div class='q-detail'>{count:,} of {len(source):,} rows · {escape(detail)}</div></div>",
            unsafe_allow_html=True,
        )

    review = build_review_rows(source)
    st.markdown("#### Records to review")
    if review.empty:
        st.success(f"All {len(source):,} working records passed these completeness and duplicate checks.")
        return

    st.caption(f"{len(review):,} working records have at least one quality flag.")
    review["Parsed amount (USD)"] = review["_amount_usd"].map(lambda value: f"${value:,.0f}" if pd.notna(value) else "Unavailable")
    review_export = review[["_record_id", "Record source", NAME, INDUSTRY, COUNTRY, STAGE, "Parsed amount (USD)", INVESTORS, "Quality flags"]].copy()
    review_export = review_export.rename(columns={"_record_id": "Record ID"})
    st.dataframe(
        review_export,
        hide_index=True,
        width="stretch",
        height=415,
    )
    st.download_button(
        "Download flagged rows",
        review_export.to_csv(index=False).encode("utf-8-sig"),
        "startup_tracker_quality_review.csv",
        "text/csv",
    )


def main() -> None:
    add_styles()
    if not DATA_FILE.exists():
        st.error(f"The Kaggle CSV is missing: {DATA_FILE}")
        st.stop()
    try:
        source = load_records(DB_FILE, DATA_FILE)
    except (OSError, sqlite3.Error, ValueError, pd.errors.ParserError) as error:
        st.error(f"Could not load the startup records: {error}")
        st.stop()

    filtered, active = get_filtered(source)
    st.markdown(
        "<div class='hero'><div><div class='eyebrow'>Global · startup funding records</div>"
        "<h1>Startup tracker</h1>"
        "<p>Explore funding stages, amounts, industries and investors in the Kaggle 2024–25 dataset.</p></div>"
        f"<div class='hero-badge'><strong>Kaggle dataset · 2024–25</strong>{len(source):,} working records<br>"
        f"{source['_country'].nunique():,} countries · {source['_stage'].nunique():,} stages</div></div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        f"<div class='source-note'><strong>Data source</strong> &nbsp; "
        f"<a href='{KAGGLE_URL}' target='_blank'>Startups &amp; Funding Dataset (2024–2025)</a> by Sufyan Anayat on Kaggle · CC BY-SA 4.0. "
        "The dataset has no per-round dates or incubation status.</div>",
        unsafe_allow_html=True,
    )

    filter_labels = [f"{label}: {value}" for label, value in active.items() if value]
    st.caption(f"Showing {len(filtered):,} of {len(source):,} working records" + (" · " + " · ".join(filter_labels) if filter_labels else ""))
    overview_tab, profile_tab, quality_tab, manage_tab = st.tabs(
        ["Overview", "Company profile", "Data quality", "Manage records"]
    )
    with overview_tab:
        show_overview(filtered, source, active)
    with profile_tab:
        show_company_profile(filtered)
    with quality_tab:
        show_data_quality(source)
    with manage_tab:
        show_manage_records(source)

    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)
    st.caption("Funding amounts are shown in USD as reported. The 2024–25 coverage is stated in the Kaggle dataset title; individual record dates are not provided.")


if __name__ == "__main__":
    main()
