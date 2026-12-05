from pathlib import Path
import sys
import io
import contextlib
import html

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DATA = ROOT / "data"
LEADS_FILE = DATA / "leads.csv"
EMAILS_FILE = DATA / "discovered_emails.csv"

st.set_page_config(
    page_title="TURBIFY | Email Intelligence",
    page_icon="📡",
    layout="wide",
)


def load_csv(path):
    if not path.exists():
        return pd.DataFrame()
    try:
        return pd.read_csv(path, dtype=str).fillna("")
    except pd.errors.EmptyDataError:
        return pd.DataFrame()


def refresh_data():
    st.session_state.leads = load_csv(LEADS_FILE)
    st.session_state.emails = load_csv(EMAILS_FILE)


if "emails" not in st.session_state:
    refresh_data()

if "queue" not in st.session_state:
    st.session_state.queue = []

if "show_finder" not in st.session_state:
    st.session_state.show_finder = False

if "investigation_log" not in st.session_state:
    st.session_state.investigation_log = ""


def provider_group(row):
    provider = str(row.get("provider", "")).lower()
    email = str(row.get("email", "")).lower()
    mx = str(row.get("mx_evidence", "")).lower()
    address_domain = email.rsplit("@", 1)[-1] if "@" in email else ""

    if "turbify" in provider or "turbify" in mx or "yahoodns" in mx:
        return "Turbify"
    if "soho" in provider or "soho" in mx:
        return "Soho"
    if "zoho" in provider or "zoho" in mx:
        return "Zoho"
    if address_domain in {"gmail.com", "googlemail.com"}:
        return "Gmail"
    if (
        "google workspace" in provider
        or "gsuite" in provider
        or "aspmx.l.google.com" in mx
    ):
        return "Google Workspace"
    if address_domain in {
        "yahoo.com", "ymail.com", "rocketmail.com",
        "yahoo.co.uk", "yahoo.ca", "yahoo.com.au"
    } or "yahoo" in provider:
        return "Yahoo"
    if address_domain in {
        "outlook.com", "hotmail.com", "live.com", "msn.com"
    }:
        return "Outlook"
    if (
        "microsoft 365" in provider
        or "office 365" in provider
        or "exchange" in provider
        or "protection.outlook.com" in mx
    ):
        return "Microsoft 365"
    return "Other"


st.markdown("""
<style>
.stApp {
    background: #080F1E;
    color: #E7EEFF;
}
[data-testid="stHeader"] {
    background: rgba(8, 15, 30, 0.95);
}
.block-container {
    max-width: 1450px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}
section[data-testid="stSidebar"] {
    background: #0C172B;
}
h1, h2, h3, p, label {
    color: #E7EEFF;
}
.small-muted {
    color: #8FA3C7;
    font-size: 0.86rem;
}
.hero {
    background: linear-gradient(115deg, #101F3B 0%, #102D59 55%, #123E79 100%);
    border: 1px solid #244C83;
    border-radius: 20px;
    padding: 28px 30px;
    margin-bottom: 22px;
    box-shadow: 0 12px 40px rgba(0, 75, 180, 0.12);
}
.hero-kicker {
    color: #69B5FF;
    font-size: 0.76rem;
    font-weight: 700;
    letter-spacing: 2px;
}
.hero-title {
    color: #FFFFFF;
    font-size: 2.15rem;
    font-weight: 800;
    margin: 8px 0 4px 0;
}
.hero-subtitle {
    color: #AFC7EA;
    font-size: 0.98rem;
}
.stat-card {
    background: #101C31;
    border: 1px solid #203653;
    border-radius: 15px;
    padding: 17px 20px;
    min-height: 100px;
}
.stat-label {
    color: #8FA3C7;
    font-size: 0.76rem;
    letter-spacing: 1px;
    font-weight: 700;
}
.stat-value {
    color: #FFFFFF;
    font-size: 1.9rem;
    font-weight: 800;
    margin-top: 5px;
}
.section-heading {
    color: #E7EEFF;
    font-size: 1.1rem;
    font-weight: 750;
    margin: 20px 0 10px 0;
}
.email-card {
    background: #101C31;
    border: 1px solid #233956;
    border-radius: 13px;
    padding: 16px 18px;
    margin: 8px 0;
}
.email-address {
    color: #F3F7FF;
    font-size: 1.04rem;
    font-weight: 700;
    overflow-wrap: anywhere;
}
.email-domain {
    color: #8FA3C7;
    font-size: 0.83rem;
    margin-top: 5px;
}
.provider-pill {
    display: inline-block;
    color: #83C4FF;
    background: #102D50;
    border: 1px solid #23578B;
    padding: 5px 10px;
    border-radius: 30px;
    font-size: 0.75rem;
    font-weight: 700;
}
div[data-baseweb="input"] > div,
div[data-baseweb="textarea"] > div {
    background: #101C31;
    border: 1px solid #294263;
    border-radius: 11px;
}
div[data-baseweb="input"] input {
    color: #FFFFFF !important;
}
/* Force all Streamlit text areas into the dark dashboard theme */
div[data-testid="stTextArea"] div[data-baseweb="textarea"] {
    background-color: #101C31 !important;
    border: 1px solid #4285C5 !important;
    border-radius: 11px !important;
}

div[data-testid="stTextArea"] textarea,
div[data-baseweb="textarea"] textarea {
    background-color: #101C31 !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    caret-color: #69B5FF !important;
    color-scheme: dark;
    opacity: 1 !important;
}

div[data-testid="stTextArea"] textarea::placeholder,
div[data-baseweb="textarea"] textarea::placeholder {
    color: #AFC7EA !important;
    -webkit-text-fill-color: #AFC7EA !important;
    opacity: 1 !important;
}
.stTabs [data-baseweb="tab-list"] {
    gap: 7px;
    border-bottom: 1px solid #203653;
}
.stTabs [data-baseweb="tab"] {
    background: #101C31;
    border: 1px solid #203653;
    border-radius: 9px 9px 0 0;
    color: #AFC1DC;
    padding: 10px 15px;
}
.stTabs [aria-selected="true"] {
    background: #123B70 !important;
    color: #FFFFFF !important;
    border-color: #2879D0 !important;
}
.stButton button, .stDownloadButton button, .stLinkButton a {
    border-radius: 9px;
    border: 1px solid #2868AE;
    background: #123B70;
    color: #FFFFFF;
}
.stButton button:hover, .stDownloadButton button:hover {
    border-color: #55A9FF;
    color: #FFFFFF;
}
details {
    background: #0E192C;
    border: 1px solid #203653 !important;
    border-radius: 12px !important;
}
hr {
    border-color: #203653;
}
</style>
""", unsafe_allow_html=True)


