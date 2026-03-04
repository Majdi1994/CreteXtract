# Showing the Paper’s Success and Tying It to Your Research

This doc is only in `paper/`. It does not modify any code.

You use **four inputs** for the validation study: an **Excel schema**, a **master instruction prompt** (extraction instructions), a **validation logic prompt** (quality rules in natural language), and a **ZIP of PDFs** (corpus). The paper describes the **overall process**—no need to name specific files.

Below: how to **describe the process in the paper**, how to **show success in the best way**, and how to **tie everything to your research area** (concrete durability, chloride migration, LCA, sustainability, civil engineering).

---

## 1. Your Inputs (for Methods)

### Schema (Excel)

- **What it is:** An Excel file whose first row holds column headers; the pipeline infers canonical field names and descriptions (optionally with LLM) and uses them to constrain and normalize extracted data.
- **Where it fits:** Loaded at the start; defines which fields to extract and how they are named. The validation logic and rule engine refer to these same column names.
- **In the paper:**  
  *“We provide an Excel schema that defines the target columns (e.g. mix design, curing, chloride migration coefficient, test age). The pipeline infers canonical field names and descriptions from the schema and uses them for extraction and validation. ”*  
  You can add: *“The schema is provided in Supplementary Information.”*

### Master Instruction prompt (MIP)

- **What it is:** The main instructions that tell the LLM *what* to extract and *how* (e.g. focus on NT BUILD 492 migration tables, mix design, curing, Dnssm, etc.).
- **Where it fits:** Fed into the extraction prompt (with schema + PDF text). Used for every PDF.
- **In the paper:**  
  *“We provide a master instruction prompt that defines the extraction task (e.g. target tables, units, and reporting conventions for NT BUILD 492 chloride migration data). This prompt is combined with the schema and the source text for each PDF and sent to the LLM.”*  
  You can add: *“The instruction set is provided in Supplementary Information.”* (Or paste a short excerpt in Methods if the journal allows.)

### Validation logic prompt (VLP)

- **What it is:** Natural-language description of validation rules (e.g. “water–binder ratio in range X–Y”, “binder total = cement + SCMs”, “Dnssm in expected range”).
- **Where it fits:** Passed to the pipeline as `--validation-text`; the LLM turns it into a validation config (rules); the rule engine runs on the extracted data.
- **In the paper:**  
  *“We provide a validation logic prompt that describes the quality rules in natural language (e.g. ranges, consistency checks, and domain constraints for concrete durability data). The pipeline converts this description into an executable validation config via an LLM, then runs the rules on the extracted dataset.”*  
  Again, you can offer the full prompt in Supplementary Information.

### ZIP of PDFs

- **In the paper:**  
  *“Inputs are an Excel schema (column definitions), a master instruction prompt (extraction task), an optional validation logic prompt (quality rules), and a set of PDF articles. In our case study we use one schema, one master instruction prompt, one validation logic prompt, and a corpus of NT BUILD 492 chloride migration studies (provided as a ZIP of PDFs).”*

This keeps the **overall process** clear and reproducible—no file names in the paper.

---

## 2. Showing Success in the Best Way

Lead with what is **measurable and defensible**:

| Angle | How to show it |
|-------|-----------------|
| **Pipeline time** | “We process N studies in approximately X hours (~15 min per study).” Report N and X when your corpus is final. |
| **Reproducibility** | “The pipeline is deterministic given the same schema, master instruction prompt, validation logic prompt, and PDF set; caching of OCR and LLM responses ensures repeatable runs.” |
| **Case study scope** | “We evaluate on a corpus of NT BUILD 492 chloride migration references (N papers), using a single schema, one master instruction prompt, and one validation logic prompt.” |
| **Validation as QA** | “Validation is two-layer: (1) rules generated from the validation logic prompt, and (2) enhanced checks (source grounding, row-count verification, column metrics, error classification). Together they identify sources and columns for manual review.” |
| **Chunked extraction** | “For papers where row counting indicates many rows, we use chunked extraction; sources still showing row-count mismatch (Partial / Row Mismatch) are flagged for re-run or manual review.” |

Avoid headlining low scores (e.g. 35/100); report the **final** quality/grounding/table score when all papers for the case study are ready. If you do a gold-standard check (manual verification of a subset), one precision/recall table in Results will strengthen the paper a lot.

---

## 3. Tying Everything to Your Research Area

Your area: **civil engineering, concrete durability and sustainability**, turning **unstructured literature** into **reliable durability data** (e.g. chloride migration, NT BUILD 492) for **LCA, meta-analysis, and sustainability**.

