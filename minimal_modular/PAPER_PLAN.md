# Research Paper Plan: From Unstructured Literature to Reliable Concrete Durability Data

**Target journals:** Nature Communications / Nature (primary) → Automation in Construction, Civil and Infrastructure Engineering (fallback)  
**Scope — PDF module only:** The paper focuses exclusively on the **PDF extraction** workflow (upload PDFs + Excel schema + optional prompts → extraction → validation). We do **not** include Web Search, Manual Links, Deep Search, or other app features.  
**Validation case study:** NT BUILD 492 chloride migration tests (~140 references, ~14–15 processed, ~10 near-perfect)

---

## 1. Project File Inventory & Purpose

### 1.1 Core Extraction Pipeline

| File | Purpose | Paper relevance |
|------|---------|-----------------|
| `extract.py` | Main CLI entry point; orchestrates schema loading, PDF discovery, extraction, validation | **Methodology** – overall pipeline description |
| `schema_inference.py` | Loads Excel headers → LLM infers canonical field names + descriptions | **Methodology** – schema definition |
| `pdf_converter.py` | PDF → text via Surya OCR (Datalab API) | **Methodology** – document preprocessing |
| `prompt_builder.py` | Builds extraction prompts: `SYSTEM_PROMPT`, `CONSTRAINED_SYSTEM_PROMPT`, `synthesize_extraction_prompt`, `synthesize_constrained_extraction_prompt` | **Methodology** – prompt design (initial + constrained) |
| `llm_client.py` | Multi-provider LLM client (OpenAI, Gemini, Anthropic, DeepSeek) with caching | **Techniques** – LLM usage |
| `response_parser.py` | Parses LLM JSON response, handles early rejection | **Methodology** – output parsing |
| `normalizer.py` | Normalizes entries, prunes empty rows, aligns to schema | **Methodology** – data normalization |
| `row_counter.py` | Pre-extraction phase: LLM proposes multiple row-count candidates, picks winner | **Methodology** – row-count gating (optional) |
| `retry_orchestrator.py` | Retry loop with validation feedback when extraction fails validation | **Methodology** – quality assurance |

### 1.2 Validation System

| File | Purpose | Paper relevance |
|------|---------|-----------------|
| `generate_validation_config.py` | Natural language → executable validation rules (LLM-generated Python expressions) | **Methodology** – validation prompt logic |
| `validation/rule_engine.py` | Executes validation rules on dataframes | **Methodology** – rule execution |
| `validation/rule_types.py` | Rule dataclasses, ValidationConfig, ValidationReport | Supporting |
| `validation/rule_library.py` | Physics-based rules (NT BUILD 492), statistical rules | **Validation** – domain rules |
| `validation/generic_evaluator.py` | Safe expression evaluation | Supporting |
| `validation/column_alignment.py` | Fuzzy matching of column names (exact, fuzzy, LLM fallback) | **Methodology** – robustness |
| `validation/enhanced_validation.py` | Orchestrates: rule-based + source grounding + row count + column metrics + error classification + AI report | **Validation** – multi-phase validation |
| `validation/source_grounding.py` | Checks if extracted values exist in source PDFs | **Validation** – traceability |
| `validation/hallucination_detection.py` | Detects potential LLM hallucinations | **Validation** – quality |
| `validation/objective_assessment.py` | Objective assessment report | **Validation** – metrics |
| `validation/cell_scoring.py` | Cell-level scoring | **Validation** – granular metrics |
| `validation/configs/nt_build_492.json` | NT BUILD 492 validation config (physics, schema, statistical rules) | **Validation** – case study config |

### 1.3 Supporting Modules

| File | Purpose | Paper relevance |
|------|---------|-----------------|
| `cache_utils.py` | Caching for Surya, LLM, schema | **Methodology** – reproducibility, cost |
| `validation_feedback.py` | Generates feedback for retry when validation fails | **Methodology** – iterative refinement |
| `csv_utils.py`, `config.py` | Utilities, configuration | Supporting |

### 1.4 Data Flow (for paper figure)

```
Excel Schema + Instructions → Schema Inference (LLM)
                                    ↓
PDFs (zip/folder) → Surya OCR → Text
                                    ↓
[Optional] Row Counting Phase (LLM) → Reject or constrain row count
                                    ↓
Extraction Prompt (schema + instructions + text) → LLM → JSON
                                    ↓
Parse → Normalize → Align to schema
                                    ↓
Validation Config (from text or pre-built) → Rule Engine + Enhanced Validation
                                    ↓
validated_data.json / validated_data.csv → Downstream use (ML, LCA, optimization)
```

