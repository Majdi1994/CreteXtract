# Technical Pipeline Diagram (Start → Finish) + Files Checked

Use this for the paper (Methods figure) and to see which files were used.

**Agreement:** Do **not** modify any original codebase files in this project (e.g. `extract.py`, `validate.py`, `config.py`, `validation/*`, `schema_inference.py`, `pdf_converter.py`, etc.). Changes to those can break CreteXtract. All work for the paper stays in `paper/` (and other doc-only locations).

---

## 1. Flow diagram (start to finish)

### Mermaid (for docs or export to image)

```mermaid
flowchart TB
    subgraph INPUT
        A[Excel schema] 
        B[PDF folder]
        C[Instructions .txt]
        D[Validation prompt .txt optional]
    end

    subgraph INIT["1. INIT"]
        A --> E[schema_inference: infer_schema_from_excel]
        E --> F[Schema: fields + descriptions]
        D --> G[generate_validation_config: LLM → rules]
        G --> H[validation_config.json]
    end

    subgraph PER_PDF["2. PER-PDF LOOP"]
        B --> I[pdf_converter: convert_pdf_to_text]
        I --> J[PDF → text via Surya / Datalab]
        J --> K{Row counting enabled?}
        K -->|Yes| L[row_counter: run_row_counting_phase]
        L --> M[Expected row count N]
        K -->|No| N[Open extraction]
        M --> O{N > chunk_size?}
        O -->|Yes| P[CHUNKED: batches of ~40 rows]
        O -->|No| Q[CONSTRAINED: single call, N rows]
        P --> R[prompt_builder: synthesize_constrained_extraction_prompt]
        Q --> R
        N --> S[prompt_builder: synthesize_extraction_prompt]
        R --> T[retry_orchestrator: extract_with_retries]
        S --> T
        T --> U[llm_client: call_openai]
        U --> V[response_parser: parse_llm_response, parse_json_from_text]
        V --> W[normalizer: normalize_entries]
        W --> X[Append to global_data]
    end

    subgraph MERGE["3. MERGE"]
        X --> Y[global_data.json / global_data.csv]
    end

    subgraph VAL["4. VALIDATION POST-PROCESS"]
        Y --> Z[validate: load_validation_config]
        Z --> AA[Column alignment: fuzzy / LLM]
        AA --> AB[RuleEngine.validate: run all rules]
        AB --> AC[merge_validation_flags, create_composite_flags]
        AC --> AD[validated_data.json]
        AD --> AE[enhanced_validation: run_enhanced_validation]
        AE --> AF[1. Source grounding]
        AF --> AG[2. Row count validation]
        AG --> AH[3. Column metrics]
        AH --> AI[4. Error classification]
        AI --> AJ[5. AI validation report]
        AJ --> AK[6. Objective data assessment]
        AK --> AL[7. Cell scoring]
        AL --> AM[Reports in output_dir/validation/]
    end

    subgraph OUTPUT["5. OUTPUT"]
        AM --> AN[validated_data.json/csv]
        AN --> AO[validation/ reports, AI score, etc.]
    end

    C --> R
    C --> S
    F --> R
    F --> S
    H --> Z
```

### Short text flow (for caption)

1. **Init:** Excel → schema (LLM or fallback). Optional: validation text → LLM → validation_config.json.
2. **Per PDF:** PDF → Surya (Datalab) → text. Optional row counting → N. If N large → chunked extraction (batches); else constrained (N rows) or open. LLM → parse → normalize → append to global data.
3. **Merge:** global_data.json / .csv.
4. **Validation:** Load config → column alignment → rule engine → merge flags → validated_data. Then enhanced: source grounding, row count check, column metrics, error classification, AI report, objective assessment, cell scoring → reports.
5. **Output:** validated_data + validation/ (reports).

---

## 2. Which files were checked (in this conversation)

These are the files that were **read, edited, or searched** during the conversation for the diagram and paper docs:

