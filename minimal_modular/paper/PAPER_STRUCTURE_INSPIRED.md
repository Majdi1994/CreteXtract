# Paper Structure Inspired by Modern LLM-Based Extraction Papers

**Note:** ChemDataExtractor (Swain & Cole 2016) is a **citation** for traditional rule-based/NLP extraction, but it is **not** the structural model for this paper. It uses older NLP (tokenization, POS, NER, grammars) and is from 2016. The structure below is drawn from **recent LLM-based extraction and PDF-to-data papers** you provided.

---

## Papers Used for Structure (Not Just Citations)

| Paper | Journal/venue | What we take from it |
|-------|----------------|----------------------|
| **Dagdelen et al. (2024)** | Nature Communications | Introduction (problem → NLP/RE → LLMs → “we investigate”); **Results** before Methods; **Discussion** (standalone); **Methods at end** (workflow, task/schema design, evaluation). |
| **Polak & Morgan (2024)** | Nature Communications | **Results and discussion combined**; workflow figures (simplified + detailed); precision/recall tables; ablation (follow-up questions, conversational retention); comparison to ChemDataExtractor; **Methods** at end. |
| **Moreira-Filho et al. (2025)** | WIREs Comput Mol Sci | **Materials and Methods** after Introduction (Background, Overview of workflow, Input/Parsing, **Prompt input and LLMs**); text vs image mode; JSON output; accuracy numbers in abstract. |
| **Balasubramanian et al. (2025)** | J. Pathology Informatics | **Structured abstract**: Background, Methods, Results, Conclusion. Zero-shot LLM extraction; human-level accuracy; gold-standard evaluation. |
| **Shamsabadi et al. (2024)** | EACL (Findings) | **Structured IE task** definition; instruction-tuned LLM; schema as property–value; comparison small vs large LLM. |
| **Gupta et al. (2024)** | Communications Materials | **Workflow figure** (Fig. 1) in Introduction; dual pipelines (LLM + NER); evaluation across quantity, quality, time, cost; public data release. |
| **Choi & Lee (2024)** | Communications Materials | **Prompt engineering** for MLP (text classification, NER, QA); zero/few-shot; reducing need for fine-tuning and labels. |
| **Lee et al. (2025)** | JMIR Formative Research | Clinical extraction; **concordance** with human reviewers; time savings. |
| **Marini et al. (2025)** | SDP workshop | Dataset reference extraction; benchmarks; precision/recall. |

**ChemDataExtractor:** Cite only as prior rule-based chemistry extraction (contrast with LLM-based, schema-driven approach). Do **not** mirror its “Implementation” block or section order.

---

## Recommended Section Order (Blended from the Papers Above)

Two common patterns in the references:

- **Pattern A (Nat Commun – Dagdelen, Polak):** Introduction → **Results** (and optionally **Results and discussion**) → **Discussion** (if separate) → **Methods** at end.
- **Pattern B (WIREs – Moreira-Filho):** Introduction → **Materials and Methods** (workflow, parsing, prompts, LLMs) → **Results** → **Discussion** → Conclusion.

For a **civil engineering / durability** audience and journals that often use IMRAD-style order (Introduction → Methods → Results → Discussion), **Pattern B** is a safe default. If you target **Nature Communications** specifically, **Pattern A** (Results first, Methods last) is standard there.

Below is a **single structure** you can use; adjust only the order of Results vs Methods to match the journal.

---

### 1. Abstract (~200–250 words)

**Inspired by:** Balasubramanian (structured), Moreira-Filho and Polak (numbers in abstract).

- **Background (1–2 sentences):** Structured durability data (e.g. chloride migration) are needed for LCA, service-life modelling, and ML; manual extraction from literature is slow and limits scale.
- **Methods (1–2 sentences):** We present a pipeline: user-defined Excel schema and natural-language instructions; PDFs → OCR (Surya); optional row-count gating; LLM extraction with initial and constrained prompts; validation from natural-language rules (LLM-generated) and domain rules (e.g. NT BUILD 492); source grounding and multi-phase validation.
- **Results (1–2 sentences):** Case study on NT BUILD 492 migration data: [X] references, [Y] processed; [Z]% of papers with near-complete extraction; pass rate, grounding score; [optional] precision/recall if you have them.
- **Conclusion (1 sentence):** The approach supports systematic synthesis of durability data for downstream use; limitations and future work in brief.

---

### 2. Introduction

**Inspired by:** Dagdelen (problem → NLP/LLM → “we investigate”), Polak (manual → NLP/LLM → “we demonstrate”), Moreira-Filho (volume of literature, unstructured data, domain need), Gupta (workflow in intro).

