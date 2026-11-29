# BioNexus — analysis app (beta)

The BioNexus platform: a Streamlit web app that helps biotechnology students, researchers,
lecturers and laboratories analyse sequences, read literature and produce reports.

**Live app:** https://bionexus-app.streamlit.app  
**Website:** https://bionexus-website.vercel.app

> **Core principle:** every number comes from scientific software (Biopython, NCBI).
> The AI model (Gemini) only explains results it is given. Every output is labelled
> **Computed · validated**, **Database**, or **AI explanation · verify**.

## Features in this beta

| Page | Computed by | AI |
|---|---|---|
| 🧬 DNA analysis — paste / FASTA upload / NCBI accession; GC %, composition, Tm (oligos), MW, 6-frame translation, ORFs (both strands, selectable genetic code), GC sliding-window plot | Biopython | Explains results |
| 🧪 Protein analysis — MW, pI, charge at pH 7, instability index, GRAVY, aromaticity, ε280, composition, Kyte–Doolittle hydropathy | Biopython ProtParam | Explains results |
| 📄 Paper assistant — PubMed search with abstracts, PDF upload | NCBI Entrez | Structured summary + methods explained |
| 💬 AI research assistant — biotech / bioinformatics Q&A chat | — | Gemini |
| 📑 Report generator — Markdown and PDF with separate computed / AI sections and software versions | — | — |

AI is optional: all computed analyses work without an API key.

## Run locally

```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # add your keys
streamlit run app.py
pytest -q                                                     # scientific core tests
```

## Deploy free on Streamlit Community Cloud

1. share.streamlit.io → sign in with GitHub → **Create app** → repo `bionexus-app`, branch `main`, file `app.py`.
2. **Advanced settings → Secrets**: paste the contents of `secrets.toml.example` with your real
   `GEMINI_API_KEY` (from aistudio.google.com/apikey) and `NCBI_EMAIL`.
3. Deploy.

## AI providers

Gemini is tried first; if it fails (quota, outage, or Google rejecting the newer `AQ.` key format),
BioNexus falls back to any OpenAI-compatible provider. The live beta uses **Groq** (free tier,
model `openai/gpt-oss-120b`) as that fallback.

## Upgrading AI models later

`core/ai.py` is provider-agnostic. Set `GEMINI_MODEL` to pin a model, or add any
OpenAI-compatible provider (`OPENAI_COMPAT_BASE_URL`, `_MODEL`, `_API_KEY`) as a fallback or a
replacement — no code changes needed.

## Project layout

```
app.py              navigation + sidebar
core/dna.py         DNA computations (Biopython)
core/protein.py     protein computations (ProtParam)
core/ncbi.py        PubMed + GenBank via Entrez
core/ai.py          AI layer (Gemini + OpenAI-compatible fallback), never computes numbers
core/report.py      Markdown/PDF reports with provenance
core/ui.py          labels, AI panel, report basket
views/              one file per page
tests/              pytest checks against Biopython reference values
```

## Roadmap

- Phase 3: NCBI BLAST, gene-expression statistics (volcano plots, FDR), richer visualisations
- Phase 4: Supabase accounts, saved projects, lab workspaces, paid tiers with private AI models

© BioNexus — founded by Jack Odoyo Otieno. All rights reserved.
