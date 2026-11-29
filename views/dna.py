import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core import dna, limits, ncbi, ui
from core.report import ReportItem

ui.setup("DNA analysis")
st.title("🧬 DNA analysis")
st.caption("Paste a sequence or FASTA, upload a file, or fetch a GenBank accession from NCBI.")

EXAMPLE = (">human_INS_CDS preproinsulin coding sequence (example)\n"
           "ATGGCCCTGTGGATGCGCCTCCTGCCCCTGCTGGCGCTGCTGGCCCTCTGGGGACCTGACCCAGCCGCAGCCTTTGTGAACCAACACCTGTGC"
           "GGCTCACACCTGGTGGAAGCTCTCTACCTAGTGTGCGGGGAACGAGGCTTCTTCTACACACCCAAGACCCGCCGGGAGGCAGAGGACCTGCAG"
           "GTGGGGCAGGTGGAGCTGGGCGGGGGCCCTGGTGCAGGCAGCCTGCAGCCCTTGGCCCTGGAGGGGTCCCTGCAGAAGCGTGGCATTGTGGAA"
           "CAATGCTGTACCAGCATCTGCTCCCTCTACCAGCTGGAGAACTACTGCAACTAG")

src = st.radio("Input", ["Paste", "Upload FASTA", "NCBI accession"], horizontal=True)
text = ""
if src == "Paste":
    text = st.text_area("Sequence or FASTA", value=st.session_state.get("dna_text", EXAMPLE), height=160)
elif src == "Upload FASTA":
    f = st.file_uploader("FASTA / text file", type=["fa", "fasta", "fna", "txt", "seq"])
    if f:
        text = f.read().decode("utf-8", "replace")
else:
    acc = st.text_input("GenBank / RefSeq nucleotide accession", placeholder="e.g. NM_000207.3")
    if acc and st.button("Fetch from NCBI"):
        try:
            limits.consume("ncbi")
            with st.spinner("Fetching from NCBI Nucleotide…"):
                rid, desc, seq = ncbi.fetch_sequence(acc)
            st.session_state["dna_fetched"] = f">{rid} {desc}\n{seq}"
        except limits.LimitReached as e:
            st.warning(str(e))
        except Exception as e:
            st.error(f"Could not fetch {acc}: {e}")
    text = st.session_state.get("dna_fetched", "")
    if text:
        ui.label("data", "Database · NCBI Nucleotide")
        st.caption(text.splitlines()[0][1:])

with st.expander("Settings"):
    min_orf = st.number_input("Minimum ORF length (amino acids)", 10, 1000, 30, 10)
    table = st.selectbox("Genetic code (NCBI table)", [1, 2, 3, 4, 5, 11],
                         format_func=lambda t: {1: "1 · Standard", 2: "2 · Vertebrate mitochondrial",
                                                3: "3 · Yeast mitochondrial", 4: "4 · Mycoplasma",
                                                5: "5 · Invertebrate mitochondrial", 11: "11 · Bacterial/plastid"}[t])
    window = st.slider("GC plot window (nt)", 20, 1000, 100, 10)

if not text.strip():
    st.stop()

try:
    records = dna.parse_input(text)
except dna.SequenceError as e:
    st.error(str(e))
    st.stop()

if len(records) > 1:
    rid = st.selectbox("Record", [r[0] for r in records])
    seq_id, seq = next(r for r in records if r[0] == rid)
else:
    seq_id, seq = records[0]

r = dna.analyse(seq_id, seq, int(min_orf), int(table))

st.divider()
ui.label("computed", f"Computed · validated · {r.software}")
m = st.columns(6)
m[0].metric("Length", f"{r.length:,} nt")
m[1].metric("GC content", f"{r.gc_percent}%")
m[2].metric("Ambiguous", r.ambiguous_bases)
m[3].metric("Tm", f"{r.tm_celsius} °C" if r.tm_celsius else "—")
m[4].metric("MW (ssDNA)", f"{r.mw_ssdna:,.0f} Da" if r.mw_ssdna else "—")
m[5].metric("ORFs found", len(r.orfs))
st.caption(f"Tm: {r.tm_method}")

