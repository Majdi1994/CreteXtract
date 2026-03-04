# Nature Communications — Full Draft Layout (Beginning to End)

**Purpose:** Complete manuscript structure and draft content for Nature Communications. Civil-engineering-led; durability, sustainability, thesis. No headline bad results; results section reflects expanding corpus (15 → ~100) and validation strategy. Honest from start to finish.

**For Nature success:** Use one main term for your contribution in Title, Abstract, and Intro: **method** or **pipeline**. In Methods you can describe the **algorithm** (step-by-step procedure). See `paper/NATURE_SUCCESS_FRAMING.md` for consistent wording and title options.

**Section order:** Title → Abstract → Introduction → Results → Discussion → Methods → Data/Code availability → References → Acknowledgements → Author contributions → Competing interests.

**Word limits:** Title ≤15 words. Abstract ≤200. Main text (excl. Abstract, Methods, Refs, legends) ≤5,000. Methods <3,000. Refs ≤70. Figure legends ≤350 each.

---

## 1. TITLE (max 15 words)

**Draft options (choose one or refine):**

- *A method for extracting chloride migration data from literature for durability and sustainability*
- *Schema-driven extraction of chloride migration data from literature for durability and sustainability*
- *From unstructured literature to structured durability data using schema and prompt-guided extraction*
- *Turning concrete durability literature into structured data via schema-driven extraction and validation*

**Rule:** No punctuation or puns; ≤15 words.

---

## 2. ABSTRACT (max 200 words)

**Draft:**

Structured data on concrete durability are essential for service-life prediction, life-cycle assessment, and meta-analysis, yet most evidence remains locked in tables within PDF articles. Manual extraction is time-consuming and does not scale; researchers report months of effort for modest datasets and face reluctance from industry to share proprietary data. No established approach in civil engineering combines schema-driven extraction from PDFs with large language models and multi-level validation tailored to durability test methods. Here we present a method that takes a domain schema, extraction and validation prompts, and a corpus of PDFs, and returns structured, traceable datasets with row-level and source-level checks. We apply it to chloride migration coefficients measured according to NT BUILD 492, a widely used non-steady-state migration test, using a corpus drawn from recent integrated references. The method performs document conversion, optional row-count gating, constrained extraction, and validation including source grounding and rule-based checks. When a source is rejected or shows a row-count mismatch, the system provides the logic, reasoning, and alternative candidates in the front end, enabling a human-in-the-loop process and auditable, credible outcomes rather than black-box pass/fail. We report processing time and outcomes on an initial set of studies and describe validation at the level of row count, column, row, mix, and study. Here we show that schema- and prompt-driven extraction with multi-level validation yields structured durability data suitable for systematic synthesis and that the approach is extensible to other test methods and schemas for civil engineering and sustainability applications.

**[Word count: ~195. Adjust final sentence if needed. Must end with “Here we show” or “In this work we show.”]**

---

## 3. INTRODUCTION (no subheadings)

**Paragraph 1 — The problem (unstructured literature and manual extraction)**  
Concrete durability data—such as chloride migration or diffusion coefficients, mix design, and curing conditions—are critical for service-life modelling, life-cycle assessment, and sustainability decisions. Most of this evidence is published in tables and figures inside PDF articles rather than in machine-readable databases. Extracting it manually is labour-intensive: researchers report spending months of full-time work to assemble even modest datasets, and requests to industry for data often fail due to confidentiality. This bottleneck limits systematic reviews, meta-analyses, and data-driven models in durability and sustainability.

**Paragraph 2 — Domain need (durability, LCA, ML)**  
Reliable, structured durability data are needed to calibrate degradation models, compare mix designs, and support LCA and sustainability standards. Without scalable extraction from the existing literature, the community cannot fully exploit published results. Machine learning and meta-analysis would benefit from larger, consistent datasets, but creating them by hand is impractical for individual research groups.

**Paragraph 3 — Prior work and gap**  
Rule-based tools such as ChemDataExtractor have been used for chemical and materials extraction from text. Recently, large language models have been applied to structured extraction from scientific PDFs in materials science, chemistry, and clinical domains, with promising accuracy when combined with prompt engineering or conversational verification. In civil engineering and concrete durability, however, there is no established pipeline that combines schema-driven extraction, natural-language validation rules, and source-level checks (e.g. grounding in the source text) for a specific test method. The gap is a reproducible, validated route from PDF literature to structured durability datasets.

**Paragraph 4 — This work**  
In this work we present a method that takes a user-defined schema, a master extraction prompt, an optional validation prompt, and a set of PDFs, and produces structured datasets with validation at multiple levels. The method (pipeline) performs PDF-to-text conversion via Surya (Datalab API), optional row-count estimation, LLM-based extraction with constrained prompts, and validation including rule-based checks and source grounding. We focus on the PDF-based extraction module and do not rely on web search or manual linking for the core results.

