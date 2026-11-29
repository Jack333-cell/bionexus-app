import streamlit as st

from core import ai, limits, ncbi, ui
from core.report import ReportItem

ui.setup("Paper assistant")
st.title("📄 Paper assistant")
st.caption("Search PubMed (NCBI) or upload a PDF, then get a structured summary with methods explained.")

tab_search, tab_pdf = st.tabs(["Search PubMed", "Upload a paper (PDF)"])


@st.cache_data(ttl=3600, show_spinner=False)
def _search(q: str, n: int, sort: str):
    return ncbi.fetch_papers(ncbi.search_pubmed(q, n, sort))


def summary_block(key: str, title: str, text: str, sources: list[str], is_abstract: bool) -> None:
    ui.label("ai")
    if not ai.available():
        st.info("AI summaries need GEMINI_API_KEY in the app's secrets.")
        return
    if st.button("Summarise and explain methods", key=f"{key}_btn"):
        with st.spinner("Summarising…"):
            try:
                st.session_state[f"{key}_sum"] = ai.summarise_paper(title, text)
            except ai.AIUnavailable as e:
                ui.show_ai_error(e)
    resp = st.session_state.get(f"{key}_sum")
    if resp:
        if is_abstract:
            st.caption("Based on the abstract only — methods detail may be limited.")
        st.markdown('<div class="bn-ai-box">', unsafe_allow_html=True)
        st.markdown(resp.text)
        st.markdown("</div>", unsafe_allow_html=True)
        st.caption(f"{resp.provider} · {resp.model} — check against the original paper.")
        if st.button("➕ Add summary to my report", key=f"{key}_add"):
            ui.add_to_report(ReportItem(title=title, kind="Paper summary", computed="",
                                        ai_text=resp.text, ai_model=f"{resp.provider} {resp.model}",
                                        sources=sources))

with tab_search:
    c1, c2, c3 = st.columns([4, 1, 1])
    q = c1.text_input("PubMed query", placeholder='e.g. "resmetirom" AND hepatocellular carcinoma')
    n = c2.number_input("Results", 1, 30, 10)
    sort = c3.selectbox("Sort", ["relevance", "pub_date"], format_func=lambda s: "Relevance" if s == "relevance" else "Newest")
    if q:
        try:
            if (q, int(n), sort) != st.session_state.get("_last_pm"):
                limits.consume("ncbi")  # cached repeats of the same search don't count
                st.session_state["_last_pm"] = (q, int(n), sort)
            with st.spinner("Searching PubMed…"):
                papers = _search(q, int(n), sort)
        except limits.LimitReached as e:
            st.warning(str(e))
            papers = []
        except Exception as e:
            st.error(f"PubMed search failed: {e}")
            papers = []
        ui.label("data", f"Database · PubMed · {len(papers)} result(s)")
        for p in papers:
            with st.expander(f"{p.title}  ({p.journal}, {p.year})"):
                st.markdown(f"**{p.authors}** · [PMID {p.pmid}]({p.url})" + (f" · doi:{p.doi}" if p.doi else ""))
                st.write(p.abstract)
                summary_block(f"pm{p.pmid}", p.title, p.abstract,
                              [f"{p.authors} ({p.year}). {p.title} {p.journal}. PMID {p.pmid}. {p.url}"],
                              is_abstract=True)

with tab_pdf:
    f = st.file_uploader("Paper PDF", type=["pdf"])
    st.caption("Only upload papers you have the right to use. The text is sent to the AI provider for summarising.")
    if f:
        from pypdf import PdfReader
        try:
            reader = PdfReader(f)
            text = "\n".join((pg.extract_text() or "") for pg in reader.pages)
        except Exception as e:
            st.error(f"Could not read this PDF: {e}")
            text = ""
        if len(text.strip()) < 200:
            st.warning("Very little text could be extracted (it may be a scanned PDF).")
        else:
            st.caption(f"{len(reader.pages)} pages · {len(text):,} characters extracted")
            title = (reader.metadata.title if reader.metadata and reader.metadata.title else f.name)
            summary_block("pdf", str(title), text, [f"Uploaded PDF: {f.name}"], is_abstract=False)