Use this framing in every section:

### Abstract (short, research-led)

- **Problem:** Durability data (e.g. chloride migration coefficients, mix design, curing) are locked in PDF tables; manual extraction does not scale and hinders systematic reviews, meta-analyses, and LCA.
- **Gap:** Lack of reproducible, schema-driven tools to turn this literature into structured datasets for the durability and sustainability community.
- **Your work:** A pipeline that takes a schema, a master instruction prompt, an optional validation logic prompt, and PDFs; uses an LLM for extraction and for generating validation rules; and runs source-grounded and rule-based validation.
- **Case study:** NT BUILD 492 chloride migration studies (N papers); processing time ~X hours.
- **End sentence (Nature Commun style):** “Here we show that [e.g. the pipeline extracts structured durability data from N papers in X hours and identifies extraction issues for targeted manual review].”

### Introduction (research-first)

- Open with **why durability data matter**: service-life prediction, LCA, sustainability, codes.
- Then **why literature is underused**: data in tables in PDFs; manual extraction is slow and inconsistent.
- Then **what is needed**: reproducible, schema-driven extraction that respects domain (e.g. NT BUILD 492, units, w/b, binder composition).
- **Your contribution:** A pipeline that combines a **master instruction prompt** (to steer extraction) and a **validation logic prompt** (to express quality rules in natural language), plus enhanced validation, so that durability researchers can assemble datasets from PDF corpora and target manual effort where it matters.

### Results (success + limitations)

- **Corpus:** “We applied the pipeline to N NT BUILD 492 chloride migration studies (ZIP of PDFs), using one schema, one master instruction prompt, and one validation logic prompt.”
- **Time:** “Full processing completed in approximately X hours.”
- **Outcomes:** Table of sources, status (e.g. match / partial / row mismatch), extracted vs expected rows; final quality/grounding score when ready.
- **Limitations:** Short subsection on sources with row-count or layout issues; state that these are flagged for manual review.

### Discussion (impact in your field)

- **For durability research:** “Structured chloride migration data (NT BUILD 492) are essential for meta-analysis, model calibration, and service-life studies; our pipeline enables researchers to build such datasets from existing literature without manual extraction of every table.”
- **For LCA and sustainability:** “Consistent extraction of mix design and performance data supports LCA and sustainability assessments of concrete; the same master instruction and validation logic can be adapted to other test methods or schemas.”
- **For practice:** “Engineers and reviewers can run the pipeline on their own PDF sets (schema, extraction instructions, optional validation logic prompt, and PDF corpus) and use validation outputs to focus manual checks.”

---

## 4. One-Page Cheat Sheet for the Paper

- **Inputs (process, not file names):** An **Excel schema** (column definitions); a **master instruction prompt** (extraction task); an optional **validation logic prompt** (quality rules in natural language); a **ZIP of PDFs** (corpus).
- **Schema:** Defines target columns; pipeline infers field names/descriptions and uses them for extraction and validation.
- **Master instruction prompt:** Drives *what* and *how* to extract (e.g. NT BUILD 492 migration tables, units, reporting conventions).
- **Validation logic prompt:** Describes validation rules in natural language; pipeline turns it into executable rules and runs them on extracted data.
- **Success:** Quantified pipeline time (N studies, X hours), reproducibility (same inputs → same outputs with cache), case study (N papers), validation as QA (rules + enhanced checks), and final score when corpus is ready.
- **Research link:** Concrete durability, chloride migration, NT BUILD 492, LCA, meta-analysis, sustainability, civil engineering—frame every section so the reader sees the problem, the tool, and the impact in *your* field.

---

## 5. Your actual files (for your records only — not for the paper)

- **Schema:** `Migration_Schema.xlsx` (your path: under “Migration\Extraction Module\Run 1\Run 1\”).
- **Master Instruction prompt:** `Migration_MIP.txt` (same folder).
- **Validation logic prompt:** `Migration_VLP.txt` (same folder).
- **PDFs:** ZIP of NT BUILD 492 / migration studies.

**In the paper:** describe the overall process only (schema, master instruction prompt, validation logic prompt, PDF corpus). No need to name specific files or paths. Optionally you can say “we provide a schema, a master instruction prompt, and a validation logic prompt (Supplementary Information) and a corpus of N PDFs (ZIP).”

---

All of this stays in `paper/` and does not change any code. Use the wording above as a base and adjust with your actual N, X, and final metrics when the full corpus is ready.
