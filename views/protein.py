import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core import protein, ui
from core.report import ReportItem

ui.setup("Protein analysis")
st.title("🧪 Protein analysis")
st.caption("Physicochemical properties computed with Biopython ProtParam (the same methods as ExPASy ProtParam).")

EXAMPLE = (">P01308 Insulin, Homo sapiens (example)\n"
           "MALWMRLLPLLALLALWGPDPAAAFVNQHLCGSHLVEALYLVCGERGFFYTPKTRREAEDLQVGQVELGGGPGAGSLQPLALEGSLQKRGIVEQCCTSICSLYQLENYCN")

src = st.radio("Input", ["Paste", "Upload FASTA"], horizontal=True)
if src == "Paste":
    text = st.text_area("Protein sequence or FASTA", value=EXAMPLE, height=140)
else:
    f = st.file_uploader("FASTA / text file", type=["fa", "fasta", "faa", "txt"])
    text = f.read().decode("utf-8", "replace") if f else ""
if not text.strip():
    st.stop()

try:
    records = protein.parse_input(text)
except protein.ProteinError as e:
    st.error(str(e))
    st.stop()

if len(records) > 1:
    rid = st.selectbox("Record", [x[0] for x in records])
    pid, seq = next(x for x in records if x[0] == rid)
else:
    pid, seq = records[0]

try:
    r = protein.analyse(pid, seq)
except protein.ProteinError as e:
    st.error(str(e))
    st.stop()

st.divider()
ui.label("computed", f"Computed · validated · {r.software}")
if r.nonstandard_removed:
    st.warning(f"{r.nonstandard_removed} non-standard residue(s) (B, X, Z, U, O) were excluded from calculations.")
m = st.columns(5)
m[0].metric("Length", f"{r.length} aa")
m[1].metric("Molecular weight", f"{r.molecular_weight/1000:,.2f} kDa")
m[2].metric("Theoretical pI", r.isoelectric_point)
m[3].metric("Instability index", r.instability_index, "stable" if r.stable else "unstable",
            delta_color="normal" if r.stable else "inverse")
m[4].metric("GRAVY", r.gravy)
m = st.columns(5)
m[0].metric("Charge at pH 7", r.charge_at_ph7)
m[1].metric("Aromaticity", r.aromaticity)
m[2].metric("ε280 (reduced)", f"{r.extinction_reduced:,}")
m[3].metric("ε280 (cystines)", f"{r.extinction_cystines:,}")
m[4].metric("Helix / turn / sheet", f"{r.helix_fraction:.2f} / {r.turn_fraction:.2f} / {r.sheet_fraction:.2f}")
st.caption("ε280 in M⁻¹ cm⁻¹. Instability index < 40 predicts a stable protein (Guruprasad et al. 1990). "
           "Secondary-structure values are residue propensities, not a structure prediction.")

c1, c2 = st.columns(2)
with c1:
    comp = pd.DataFrame({"Residue": list(r.composition_percent), "Percent": list(r.composition_percent.values())})
    fig = px.bar(comp, x="Residue", y="Percent", title="Amino-acid composition (%)", color_discrete_sequence=["#0f8b8d"])
    fig.update_layout(height=340)
    st.plotly_chart(fig, width="stretch")
with c2:
    win = st.slider("Hydropathy window", 5, 21, 9, 2)
    if r.length >= win:
        xs, ys = protein.hydropathy(r.sequence, win)
        fig2 = go.Figure(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color="#6b4fc7")))
        fig2.add_hline(y=0, line_dash="dot")
        fig2.add_hline(y=1.6, line_dash="dash", line_color="#c98a12",
                       annotation_text="≈ transmembrane threshold (window 19)")
        fig2.update_layout(title="Kyte–Doolittle hydropathy", xaxis_title="Residue", yaxis_title="Score", height=340)
        st.plotly_chart(fig2, width="stretch")

computed_md = "\n".join([
    "| Property | Value |", "|---|---|",
    f"| Protein ID | {r.seq_id} |", f"| Length | {r.length} aa |",
    f"| Molecular weight | {r.molecular_weight} Da |", f"| Theoretical pI | {r.isoelectric_point} |",
    f"| Net charge at pH 7 | {r.charge_at_ph7} |",
    f"| Instability index | {r.instability_index} ({'stable' if r.stable else 'unstable'}) |",
    f"| GRAVY | {r.gravy} |", f"| Aromaticity | {r.aromaticity} |",
    f"| Extinction coefficient 280 nm | {r.extinction_reduced} (reduced) / {r.extinction_cystines} (cystines) M-1 cm-1 |",
    f"| Helix / turn / sheet propensity | {r.helix_fraction} / {r.turn_fraction} / {r.sheet_fraction} |",
])
item = ReportItem(title=f"Protein analysis — {pid}", kind="Protein analysis", computed=computed_md, software=r.software)

st.divider()
ui.ai_panel("protein", "protein physicochemical analysis", protein.summary_for_ai(r), item)
st.divider()
if st.button("➕ Add this analysis to my report", type="primary"):
    ui.add_to_report(item)