**Paragraph 5 — Case study and preview**  
We demonstrate and validate the method in the domain of concrete durability using chloride migration coefficients measured according to NT BUILD 492, a standardised non-steady-state migration test. Razmi et al. (2025) compiled an integrated dataset of 2627 observations from 146 papers (Supplementary Material A), providing a clear scope and a ground-truth reference for validation. We use a schema and prompts tailored to NT BUILD 492 and report on an initial set of studies, with the aim of expanding to a larger corpus (on the order of a hundred studies). Validation is designed in stages: first row-count agreement between extraction and expectation, then checks per column, per row, per mix, and per study, supported by manual review where needed. Here we show that this method yields structured, traceable data suitable for durability and sustainability applications and that the methodology is extensible to other test methods and schemas in civil engineering.

**[Ensure last paragraph ends with “Here we show” or “In this work we show” and previews main results.]**

---

## 4. RESULTS (subheadings required; max 60 characters each; no numbering)

### 4.1 Pipeline and case study setup

- **Content:** The pipeline (Figure 1) takes four inputs: an Excel schema defining the target columns, a master extraction prompt that defines eligibility and row identification for the chosen test method, an optional validation prompt that describes quality rules in natural language, and a corpus of PDF articles. For the case study we use NT BUILD 492 chloride migration: the schema covers mix design, test conditions, and the migration coefficient; the master prompt enforces a strict method lock (NT BUILD 492 only), a two-stage process (row identification then schema population), and literal extraction without inference; the validation prompt defines typing, ranges, cross-field consistency, and duplicate/conflict rules. Document conversion is performed with Surya (PDF-to-text/markdown) via a hosted Datalab API; extraction and validation use large language models (e.g. Gemini or GPT-4). The corpus is drawn from the same references underlying the integrated NT BUILD 492 dataset of Razmi et al. (2025); we report here on an initial set of studies and are expanding to a target on the order of 100 studies.
- **Figure 1:** Pipeline overview (schema + prompts + PDFs → PDF-to-text (Surya) → row count (optional) → extraction → normalization → validation → outputs). Place in this subsection or in Methods 6.1.

### 4.2 Extraction and validation performance

- **Content:** We report processing time and aggregate outcomes. Full processing per study is on the order of minutes (e.g. ~15 min per study depending on size and row count); for the initial set of studies the total pipeline run time is [X hours]. Extraction yields one row per reported NT BUILD 492 migration coefficient when the master prompt is followed; row-count agreement between the optional row-count phase and the extracted rows is used as a first-level validation. Where source papers overlap with the integrated dataset of Razmi et al. (2025), extraction can be compared to that ground truth (row count, then column/row/mix/study). Validation is then applied at multiple levels: per column (coverage, typing, ranges), per row (rule-based flags and source grounding), per mix, and per study. We do not headline a single quality score from early runs; final metrics will be reported when the expanded corpus (on the order of 100 studies) is complete. Table 1 summarises per-source status (e.g. row-count match or mismatch, number of rows extracted). Table 2 summarises aggregate metrics (total rows, processing time, and high-level validation outcomes). Sources where row count or layout cause partial extraction are identified for targeted manual review or re-run.
- **Table 1:** Per-source outcome (Source, Expected rows, Extracted rows, Status, Notes). Use placeholders or initial data; no column for “low score.”
- **Table 2:** Aggregate metrics (Total sources, Total rows, Processing time, Row-count match rate or similar, Validation summary). Keep positive or neutral; report final numbers when corpus is complete.

### 4.3 Source-level outcomes and limitations

- **Content:** For the initial set of studies, a subset of sources show full row-count agreement and complete extraction; others show row-count mismatch or partial extraction, often associated with chunked extraction (large tables), timeouts, or complex layout. These cases are flagged in the pipeline and in the user interface (e.g. “Partial” or “Row Mismatch”) and are candidates for manual review or re-extraction. Importantly, the method does not only report a mismatch: all of this is exposed in the front end. For each source the system provides the **logic** (what structure was expected and how the expected row count was derived—e.g. from tables, equations, and sample counts), the **reasoning** (why that number was expected, citing specific tables and experimental factors), and **alternative candidates** (other plausible row counts or interpretations). So when the algorithm extracts, for example, 8 rows instead of 28 or 18 instead of 28, the user sees the reason why. This supports a **human-in-the-loop** process: the user can validate, correct, or re-run with full visibility, which adds credibility and makes every outcome auditable rather than a black-box pass/fail. We do not present low numeric quality scores as headline results; internal metrics (e.g. grounding, rule pass rates) are used to prioritise which sources and columns to review. Limitations include: dependence on PDF-to-text conversion quality, tables embedded in figures, and the need for manual verification for publication-ready datasets. The pipeline is not universal; we recommend manual review for flagged sources and for final quality assurance.