| File | Role |
|------|------|
| `paper/TECHNOLOGIES_AND_10_OF_15_FRAMING.md` | Created and updated (framing, technologies, chunked extraction, impact). |
| `paper/ENHANCED_VALIDATION_AND_LLM_COMPARISON.md` | Created and updated (enhanced validation, scores, chunked extraction, impact). |
| `paper/PIPELINE_DIAGRAM_AND_FILES.md` | This file (diagram + files list). |
| `extract.py` | Read (main flow, run_validation_postprocess, chunking, CLI). |
| `PROJECT_FILES_GUIDE.md` | Read (folder structure, pipeline description). |
| `validate.py` | Read (standalone validation entry). |
| `validation/enhanced_validation.py` | Read (phases 1–7). |
| `validation/rule_library.py` | Grep (function names). |
| `validation/column_alignment.py` | Read (fuzzy matching). |
| `validation/configs/nt_build_492.json` | Grep (rule names). |

Other pipeline modules (`schema_inference.py`, `pdf_converter.py`, `prompt_builder.py`, `llm_client.py`, `row_counter.py`, `retry_orchestrator.py`, `response_parser.py`, `normalizer.py`, `generate_validation_config.py`, `validation_feedback.py`) were referenced from PROJECT_FILES_GUIDE and the conversation summary; the diagram reflects their role in the flow.

---

## 3. Files to have in the sidebar (open these)

To see everything in one place in Cursor:

1. **Open the project folder**  
   `c:\Users\majdi\OneDrive\Bureau\PhD\majdi-phd-fullstack\minimal_modular`

2. **Paper docs (for writing):**
   - `paper/PIPELINE_DIAGRAM_AND_FILES.md`  ← this file
   - `paper/TECHNOLOGIES_AND_10_OF_15_FRAMING.md`
   - `paper/ENHANCED_VALIDATION_AND_LLM_COMPARISON.md`
   - `paper/MANUSCRIPT_LAYOUT.md`
   - `paper/NATURE_LAYOUT.md`
   - `paper/PATH_TO_NATURE_COMMUNICATIONS.md`
   - `paper/REFERENCES.md`
   - `paper/PAPER_STRUCTURE_INSPIRED.md`

3. **Pipeline (for Methods / diagram):**
   - `extract.py`
   - `schema_inference.py`
   - `pdf_converter.py`
   - `prompt_builder.py`
   - `llm_client.py`
   - `row_counter.py`
   - `retry_orchestrator.py`
   - `response_parser.py`
   - `normalizer.py`
   - `generate_validation_config.py`
   - `validation_feedback.py`
   - `validate.py`
   - `config.py`
   - `PROJECT_FILES_GUIDE.md`

4. **Validation package:**
   - `validation/enhanced_validation.py`
   - `validation/rule_engine.py`
   - `validation/column_alignment.py`
   - `validation/source_grounding.py`
   - `validation/validation_utils.py`
   - `validation/configs/nt_build_492.json`

**Quick way to get them in the sidebar:**  
In Cursor, use **File → Open Folder** and open `minimal_modular`. Then in the Explorer, expand `paper/` and `validation/` and click any file to open it. The sidebar will show the full tree; the list above is the subset that matters for the paper and diagram.

---

## 4. Ready to proceed?

- **Diagram:** Use the Mermaid block in Section 1 (or export to PNG/SVG) for the paper. Use the short text flow for the figure caption.
- **Framing & tech:** Use `TECHNOLOGIES_AND_10_OF_15_FRAMING.md` and `ENHANCED_VALIDATION_AND_LLM_COMPARISON.md` for Results/Methods/Discussion.
- **Sidebar:** Open `minimal_modular` and expand `paper/` and `validation/` to see the files listed in Section 3.

If you want, next step can be a one-page Methods draft (with the diagram reference) or a checklist for the expanded corpus run.