---

## 2. Paper Structure & Content Plan

**Structure inspired by reference papers:** The **modern LLM-based extraction papers** you provided (Dagdelen et al., Polak & Morgan, Moreira-Filho et al., Balasubramanian et al., Shamsabadi et al., Gupta et al., Choi & Lee, etc.) were used as **structural templates**. ChemDataExtractor (2016) is cited as prior rule-based/NLP work but is **not** the section template (it is outdated and NLP-focused). See **`paper/PAPER_STRUCTURE_INSPIRED.md`** for the full section-by-section outline drawn from those papers: structured Abstract → Introduction → Materials and Methods (or Methods at end for Nat Commun) → Results (case study tables, examples, limitations) → Discussion → Conclusions → back matter. Use that document as the skeleton for the manuscript.

### 2.1 Title Options

1. **From Unstructured Literature to Reliable Concrete Durability Data** *(recommended – clear, civil-engineering focused)*  
2. From Unstructured Data to Reliable Durability Concrete Data  
3. LLM-Assisted Extraction of Chloride Migration Data from Scientific Literature: A Schema-Driven Approach

### 2.2 Abstract (~250 words)

- **Problem:** Manual extraction of durability data (e.g. NT BUILD 492) from papers is slow, error-prone, and limits large-scale analysis.
- **Solution:** Schema-driven LLM extraction with prompt-guided validation.
- **Method:** Prompt + Excel schema → PDFs → OCR → LLM extraction → validation (rule-based + source grounding).
- **Results:** Case study on ~140 migration-test references; ~10/14–15 near-perfect extraction; discussion of limitations.
- **Impact:** Enables systematic data synthesis for LCA, ML, and durability modelling.

### 2.3 Introduction

- **Motivation:** Durability and sustainability in civil engineering; need for structured data from literature.
- **Gap:** Lack of reliable, automated extraction tools for domain-specific durability data.
- **Contribution:** (1) Schema-driven extraction pipeline; (2) prompt-guided validation; (3) NT BUILD 492 case study.
- **Scope:** PDF extraction only; no Deep Search or other app features.
- **Audience:** Civil engineers, not primarily computer scientists.

### 2.4 Literature Review

- **Durability data in concrete research:** NT BUILD 492, chloride migration, data availability.
- **Rule-based and grammar-based extraction:** Swain & Cole (2016) ChemDataExtractor – chemical/materials from text, tables, captions; document-level resolution; benchmark for “traditional” pipeline.
- **LLMs for scientific data extraction:** Dagdelen et al. (2024), Polak & Morgan (2024), Shamsabadi et al. (2024), Moreira-Filho et al. (2025); structured output, prompt engineering, conversational verification.
- **Materials / domain-specific:** Ning et al. (tool comparison), Gupta et al. (polymers), Choi & Lee (materials MLP); position your work in civil/durability.
- **Validation and quality assurance:** Polak & Morgan (follow-up prompts), Balasubramanian et al. (human-level accuracy), source grounding in your pipeline.
- **Full list and citation order:** See `paper/REFERENCES.md`.

### 2.5 Methodology

#### 2.5.1 Overall Pipeline

- Inputs: Excel schema (headers = fields), extraction instructions, validation requirements (text or config), PDF folder.
- Stages: Schema inference → PDF discovery → OCR → [optional] row counting → extraction → normalization → validation → output.

#### 2.5.2 Schema Definition

- Excel headers → canonical field names + descriptions via LLM.
- Domain context: concrete mix design, chloride migration (NT BUILD 492).

#### 2.5.3 Prompt Design

- **Initial extraction prompt:** Schema + instructions + source text.
- **Constrained prompt:** When row counting is used – exact row count, no more, no less.
- **Validation prompt:** Natural language requirements → executable Python expressions.

#### 2.5.4 Extraction Flow

- OCR: Surya (Datalab API).
- LLM: Multi-provider (Gemini, OpenAI, etc.).
- Optional row-count gating: multi-candidate → winner selection → reject or constrain.
- Chunked extraction for large row counts.
- Retry with validation feedback.

#### 2.5.5 Validation