emails = st.session_state.emails.copy()

if not emails.empty:
    for column in ["email", "domain", "provider", "mx_evidence", "category", "source"]:
        if column not in emails.columns:
            emails[column] = ""
    emails["display_provider"] = emails.apply(provider_group, axis=1)
else:
    emails = pd.DataFrame(
        columns=["email", "domain", "provider", "category", "source", "display_provider"]
    )


# Header
st.markdown("""
<div class="hero">
    <div class="hero-kicker">T U R B I F Y &nbsp; / &nbsp; INTELLIGENCE PLATFORM</div>
    <div class="hero-title">Email Intelligence</div>
    <div class="hero-subtitle">
        Your discovery pipeline. One place for every publicly found business email.
    </div>
</div>
""", unsafe_allow_html=True)

if st.button("＋  Find New Emails", type="primary", use_container_width=True):
    st.session_state.show_finder = not st.session_state.show_finder

if st.session_state.show_finder:
    st.markdown('<div class="section-heading">ADD WEBSITES TO INVESTIGATE</div>', unsafe_allow_html=True)
    st.caption("Enter one website per line. The agent will look for publicly listed business emails.")
    domain_text = st.text_area(
        "Website domains — one per line",
        placeholder="example.com\\nanother-example.com",
        height=100,
        key="finder_domain_text",
    )

    if st.button("Add websites to queue"):
        new_domains = []
        for line in domain_text.splitlines():
            domain = line.strip().lower()
            domain = domain.removeprefix("https://").removeprefix("http://")
            domain = domain.split("/")[0].split(":")[0].strip()
            if domain and "." in domain and " " not in domain and not domain.startswith("#") and domain not in st.session_state.queue:
                new_domains.append(domain)

        st.session_state.queue.extend(new_domains)
        if new_domains:
            st.success(f"Added {len(new_domains)} website(s) to the queue.")
        else:
            st.warning("No new valid-looking websites were added.")

    if st.session_state.queue:
        st.write(f"**{len(st.session_state.queue)} website(s) waiting**")
        st.code("\\n".join(st.session_state.queue))
        run_col, clear_col = st.columns(2)

        with run_col:
            if st.button("▶ Run investigations", type="primary"):
                domains_to_run = list(st.session_state.queue)
                output = io.StringIO()
                try:
                    from discovery.bulk_investigator import investigate_multiple_businesses
                    with st.spinner("Investigating websites..."):
                        with contextlib.redirect_stdout(output):
                            investigate_multiple_businesses(domains_to_run)
                    st.session_state.investigation_log = output.getvalue()
                    st.session_state.queue = []
                    refresh_data()
                    st.success("Investigation finished. Email data refreshed.")
                    st.rerun()
                except Exception as error:
                    st.session_state.investigation_log = output.getvalue()
                    st.error(f"Investigation could not finish: {error}")

        with clear_col:
            if st.button("Clear queue"):
                st.session_state.queue = []
                st.rerun()
    else:
        st.caption("No websites waiting in the queue.")