- **Paragraph 1 – Problem:** Scientific results are communicated in papers and reports as unstructured or semi-structured text and tables. Manual extraction by experts is expensive and limits large-scale synthesis. In civil engineering, durability and sustainability assessments depend on structured data (chloride migration, carbonation, etc.) scattered across the literature.
- **Paragraph 2 – Domain and need:** Concrete durability literature is data-rich and critical for LCA, service-life prediction, and data-driven methods. Machine-readable databases of experimental durability data remain scarce.
- **Paragraph 3 – Prior work:** Traditional extraction relied on rule-based or grammar-based tools (e.g. ChemDataExtractor in chemistry) or NER/ML pipelines. Recent LLM-based approaches (Dagdelen et al., Polak & Morgan, Moreira-Filho et al., Gupta et al., Choi & Lee) use prompt engineering, fine-tuning, or zero-shot extraction to produce structured output from text or PDFs. Few pipelines target civil/durability and combine schema-driven extraction with executable validation and source grounding.
- **Paragraph 4 – “We present” / “We demonstrate”:** We present a pipeline that (1) takes an Excel schema and natural-language instructions, (2) converts PDFs to text via OCR, (3) optionally uses a row-count phase to gate or constrain extraction, (4) extracts structured records with an LLM (initial and constrained prompts), and (5) validates with LLM-generated rules and domain-specific checks, including source grounding. We focus on the PDF extraction module.
- **Paragraph 5 – Goal and case study:** The pipeline aims to support reliable, traceable durability datasets for LCA, ML, and sustainability. We evaluate it on a case study of NT BUILD 492 chloride migration data.

**Optional:** One sentence + reference to a workflow figure (e.g. “Figure 1 shows an overview of the pipeline”) in the style of Moreira-Filho and Gupta.

---

### 3. Materials and Methods (or “Methods” at end if using Nat Commun order)

**Inspired by:** Moreira-Filho (2.1 Background, 2.2 Overview, 2.3 Input/Parsing, 2.4 Prompts/LLMs), Dagdelen (Methods: workflow, task/schema design, evaluation), Polak (workflow description then Methods section at end).

#### 3.1 Overview of the pipeline

- One short paragraph + **Figure 1**: End-to-end flow from inputs (Excel, instructions, validation text, PDF folder) → schema inference → document processing (PDF discovery, OCR) → [optional row-count] → extraction (prompt + LLM) → parse & normalize → validation (rules + grounding + enhanced) → outputs (global_data, validated_data). Same content as your data-flow diagram.

#### 3.2 Document processing and input

- **Inputs:** PDF folder (or zip); Excel file (first row = schema); extraction instructions (text or file); validation requirements (text or pre-built config).
- **PDF → text:** Surya OCR (e.g. via Datalab API); rationale for scanned/non-text PDFs; caching for reproducibility and cost (one sentence).

#### 3.3 Schema definition

- Excel headers + optional instructions → canonical field names and descriptions (LLM-assisted or deterministic fallback). Domain context (concrete durability, NT BUILD 492). Output: schema used in extraction and validation.

#### 3.4 Prompt design and extraction

- **Extraction instructions:** User-provided natural language.
- **Initial prompt:** System prompt (expert, JSON-only) + user prompt (schema, instructions, source text). Response: JSON array of rows.
- **Constrained prompt (optional):** When row-count is used: exactly N rows; optional row descriptions; chunked extraction for large N.
- **Row-count phase (optional):** Multi-candidate row count, winner selection, reject or pass N to extractor.
- **LLM and parsing:** Multi-provider (e.g. Gemini, OpenAI); parse JSON; normalize and align to schema; retry with validation feedback if configured.

#### 3.5 Validation

- **Rule-based:** Pre-built config (e.g. NT BUILD 492) or generated from natural language (requirements text + schema → LLM-generated expressions → syntax check, auto-repair) → rule engine; column alignment (exact, fuzzy, LLM fallback).
- **Enhanced validation:** Source grounding (value present in source PDF?), row-count checks, column metrics, error classification, optional AI report. Outputs: validation_report, validated_data, etc.

#### 3.6 Caching and reproducibility

- Short note on caches (OCR, LLM, schema) and, if applicable, execution ID / logging.

---

### 4. Results

**Inspired by:** Dagdelen (Results with tables, manual vs exact match), Polak (precision/recall table, ablation, comparison to CDE2), Balasubramanian (accuracy vs human), Moreira-Filho (accuracy by mode), Gupta (quantity, quality, time, cost).

#### 4.1 Case study: NT BUILD 492 chloride migration

- **Setup:** Number of references, number processed; schema (main fields); extraction instructions; validation config; LLM(s) used.
- **Table 1 – Per-source outcome:** Source/reference, status (done/partial/rejected), extracted rows, expected rows (if row counting), validation pass rate, grounding score (if available). Optional: short notes for problematic cases.
- **Table 2 – Aggregate metrics:** Total rows; rows passing validation; overall pass rate; mean grounding score; sources with row-count mismatch; error/severity breakdown (if reported).
- **Table 3 (optional):** Per-rule or per-entity performance (if you have it), in the spirit of Dagdelen/Polak tables.