- **Rule-based:** Physics (e.g. binder total, w/b range), schema (completeness), statistics (outliers).
- **Prompt-guided:** Natural language → LLM-generated rules → syntax validation, auto-repair.
- **Enhanced:** Source grounding, row-count checks, column metrics, error classification, AI report.

### 2.6 Techniques & Implementation

- **LLMs used:** Gemini (primary), OpenAI (fallback), others as configured.
- **Caching:** Surya, LLM, schema – for reproducibility and cost.
- **Column alignment:** Exact, fuzzy, LLM fallback.
- **Zero-tolerance expression validation:** Seven-layer guard for generated rules.

### 2.7 Validation & Results

- **Case study:** NT BUILD 492 chloride migration tests.
- **Dataset:** ~140 references; ~14–15 processed; ~10 near-perfect.
- **Metrics:** Pass rate, grounding score, row-count accuracy, error breakdown.
- **Limitations:** The ~5 problematic extractions – causes (format, tables in figures, OCR quality, etc.).

### 2.8 Discussion

- **Strengths:** Schema-driven, domain-agnostic validation design, traceability via source grounding.
- **Limitations:** OCR quality, complex layouts, figures, language.
- **Future work:** Broader durability tests, multi-language support, human-in-the-loop.

### 2.9 Conclusion

- Summary of contribution.
- Emphasis on civil engineering applications: LCA, ML, durability modelling.

### 2.10 References

- **Cambridge (primary precedent):** Swain, M. C., & Cole, J. M. (2016). ChemDataExtractor: A Toolkit for Automated Extraction of Chemical Information from the Scientific Literature. *J. Chem. Inf. Model.*, 56(10), 1894–1904. https://doi.org/10.1021/acs.jcim.6b00207  
- **Full literature list:** See `paper/REFERENCES.md` (ChemDataExtractor; WIREs 2025 Moreira-Filho et al.; EACL 2024 Shamsabadi et al.; Nature Commun. Dagdelen et al., Polak & Morgan; Commun. Mater. Gupta et al., Choi & Lee; pathology/prompt-engineering papers; SDP 2025 Data Gatherer; survey by Mustapha).
- NT BUILD 492 standard.
- LLM and OCR references.
- Durability and LCA literature.

---

## 3. Civil Engineering Framing (Committee Feedback)

To address “this is software/CS”:

1. **Lead with the problem:** Durability data scarcity, manual extraction burden, impact on LCA and sustainability.
2. **Position the tool:** Enabler for civil engineering research, not a CS contribution per se.
3. **Emphasize domain:** NT BUILD 492, chloride migration, concrete durability.
4. **Downplay implementation:** Brief technical description; focus on workflow and validation.
5. **Highlight applications:** LCA, service-life prediction, optimization, ML for durability.
6. **Use civil engineering terminology:** Mix design, w/b ratio, Dnssm, migration coefficient, etc.

---

## 4. Questions for You

1. **Cambridge paper:** Captured as Swain & Cole (2016), ChemDataExtractor, *J. Chem. Inf. Model.* Full details and all other literature-review refs are in `paper/REFERENCES.md`.

2. **Exact validation numbers:** For the 14–15 processed papers, do you have exact counts for: (a) perfect, (b) partial, (c) failed? This will strengthen the Results section.

3. **The 5 problematic cases:** What went wrong (e.g. tables in figures, OCR, layout, units)? A short table would help the Limitations section.

4. **LLM used in case study:** Which model(s) did you use for the migration-test runs (e.g. Gemini 2.5 Pro)?

5. **Row counting:** Was `--enable-row-counting` used for the migration case study? If yes, we should describe it; if no, we can keep it as optional.

6. **Validation config:** For the case study, did you use `nt_build_492.json` or `--validation-text`? Or both?

7. **Reproducibility:** Are you planning to share schema, prompts, and a subset of data (anonymized if needed) for reproducibility?

8. **Co-authorship:** Will the software engineer be a co-author? If so, how should contributions be described?

---

## 5. Next Steps

1. Answer the questions above.  
2. Share the Cambridge paper reference (or PDF path).  
3. Create a `paper/` folder with: `manuscript.md`, `figures/`, `tables/`.  
4. Draft Abstract and Introduction (I can help).  
5. Iterate on Methodology and Results using this plan.

---

*Generated from project analysis – February 2025*
