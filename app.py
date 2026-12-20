from __future__ import annotations

from html import escape
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


APP_DIR = Path(__file__).resolve().parent
DATA_FILE = APP_DIR / "data" / "startups_funding_dataset_2024_2025.csv"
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
def read_source(path: str) -> pd.DataFrame:
    frame = pd.read_csv(path, dtype="string", keep_default_na=False, encoding="utf-8-sig")
    absent = [column for column in SOURCE_COLUMNS if column not in frame.columns]
    if absent:
        raise ValueError(f"Kaggle CSV is missing expected columns: {', '.join(absent)}")

    frame["_row_number"] = range(2, len(frame) + 2)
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
    st.sidebar.caption("The dataset has 25 company funding records and no per-round dates.")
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


def show_overview(frame: pd.DataFrame) -> None:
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
        view[[NAME, INDUSTRY, COUNTRY, STAGE, "Reported amount (USD)", INVESTORS]],
        hide_index=True,
        width="stretch",
        height=440,
    )


def show_company_profile(frame: pd.DataFrame) -> None:
    names = sorted(frame["_name"].dropna().unique().tolist())
    if not names:
        st.info("No startup names match these filters.")
        return
    selected = st.selectbox("Choose a startup", names, label_visibility="collapsed")
    row = frame.loc[frame["_name"] == selected].iloc[0]
    st.markdown(f"<div class='section-heading' style='font-size:1.55rem'>{escape(selected)}</div>", unsafe_allow_html=True)
    a, b = st.columns(2)
    c, d = st.columns(2)
    a.metric("Funding stage", str(row["_stage"]) if pd.notna(row["_stage"]) else "Not provided")
    b.metric("Industry", str(row["_industry"]) if pd.notna(row["_industry"]) else "Not provided")
    c.metric("Country", str(row["_country"]) if pd.notna(row["_country"]) else "Not provided")
    d.metric("Reported funding", money(row["_amount_usd"]))

    st.markdown("#### Investors listed in the source")
    investor_value = row["_investors"]
    if pd.isna(investor_value):
        st.caption("Investor information was not provided.")
    else:
        investors = [value.strip() for value in str(investor_value).split(",") if value.strip()]
        st.write(" · ".join(investors))
    st.caption("The source has no per-round dates, so it cannot provide a dated funding timeline.")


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
    st.markdown('<div class="section-heading">Source quality checks</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-sub">Checks run against every Kaggle row before dashboard filters.</div>', unsafe_allow_html=True)
    st.info("The dataset provides company, funding stage, amount, country, industry and investors. It contains no per-round dates, incubation status or operating milestones.", icon="ℹ️")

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
        st.success(f"All {len(source):,} source records passed these completeness and duplicate checks.")
        return

    st.caption(f"{len(review):,} source rows have at least one quality flag. The original Kaggle fields are preserved.")
    review["Parsed amount (USD)"] = review["_amount_usd"].map(lambda value: f"${value:,.0f}" if pd.notna(value) else "Unavailable")
    st.dataframe(
        review[["_row_number", NAME, INDUSTRY, COUNTRY, STAGE, "Parsed amount (USD)", INVESTORS, "Quality flags"]].rename(columns={"_row_number": "CSV row"}),
        hide_index=True,
        width="stretch",
        height=415,
    )
    st.download_button(
        "Download flagged rows",
        review.to_csv(index=False).encode("utf-8-sig"),
        "startup_tracker_quality_review.csv",
        "text/csv",
    )


def main() -> None:
    add_styles()
    if not DATA_FILE.exists():
        st.error(f"The Kaggle CSV is missing: {DATA_FILE}")
        st.stop()
    try:
        source = read_source(str(DATA_FILE))
    except (ValueError, pd.errors.ParserError) as error:
        st.error(f"Could not read the Kaggle dataset: {error}")
        st.stop()

    filtered, active = get_filtered(source)
    st.markdown(
        "<div class='hero'><div><div class='eyebrow'>Global · startup funding records</div>"
        "<h1>Startup tracker</h1>"
        "<p>Explore funding stages, amounts, industries and investors in the Kaggle 2024–25 dataset.</p></div>"
        f"<div class='hero-badge'><strong>Kaggle dataset · 2024–25</strong>{len(source):,} startup records<br>"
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
    st.caption(f"Showing {len(filtered):,} of {len(source):,} source records" + (" · " + " · ".join(filter_labels) if filter_labels else ""))
    overview_tab, profile_tab, quality_tab = st.tabs(["Overview", "Company profile", "Data quality"])
    with overview_tab:
        show_overview(filtered)
    with profile_tab:
        show_company_profile(filtered)
    with quality_tab:
        show_data_quality(source)

    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)
    st.caption("Funding amounts are shown in USD as reported. The 2024–25 coverage is stated in the Kaggle dataset title; individual record dates are not provided.")


if __name__ == "__main__":
    main()