c1, c2 = st.columns(2)
with c1:
    comp = pd.DataFrame({"Base": list(r.counts), "Count": list(r.counts.values())})
    comp["%"] = (100 * comp["Count"] / r.length).round(2)
    fig = px.bar(comp, x="Base", y="Count", text="%", color="Base",
                 color_discrete_map={"A": "#2e9e6b", "T": "#d1603d", "G": "#0f8b8d", "C": "#6b4fc7"},
                 title="Base composition")
    fig.update_layout(showlegend=False, height=330)
    st.plotly_chart(fig, width="stretch")
with c2:
    xs, ys = dna.gc_window(r.sequence, window)
    fig2 = go.Figure(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color="#0f8b8d")))
    fig2.add_hline(y=r.gc_percent, line_dash="dot", annotation_text=f"mean {r.gc_percent}%")
    fig2.update_layout(title=f"GC content, {window}-nt sliding window", xaxis_title="Position (nt)",
                       yaxis_title="GC %", height=330)
    st.plotly_chart(fig2, width="stretch")

tab1, tab2, tab3 = st.tabs(["Open reading frames", "Six-frame translation", "Reverse complement"])
with tab1:
    if r.orfs:
        df = pd.DataFrame([{"Strand": o.strand, "Frame": o.frame, "Start": o.start, "End": o.end,
                            "Length (aa)": o.length_aa, "Protein": o.protein} for o in r.orfs])
        st.dataframe(df, width="stretch", hide_index=True)
        st.download_button("Download ORF proteins (FASTA)",
                           "\n".join(f">{seq_id}_ORF{i+1} strand{o.strand} frame{o.frame} {o.start}-{o.end}\n{o.protein}"
                                     for i, o in enumerate(r.orfs)),
                           file_name=f"{seq_id}_orfs.faa")
        st.page_link("views/protein.py", label="Analyse a protein in Protein analysis →")
    else:
        st.info(f"No ATG-initiated ORFs of at least {min_orf} aa found.")
with tab2:
    for k, v in r.translations.items():
        st.markdown(f"**Frame {k}**")
        st.code(v, language=None, wrap_lines=True)
with tab3:
    st.code(r.reverse_complement, language=None, wrap_lines=True)

computed_md = "\n".join([
    "| Property | Value |", "|---|---|",
    f"| Sequence ID | {r.seq_id} |", f"| Length | {r.length} nt |", f"| GC content | {r.gc_percent}% |",
    f"| A / C / G / T | {r.counts['A']} / {r.counts['C']} / {r.counts['G']} / {r.counts['T']} |",
    f"| Ambiguous bases | {r.ambiguous_bases} |",
    f"| Tm | {r.tm_celsius if r.tm_celsius else 'not calculated'} |",
    f"| MW ssDNA / dsDNA | {r.mw_ssdna or '-'} / {r.mw_dsdna or '-'} Da |",
    f"| ORFs ≥ {min_orf} aa | {len(r.orfs)} |",
    *( [f"| Longest ORF | strand {r.orfs[0].strand} frame {r.orfs[0].frame}, {r.orfs[0].start}-{r.orfs[0].end}, {r.orfs[0].length_aa} aa |"] if r.orfs else [] ),
    f"| Genetic code | NCBI table {r.genetic_code} |",
])
item = ReportItem(title=f"DNA analysis — {seq_id}", kind="DNA analysis", computed=computed_md, software=r.software)

st.divider()
ui.ai_panel("dna", "DNA sequence analysis", dna.summary_for_ai(r), item)
st.divider()
if st.button("➕ Add this analysis to my report", type="primary"):
    ui.add_to_report(item)
