# Manuscript Layout: From Unstructured Literature to Reliable Concrete Durability Data

**Structured outline for Nature Communications / Nature.**  
Section order and rules follow Nature Communications (Results before Methods; abstract phrasing; word limits).  
See **`NATURE_LAYOUT.md`** for full journal requirements and checklist.

---

## Full Section Layout (Nature Communications order)

```
1. Title                    (max 15 words; no punctuation or puns)
2. Abstract                 (max 200 words; ends with "Here we …" or "In this work we …")
3. Introduction             (no subheadings; final paragraph previews results)
4. Results                  (subheaded; subheadings ≤60 characters; no numbering)
5. Discussion               (no subheadings; succinct; includes concluding message)
6. Methods                  (subheaded; typically <3,000 words)
7. Data availability
8. Code availability        (if applicable)
9. References               (guideline: ≤70)
10. Acknowledgements        (optional)
11. Author contributions
12. Competing interests
Supplementary Information   (optional)
```

**Word limits:** Main text (excl. Abstract, Methods, References, legends) ideally ≤5,000 words. Figure legends ≤350 words each. Display items: up to 10 (figures + tables); if main text <2,000 words, max 4.

---

## Detailed layout (with short content prompts)

### 1. Title
- Max **15 words**; no punctuation or puns.

### 2. Abstract (max 200 words)
- **Background (2–3 sentences):** Structured durability data needed; manual extraction doesn’t scale; gap in civil/durability.
- **Approach (1–2 sentences):** Pipeline (schema + instructions → PDFs → OCR → LLM → validation + grounding).
- **Results (1–2 sentences):** Case study (NT BUILD 492); [X] refs, [Y] processed; pass rate, grounding; brief limitations.
- **Final sentence (required):** Must start **“Here we show …”** or **“In this work we …”** – major results and implications in present tense. No references, abbreviations or acronyms.

### 3. Introduction (no subheadings)
- **Para 1:** Problem – unstructured literature; manual extraction expensive and limiting.
- **Para 2:** Domain and need – durability data for LCA, service-life, ML; scarcity of machine-readable databases.
- **Para 3:** Prior work – rule-based (e.g. ChemDataExtractor); LLM-based extraction (Dagdelen, Polak, Moreira-Filho, Gupta, Choi & Lee); gap in civil/durability + validation + grounding.
- **Para 4:** “In this work we present …” / “Here we show …” – pipeline and scope (PDF module).
- **Para 5:** Goal and case study – reliable, traceable datasets; evaluation on NT BUILD 492; preview of main results.

### 4. Results (subheaded; each subheading ≤60 characters; no numbering)
- **Subheading 1** (e.g. *Pipeline and case study setup*)  
  - Figure 1; NT BUILD 492 dataset, schema, instructions, validation config, LLM(s).

- **Subheading 2** (e.g. *Extraction and validation performance*)  
  - **Table 1** – Per-source outcome (source, status, rows, pass rate, grounding).  
  - **Table 2** – Aggregate metrics (total rows, accepted, pass rate, grounding, mismatches).  
  - **Table 3** (optional) – Per-rule or per-entity performance.

- **Subheading 3** (e.g. *Source-level outcomes and limitations*)  
  - One or two workflow examples (excerpt → extracted row(s) → validation).  
  - Problematic cases (e.g. five papers): causes (tables in figures, layout, OCR, units); pipeline not universal; need for manual review where appropriate.

### 5. Discussion (no subheadings; succinct)
- Strengths (schema-driven, natural-language validation, source grounding, multi-phase validation).
- Comparison with prior work (rule-based, LLM-only; civil/durability focus).
- Transferability (other durability tests, schemas, validation configs).
- Limitations (OCR, layout, figures; link to Results).
- Future work (benchmarks, human-in-the-loop, multimodal, LCA integration).
- **Concluding message** (pipeline enables systematic synthesis for LCA, service-life, sustainability; extensibility).

### 6. Methods (subheaded; typically <3,000 words)
- **6.1 Overview of the pipeline** – One paragraph + Figure 1 (if not in Results).
- **6.2 Document processing and input** – Inputs (PDF folder, Excel, instructions, validation); PDF to text (Surya OCR; caching).
- **6.3 Schema definition** – Excel headers + instructions → canonical fields and descriptions; domain context.
- **6.4 Prompt design and extraction** – Instructions; initial and constrained prompts; row-count phase (optional); LLM call, parsing, normalization, retry.
- **6.5 Validation** – Rule-based (pre-built or LLM-generated); enhanced (grounding, row-count, metrics, error classification, AI report); outputs.
- **6.6 Caching and reproducibility** – Caches; execution ID / logging if applicable.

### 7. Data availability
- Statement as required by Nature Communications.

### 8. Code availability
- If applicable (schema, prompts, code, or repository).

### 9. References
- Journal style; guideline ≤70. Use `paper/REFERENCES.md`.

### 10. Acknowledgements
- Optional.

### 11. Author contributions
- Required.

### 12. Competing interests
- Required.

### Supplementary Information (optional)
- Full schema; sample prompts; full rule list; extra tables or figures.

---

## Visual summary (Nature Communications order)

| Section | Rules | Main content |
|--------|--------|--------------|
| **Title** | ≤15 words | — |
| **Abstract** | ≤200 words; ends “Here we …” / “In this work we …” | Background → approach → results → conclusion |
| **Introduction** | No subheadings | Problem → domain → prior work → we present → goal |
| **Results** | Subheaded (≤60 chars); no numbering | Setup → performance (Tables 1–3) → examples & limitations |
| **Discussion** | No subheadings; succinct | Strengths → comparison → transferability → limitations → future → conclusion |
| **Methods** | Subheaded; <3,000 words | Overview → Document processing → Schema → Prompts → Validation → Caching |
| **Back matter** | — | Data availability; Code availability; References; Acknowledgements; Author contributions; Competing interests |

---

## Figures and tables

| Item | Place in layout |
|------|------------------|
| **Figure 1** | Results (first subheading) or Methods §6.1 |
| **Table 1** | Results (second subheading) – per-source outcome |
| **Table 2** | Results (second subheading) – aggregate metrics |
| **Table 3** | Results (optional) – per-rule/entity |

Figure legends: max **350 words** each. Total display items: up to **10** (or max **4** if main text <2,000 words).

---

*Use this layout for Nature Communications. For full requirements and checklist see `NATURE_LAYOUT.md`.*
