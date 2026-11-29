"""BioNexus analysis app — entry point.  Run:  streamlit run app.py"""
import streamlit as st

from core import ai, limits, ncbi

st.set_page_config(page_title="BioNexus", page_icon="🧬", layout="wide")


def _secret(name):
    try:
        return st.secrets.get(name)
    except Exception:
        return None


ncbi.configure(email=_secret("NCBI_EMAIL"), api_key=_secret("NCBI_API_KEY"))

pages = {
    "BioNexus": [st.Page("views/home.py", title="Home", icon="🏠", default=True)],
    "Analyse": [
        st.Page("views/dna.py", title="DNA analysis", icon="🧬"),
        st.Page("views/protein.py", title="Protein analysis", icon="🧪"),
    ],
    "Learn & read": [
        st.Page("views/assistant.py", title="AI research assistant", icon="💬"),
        st.Page("views/papers.py", title="Paper assistant (PubMed)", icon="📄"),
    ],
    "Output": [st.Page("views/report.py", title="Report generator", icon="📑")],
}
nav = st.navigation(pages)

with st.sidebar:
    n = len(st.session_state.get("report_items", []))
    st.caption(f"📑 Report basket: **{n}** item{'s' if n != 1 else ''}")
    st.caption("Results labelled **Computed** come from Biopython/NCBI. Text labelled **AI** is a model's "
               "explanation — verify before use.")
    if ai.available():
        st.caption(f"🤖 AI requests left this hour: **{limits.remaining('ai')}**")
    st.link_button("💬 Send feedback", "https://bionexus-website.vercel.app/feedback?from=app", width="stretch")
    st.caption("[Website](https://bionexus-website.vercel.app) · "
               "[Privacy](https://bionexus-website.vercel.app/privacy) · "
               "[Terms](https://bionexus-website.vercel.app/terms)")

nav.run()
