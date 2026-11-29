import streamlit as st

from core import report, ui

ui.setup("Report generator")
st.title("📑 Report generator")
st.caption("Everything you added with “Add to my report”. Computed results and AI explanations stay in separate, labelled sections.")

items = st.session_state.get("report_items", [])
if not items:
    st.info("Your report is empty. Run an analysis and click “Add this analysis to my report”.")
    st.stop()

c1, c2 = st.columns(2)
title = c1.text_input("Report title", "BioNexus analysis report")
author = c2.text_input("Prepared by (optional)", "")

for i, it in enumerate(items):
    with st.container(border=True):
        a, b = st.columns([6, 1])
        a.markdown(f"**{i+1}. {it.title}** · _{it.kind}_")
        if b.button("Remove", key=f"rm{i}"):
            items.pop(i)
            st.rerun()
        if it.computed:
            ui.label("computed")
        if it.ai_text:
            ui.label("ai")

md = report.to_markdown(items, title, author)
with st.expander("Preview"):
    st.markdown(md)

d1, d2, d3 = st.columns(3)
d1.download_button("⬇️ Download PDF", report.to_pdf(md), file_name="bionexus_report.pdf",
                   mime="application/pdf", type="primary")
d2.download_button("⬇️ Download Markdown", md, file_name="bionexus_report.md", mime="text/markdown")
if d3.button("Clear report"):
    st.session_state.report_items = []
    st.rerun()
