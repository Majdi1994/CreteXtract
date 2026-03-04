# Final Document Structure — Nature Communications

**Manuscript:** A method for extracting chloride migration data from literature for durability and sustainability  
**Target:** Nature Communications | Main text ≤ 8,000 words; total ≤ 12,000 words (incl. references)

This is the definitive structure. Follow this order and checklist when filling and submitting.

---

## 1. Full section map (in order)

```
TITLE
  └─ One line

ABSTRACT
  └─ Single paragraph, ~200 words, "Here we show" closing

INTRODUCTION
  └─ Paragraph 1: Problem (durability data locked in PDFs; manual extraction doesn’t scale)
  └─ Paragraph 2: Need (structured data for LCA, meta-analysis, models)
  └─ Paragraph 3: Prior work (NER, ChemDataExtractor, materials extraction)
  └─ Paragraph 4: LLMs and NERRE (GPT, Gemini, seq2seq extraction)
  └─ Paragraph 5: Gap (no pipeline in civil eng. with schema + validation + grounding)
  └─ Paragraph 6: This work (method + pipeline summary)
  └─ Paragraph 7: Case study (NT BUILD 492, Razmi et al. ground truth, "Here we show")

METHODS
  ├─ Overview of the pipeline ..................... [Fig 1]
  ├─ Document processing and input
  ├─ Schema definition and task design ............. [Table 3] [Fig 3]
  ├─ Prompt design and extraction ................. [Fig 4] [Fig 5]
  ├─ LLM fine-tuning and inference details
  ├─ Validation ................................... [Table 5] [Fig 6]
  ├─ Datasets
  ├─ Evaluation criteria
  ├─ Caching and reproducibility
  └─ Comparison baselines

RESULTS
  ├─ Pipeline and case study setup
  ├─ Extraction and validation performance ......... [Table 1] [Table 2] [Table 6] [Fig 9] [Table 7]
  ├─ Effect of row-count gating and constrained extraction
  ├─ Source-level outcomes and human-in-the-loop .... [Fig 8]
  └─ Comparison with baseline methods .............. [Table 4] [Fig 7]

DISCUSSION
  └─ Strengths (schema/prompt, validation, explainability, extensibility)
  └─ Prior work comparison (ChemDataExtractor, LLM NERRE)
  └─ Accessibility (web tool, non-technical users)
  └─ Human-in-the-loop ............................ [Fig 2]
  └─ Limitations (parsing, token limit, hallucination, API vs self-hosted)
  └─ Future work
  └─ Conclusion

DATA AVAILABILITY
CODE AVAILABILITY
REFERENCES
```

---

## 2. Figures (9) — in order of first mention

| #   | Location        | Caption / content |
|-----|-----------------|-------------------|
| 1   | Methods         | Pipeline flowchart: inputs → PDF-to-text → schema → row counting → extraction → parse → validation → outputs |
| 2   | Discussion      | Human-in-the-loop workflow: extraction → review with logic/reasoning → correction/re-run → validation |
| 3   | Methods         | Schema structure and hierarchical relationships (mix vs row-level fields) |
| 4   | Methods         | Open vs constrained extraction prompts |
| 5   | Methods         | Row-count phase: candidates → winner → reasoning → storage |
| 6   | Methods         | Multi-level validation workflow (row count → column → row → mix → study) |
| 7   | Results         | Performance comparison chart (rule-based, BERT-NER, LLM) |
| 8   | Results         | Example explainability output for row-count mismatch |
| 9   | Results         | Per-column precision/recall by field |

---

## 3. Tables (7) — in order of first mention

| #   | Location | Purpose |
|-----|----------|---------|
| 1   | Results  | Per-source extraction outcome (Source, Expected rows, Extracted rows, Status, Notes) |
| 2   | Results  | Aggregate metrics (sources, rows, time, match rate, validation pass rate, grounding) |
| 3   | Methods  | NT BUILD 492 schema fields and definitions (filled) |
| 4   | Results  | Comparison of extraction methods (rule-based, BERT-NER, LLM) |
| 5   | Methods  | Validation prompt examples and generated rules (filled) |
| 6   | Results  | Per-column performance (Precision, Recall, F1, error types) |
| 7   | Results  | Error analysis (error type, count, %, fields, mitigation) |

---

## 4. Back matter (fixed order)

1. **Data availability** — Datasets on request; corpus from Razmi et al.; schema/prompts via web tool or SI.  
2. **Code availability** — Free web-based tool at [website URL]; code on request.  
3. **References** — Numbered, ≤70, Nature style.

---

## 5. Submission checklist

- [ ] All [PLACEHOLDER] in Results and Methods replaced with real numbers  
- [ ] Table 1: one row per source (or representative sample)  
- [ ] Table 2: aggregate row filled  
- [ ] Table 4: three rows (rule-based, BERT-NER, LLM) filled  
- [ ] Table 6: per-column metrics filled  
- [ ] Table 7: error counts and percentages filled  
- [ ] Figures 1–9 drawn and inserted at the locations above  
- [ ] References section populated and cited in text  
- [ ] [website URL] set in Code Availability  
- [ ] Word count: main text ≤ 8,000; total ≤ 12,000  
- [ ] Proofread

---

## 6. File to submit

Use **MANUSCRIPT_DRAFT.md** (or its export to Word/PDF) as the main manuscript. This **FINAL_STRUCTURE.md** is the master map; the manuscript content follows it section by section.
