import streamlit as st

from core import ai, ui

ui.setup("Home")
st.title("🧬 BioNexus")
st.subheader("Analyse biology with real computation. Understand it with AI.")

c1, c2 = st.columns(2)
with c1:
    ui.label("computed")
    st.markdown("**Validated computational results** — produced by Biopython and NCBI. "
                "Reproducible and citable; software versions are recorded in every report.")
with c2:
    ui.label("ai")
    st.markdown("**AI-generated explanations** — a language model explains results it is given. "
                "It never calculates the numbers. Always verify before you use it in your work.")

st.divider()
st.markdown("### Start here")
cols = st.columns(3)
tools = [
    ("views/dna.py", "🧬 DNA analysis", "GC content, composition, Tm, translation, ORFs, GC plot."),
    ("views/protein.py", "🧪 Protein analysis", "MW, pI, instability, GRAVY, extinction coefficient, hydropathy."),
    ("views/papers.py", "📄 Paper assistant", "Search PubMed, read abstracts, summarise papers or PDFs."),
    ("views/assistant.py", "💬 AI research assistant", "Ask molecular biology and bioinformatics questions."),
    ("views/report.py", "📑 Report generator", "Download your analyses as Markdown or PDF."),
]
for i, (page, title, desc) in enumerate(tools):
    with cols[i % 3]:
        with st.container(border=True):
            st.page_link(page, label=title)
            st.caption(desc)

st.divider()
if ai.available():
    st.success("AI explanations: connected.")
else:
    st.warning("AI explanations are off — computed analyses still work. Add `GEMINI_API_KEY` in the app's secrets to enable them.")
st.caption("Early access beta · Please don't upload confidential, unpublished-proprietary or patient-identifiable data. "
           "Not for clinical diagnosis. Fair-use limits apply to AI and database requests. "
           "By using BioNexus you agree to the [Terms](https://bionexus-website.vercel.app/terms) and "
           "[Privacy Policy](https://bionexus-website.vercel.app/privacy).")