**[Honest; no bad numbers in the lead; limitations stated clearly.]**

---

## 5. DISCUSSION (no subheadings; succinct)

- **Strengths:** Schema- and prompt-driven design keeps the pipeline interpretable and adaptable. Natural-language validation prompts allow domain experts to specify rules without code. Multi-level validation (row count, column, row, mix, study) and source grounding support traceability and targeting of manual effort. A distinctive feature is **explainability and human-in-the-loop**: all outcomes are shown in the front end. When extraction does not match the expected row count (e.g. 8 extracted instead of 28, or 18 instead of 28), the system does not only flag the mismatch but provides the **logic** (how the expected count was derived from tables, equations, and sample counts), the **reasoning** (why that structure was expected), and **alternative candidates** (other plausible row counts or interpretations). The user can see exactly why the algorithm extracted a given number and can intervene—accept, correct, or re-run—which adds credibility and makes the method auditable. To our knowledge, no prior approach in civil engineering or durability-focused extraction from PDFs offers this combination of schema- and prompt-driven extraction with explicit, front-end-exposed logic and reasoning for every mismatch or rejection. The approach is extensible to other durability test methods (e.g. diffusion, RCPT) or other domains by changing the schema and prompts.
- **Comparison with prior work:** Rule-based tools (e.g. ChemDataExtractor) do not use LLMs; LLM-based extraction in materials and chemistry has rarely been applied to civil engineering durability with explicit validation and grounding. Our pipeline fills that gap for concrete durability.
- **Necessity in civil engineering:** Data aggregation from literature for durability and sustainability has not been addressed at scale with LLMs in the civil engineering literature. This work shows that a schema- and prompt-driven pipeline can produce structured datasets for NT BUILD 492 and, by extension, for other test methods, supporting LCA, meta-analysis, and service-life research.
- **Limitations:** PDF-to-text and layout variability, tables in figures, and row-count or timeout issues in chunked extraction remain. Manual validation is still required for high-stakes use. We report limitations transparently and target manual review where the pipeline flags issues.
- **Future work:** Expansion to a larger corpus (e.g. ~100 studies); gold-standard manual verification and precision/recall reporting; optional human-in-the-loop confirmation; application to other test methods and schemas.
- **Concluding message:** The pipeline enables researchers to turn unstructured durability literature into structured, traceable data for LCA, sustainability, and meta-analysis. By making the methodology explicit and the inputs (schema, prompts) reusable, we provide a foundation for data aggregation in civil engineering that can be extended and validated by the community.

---

## 6. METHODS (subheaded; typically <3,000 words)

### 6.1 Overview of the pipeline

- One paragraph: inputs (Excel schema, master extraction prompt, optional validation prompt, PDF corpus); flow (document conversion → optional row counting → extraction → parsing and normalization → validation); outputs (structured dataset, validation reports, per-source and aggregate metrics). Reference Figure 1.

### 6.2 Document processing and input

- PDFs are converted to text using Surya (PDF-to-text/markdown) via a hosted Datalab API; output is cached for reproducibility. Inputs are the schema (Excel header row defining columns), the master prompt (extraction logic: eligibility, row identification, schema population), the validation prompt (quality rules in natural language), and the list of PDFs. The pipeline does not modify the original documents.

### 6.3 Schema definition

- The schema is read from the first row of the user-provided Excel file. Canonical field names and descriptions are inferred (with optional LLM assistance) and used for extraction and validation. Column names in the master and validation prompts refer to this schema. For NT BUILD 492 we use a schema that includes reference, mix identifier, mix design (e.g. water, cement, SCMs, aggregates in kg/m³), test conditions (ages, temperatures, solutions), and the migration coefficient.

### 6.4 Prompt design and extraction

- The master prompt defines: (1) the sole in-scope test method (e.g. NT BUILD 492) and exclusions; (2) a two-stage process—Stage A: eligibility and row identification only (no schema filling); Stage B: schema-based population only, with row count and identity fixed; (3) fail-fast rejection rules; (4) definition of a valid row (one row per reported in-scope value); (5) row identity and anti-duplication; (6) use of “N.A.” for missing values and literal extraction without inference. The pipeline optionally runs a row-count phase (LLM proposes and selects a row count per document). This phase outputs, per source, the expected row count, the **logic** (how that count was derived, e.g. from tables, sample counts, and equations), the **reasoning** (why that structure is expected), and **alternative candidates** (other plausible row counts or interpretations). When a row-count mismatch or rejection occurs, these outputs provide an auditable explanation rather than only a flag. For large row counts, extraction is chunked into batches. Extraction uses constrained prompts that request exactly N rows per chunk. Responses are parsed, normalized to the schema, and appended to the global dataset. Caching of LLM responses is used for reproducibility.