header_left, header_right = st.columns([5, 1])
with header_left:
    st.markdown('<div class="section-heading">YOUR PIPELINE</div>', unsafe_allow_html=True)
total = len(emails)
provider_count = emails["display_provider"].nunique() if total else 0
domain_count = emails["domain"].nunique() if total else 0

m1, m2, m3 = st.columns(3)
for col, label, value in [
    (m1, "EMAILS DISCOVERED", total),
    (m2, "PROVIDERS IDENTIFIED", provider_count),
    (m3, "WEBSITES WITH EMAILS", domain_count),
]:
    with col:
        st.markdown(
            f'<div class="stat-card"><div class="stat-label">{label}</div>'
            f'<div class="stat-value">{value:,}</div></div>',
            unsafe_allow_html=True,
        )


st.markdown('<div class="section-heading">FIND AN EMAIL</div>', unsafe_allow_html=True)
search = st.text_input(
    "Search",
    placeholder="Search by email address or website domain...",
    label_visibility="collapsed",
)

filtered = emails.copy()
if search:
    mask = (
        filtered["email"].str.contains(search, case=False, na=False)
        | filtered["domain"].str.contains(search, case=False, na=False)
    )
    filtered = filtered[mask]


provider_order = [
    "All", "Turbify", "Yahoo", "Google Workspace", "Soho",
    "Zoho", "Gmail", "Outlook", "Microsoft 365", "Other"
]

tab_labels = []
for name in provider_order:
    count = len(filtered) if name == "All" else int(
        (filtered["display_provider"] == name).sum()
    )
    tab_labels.append(f"{name}  ·  {count}")

st.markdown('<div class="section-heading">BROWSE PROVIDERS</div>', unsafe_allow_html=True)
tabs = st.tabs(tab_labels)

for name, tab in zip(provider_order, tabs):
    with tab:
        if name == "All":
            results = filtered.copy()
        else:
            results = filtered[filtered["display_provider"] == name].copy()

        if results.empty:
            st.markdown("")
            st.info("Nothing here yet. New discoveries will appear in this category.")
            continue

        st.markdown(
            f'<div class="small-muted">{len(results)} matching email address(es)</div>',
            unsafe_allow_html=True,
        )

        for _, record in results.iterrows():
            address = str(record.get("email", "")).strip()
            domain = str(record.get("domain", "")).strip()
            category = str(record.get("category", "")).strip()
            provider = str(record.get("display_provider", "Other"))
            safe_address = html.escape(address or "Email address unavailable")
            safe_domain = html.escape(domain)
            safe_category = html.escape(category)
            safe_provider = html.escape(provider)

            st.markdown(
                f"""
                <div class="email-card">
                    <div style="display:flex;justify-content:space-between;
                                align-items:center;gap:12px;flex-wrap:wrap;">
                        <div class="email-address">{safe_address}</div>
                        <span class="provider-pill">{safe_provider}</span>
                    </div>
                    <div class="email-domain">
                        {safe_domain}
                        {" &nbsp; · &nbsp; " + safe_category if safe_category else ""}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        background_columns = {
            "display_provider", "source", "source_type", "source_history",
            "mx_evidence", "provider_status",
        }
        export_columns = [
            column for column in results.columns if column not in background_columns
        ]
        export_data = results[export_columns].to_csv(index=False).encode("utf-8")

        st.download_button(
            f"↓ Export {name} emails",
            data=export_data,
            file_name=f"{name.lower().replace(' ', '_')}_emails.csv",
            mime="text/csv",
            key=f"export_{name}",
        )


st.divider()

with st.expander("⚙️ Background investigation log"):
    if st.session_state.investigation_log:
        st.text_area(
            "Technical output",
            value=st.session_state.investigation_log,
            height=250,
        )
    else:
        st.caption("Investigation details will appear here after a website search.")

st.markdown(
    '<div style="text-align:center;color:#607797;font-size:0.75rem;'
    'padding:25px 0 5px 0;">TURBIFY EMAIL INTELLIGENCE &nbsp; • &nbsp; LOCAL WORKSPACE</div>',
    unsafe_allow_html=True,
)