#### 4.2 Workflow and examples

- One or two short examples: (a) excerpt from a source PDF, (b) extracted row(s), (c) validation outcome. Optionally one failure example with a one-line explanation (e.g. table in figure, OCR).

#### 4.3 Limitations

- **Explicit subsection:** The [e.g. five] problematic papers: causes (tables in figures, layout, OCR, units). Do not oversell; state that the pipeline is not universal and that manual review or targeted rules may be needed for edge cases (as in Polak and Dagdelen).

---

### 5. Discussion

**Inspired by:** Dagdelen (standalone Discussion: accessibility, limitations, hallucination, LLM choice), Polak (role of follow-up questions, conversational retention, comparison to CDE2), Moreira-Filho (democratization, accessibility).

- **Strengths:** Schema-driven; validation from natural language and domain rules; source grounding; optional row-count gating; multi-phase validation.
- **Comparison:** Contrast with rule-based extraction (e.g. ChemDataExtractor); with LLM-only extraction without validation/grounding; with Polak (conversational verification) and Moreira-Filho (text vs image mode). Emphasize civil/durability as application domain.
- **Transferability:** Same pipeline for other durability tests or schemas; validation configs per standard.
- **Limitations (short):** OCR quality, complex layouts, figures, language; link to Results §4.3.
- **Future work:** Broader benchmarks, human-in-the-loop, multi-language or multi-modal, integration with LCA tools.

---

### 6. Conclusions

**Inspired by:** Dagdelen and Polak (short closing).

- **Paragraph 1:** The pipeline automates extraction of structured durability data from PDFs using a user-defined schema and natural-language instructions, supporting systematic data synthesis.
- **Paragraph 2:** Key elements: schema inference, initial and constrained prompts, validation from natural-language and domain rules, source grounding and multi-phase validation.
- **Paragraph 3:** The NT BUILD 492 case study shows [X]% of processed papers with [near-complete / acceptable] extraction, with clear limitations (e.g. tables in figures, OCR).
- **Paragraph 4:** The approach is extensible to other durability tests and supports downstream use in LCA, service-life prediction, and sustainability. Future work: [benchmarks, human-in-the-loop, integration].

---

### 7. Methods (only if journal requires a separate Methods section)

- If the journal uses “Materials and Methods” as the main technical block, Section 3 above **is** that. If the journal asks for a separate “Methods” at the end (like Nat Commun), use the same content as Section 3 and place it after Discussion/Conclusions.

---

### 8. Back matter

- Acknowledgments; Author contributions; Data and code availability (schema, prompts, anonymized subset, or repo); References (`paper/REFERENCES.md`); Supplementary (optional: full schema, sample prompts, extra tables/figures).

---

## Figures and Tables Checklist

- **Figure 1:** End-to-end pipeline (inputs → schema → OCR → [row count] → extraction → validation → outputs). **Inspired by:** Moreira-Filho Figure 1, Gupta Fig. 1, Dagdelen workflow figures.
- **Table 1:** Per-source extraction outcome (status, rows, pass rate, grounding). **Inspired by:** Polak Table 1, Dagdelen Tables 2–4, Balasubramanian results.
- **Table 2:** Aggregate metrics. **Inspired by:** Polak, Moreira-Filho (accuracy by mode).
- **Table 3 (optional):** Per-rule or per-entity performance. **Inspired by:** Dagdelen relation-level tables.
- **Supplementary:** Sample schema, sample prompts, full rule list, or extra examples.

---

## Summary: Where Each Choice Comes From

| Element | Drawn from |
|--------|------------|
| Structured abstract (Background/Methods/Results/Conclusion) | Balasubramanian |
| Introduction: problem → prior work → “we present” → goal | Dagdelen, Polak, Moreira-Filho |
| Workflow figure early (Fig. 1) | Moreira-Filho, Gupta |
| Materials and Methods: Overview → Document processing → Schema → Prompts → Validation | Moreira-Filho (2.1–2.4), Dagdelen Methods |
| Results: case study + tables + limitations | Dagdelen, Polak, Balasubramanian, Moreira-Filho |
| Precision/recall or pass-rate tables | Polak, Dagdelen, Balasubramanian |
| Discussion: strengths, comparison, limitations, future work | Dagdelen, Polak |
| Methods at end (optional, for Nat Commun) | Dagdelen, Polak |
| ChemDataExtractor | **Citation only** (contrast with LLM-based approach); do not use as section template |

Use this structure as the skeleton for your manuscript; fill in numbers and citations from your case study and `REFERENCES.md`. Adjust **only** the order of Results vs Methods to match your target journal (IMRAD vs Results-first).