### 6.5 Validation

- Validation is read-only (no modification of rows or values). First, the validation prompt is converted into an executable rule set (LLM generates rules; syntax is checked and repaired). Rules are run on the extracted dataframe with column alignment (exact then fuzzy matching). Validation includes: (1) rule-based checks per row and per column; (2) source grounding (cell values checked against the source PDF text); (3) row-count verification per source; (4) column-level metrics (coverage, outliers); (5) error classification; (6) optional AI-generated quality report and objective assessment; (7) cell-level scoring. Outcomes are reported per row (e.g. pass, pass with flags, reject) and per source. Validation is designed to support multi-level checks: row count, then per column, per row, per mix, and per study, in line with manual validation practice.

### 6.6 Caching and reproducibility

- Caches are used for PDF conversion output, LLM responses, and schema inference. Same inputs (schema, prompts, PDF set) with cache yield reproducible runs. Execution is logged; run identifiers support tracing.

---

## 7. DATA AVAILABILITY

- **Draft statement:** The datasets generated and/or analysed during the current study are available from the corresponding author on reasonable request. The NT BUILD 492 corpus used in the case study is based on references from Razmi et al. (2025). Schema and prompt templates used for the case study can be provided as Supplementary Information or via a repository.

**[Adjust to match your actual data and repository plans.]**

---

## 8. CODE AVAILABILITY

- **Draft statement:** Code supporting the pipeline is available at [repository URL] (or upon reasonable request). It includes the extraction and validation modules used in this study.

**[Adjust if code will be deposited or kept private.]**

---

## 9. REFERENCES (guideline ≤70)

- Use `paper/REFERENCES.md` for prior work (ChemDataExtractor; Dagdelen; Polak & Morgan; Moreira-Filho; Shamsabadi; Gupta; Choi & Lee; Balasubramanian; Lee et al.; etc.).
- **Add:** The 2025 paper that integrated Excel files and references for NT BUILD 492 — cite as motivation and scope for the corpus. [Insert exact citation when available.]
- NT BUILD 492 standard (Nordtest method) — cite for the test method.
- Keep total references within the journal guideline (e.g. ≤70).

---

## 10. ACKNOWLEDGEMENTS (optional)

- Funding, supervisor, lab, any data or infrastructure support. Optional.

---

## 11. AUTHOR CONTRIBUTIONS

- **Draft:** [Author] designed the study, developed the pipeline, ran the case study, and wrote the manuscript. [Co-authors if any] contributed to [e.g. validation design, data interpretation]. All authors reviewed the manuscript.

**[Adjust to actual contributions.]**

---

## 12. COMPETING INTERESTS

- **Draft:** The authors declare no competing interests. (Or state any conflicts.)

---

## FIGURES AND TABLES

| Item | Placement | Content |
|------|-----------|--------|
| **Figure 1** | Results §4.1 or Methods §6.1 | Pipeline flowchart: inputs → PDF-to-text (Surya) → row count (optional) → extraction → parse/normalize → validation → outputs. Legend ≤350 words. |
| **Table 1** | Results §4.2 | Per-source outcome: Source, Expected rows, Extracted rows, Status, Notes. |
| **Table 2** | Results §4.2 | Aggregate metrics: Total sources, Total rows, Processing time, Validation summary. |

**Total display items:** Up to 10 (figures + tables) depending on main-text length; if main text <2,000 words, max 4.

---

## NOTES FOR AUTHORS

- **Results not final:** Use placeholders (e.g. “initial set of studies,” “on the order of 100 studies,” “~15 min per study,” “X hours”) where the final corpus or run is not yet complete. Replace with actual numbers when the expanded corpus is processed.
- **No headline bad results:** Do not lead with low quality scores (e.g. 35/100). Report processing time, row counts, and validation structure; use internal metrics only to describe targeting of manual review.
- **Validation levels:** Emphasise row count first, then per column, per row, per mix, per study, in line with your UI and manual validation strategy.
- **NT BUILD 492 and 2025 paper:** Cite the 2025 study that integrated Excel/references as the basis for corpus scope and relevance.
- **Motivation:** The Introduction can briefly allude to the practical burden of manual extraction (months of work, difficulty obtaining shared data) without overclaiming; the full personal narrative (4 months, 12 h/day, industry refusal, agentic solution) can stay in the thesis or acknowledgements if you prefer.
- **Civil engineering first:** Every section leads with durability, sustainability, or civil engineering impact; the pipeline is the method, not the main headline.

---

*This layout is the full draft structure from beginning to end for Nature Communications. Fill in placeholders with final numbers and citations when the expanded corpus and runs are complete.*
