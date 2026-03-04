# References for Paper: From Unstructured Literature to Reliable Concrete Durability Data

**Purpose:** Literature review and related work. Use these for Introduction, Literature Review, and Discussion.

---

## 0. NT BUILD 492 / Case study corpus and ground truth

**NT BUILD 492 (Nordtest):** Nordtest (1999). Concrete, mortar and cement-based repair materials: chloride migration coefficient from non-steady-state migration experiments. NT Build 492. (Cite for the test method.)

**Razmi et al. (2025) — ground-truth paper and integrated dataset:**  
Razmi, A., Bennett, T., Xie, T., & Visintin, P. (2025). A phenomenological model for chloride diffusion coefficient in concretes with traditional and blended binders and alternative fillers. *Construction and Building Materials*, *461*, 139783. https://doi.org/10.1016/j.conbuildmat.2024.139783  
- **Content:** Database of **2627 observations** of Dnssm from **146 papers**, all NT Build 492. Data in **Supplementary Material A** (integrated Excel). Covers NAC, RAC, LWAC; mix design, binders, test conditions.  
- **Use in paper:** (1) Justification for NT BUILD 492 case study. (2) **Ground truth:** the integrated dataset (e.g. Data.xlsx) is the reference for validation—row count first, then per-column, per-row, per-mix, per-study. (3) Corpus: 146 source papers align with expanding extraction toward ~100 studies.  

---

## 1. Cambridge Paper (Primary Reference – Rule-Based / Chemistry)

**Swain, M. C., & Cole, J. M.** (2016). ChemDataExtractor: A Toolkit for Automated Extraction of Chemical Information from the Scientific Literature. *Journal of Chemical Information and Modeling*, *56*(10), 1894–1904.  
https://doi.org/10.1021/acs.jcim.6b00207  

- **Affiliation:** Cavendish Laboratory, University of Cambridge, UK  
- **Content:** Rule-based + grammar pipeline for chemical entities, properties, and relationships from text, captions, and tables; document-level resolution of interdependencies; F-scores 87–93% on chemical NER and property extraction.  
- **Use in paper:** Contrast with your approach (schema + LLM + prompt-guided validation); position as foundational chemistry/materials extraction tool.

---

## 2. LLMs for Scientific / PDF Extraction (General)

**Moreira-Filho, J. T., Ranganath, D., Tieghi, R. S., et al.** (2025). Automating Data Extraction From Scientific Literature and General PDF Files Using Large Language Models and KNIME: An Application in Toxicology. *WIREs Computational Molecular Science*, *15*, e70047.  
https://doi.org/10.1002/wcms.70047  

- **Content:** LLM + KNIME workflow; text mode vs image mode (multimodal); 81% accuracy (text), up to 98.5% (image mode) for PDF extraction; toxicology use case.  
- **Use in paper:** LLM-based extraction from PDFs; comparison of text vs multimodal.

**Shamsabadi, M., D'Souza, J., & Auer, S.** (2024). Large Language Models for Scientific Information Extraction: An Empirical Study for Virology. *Findings of the Association for Computational Linguistics: EACL 2024*, 374–392.  

- **Content:** Structured/semantic extraction for scholarly communication; complex IE (entity + relation); FLAN-T5 fine-tuned vs GPT; virology (R0) domain.  
- **Use in paper:** LLMs for scientific IE; structured output (property–value).

**Vijayan, A.** (2023). A Prompt Engineering Approach for Structured Data Extraction from Unstructured Text Using Conversational LLMs. *Proceedings of the 2023 6th International Conference on Algorithms, Computing and Artificial Intelligence (ACAI '23)*, Sanya, China.  
https://doi.org/10.1145/3639631.3639663  

- **Content:** Prompt engineering for structured extraction; conversational LLMs; storing in DB / SQL querying.  
- **Use in paper:** Prompt-based structured extraction without fine-tuning.

---

## 3. Materials Science / Chemistry Extraction

**Dagdelen, J., Dunn, A., Lee, S., Walker, N., Rosen, A. S., Ceder, G., Persson, K. A., & Jain, A.** (2024). Structured information extraction from scientific text with large language models. *Nature Communications*, 15.  
https://doi.org/10.1038/s41467-024-45563-x  

- **Content:** Fine-tuned GPT-3/Llama-2 for NER + relation extraction; materials chemistry (dopants–hosts, MOFs, composition/phase/morphology); JSON output.  
- **Use in paper:** Structured scientific extraction; materials domain.

**Polak, M. P., & Morgan, D.** (2024). Extracting accurate materials data from research papers with conversational language models and prompt engineering. *Nature Communications*, 15.  
https://doi.org/10.1038/s41467-024-45914-8  

- **Content:** ChatExtract: conversational LLM + follow-up questions to ensure correctness; precision/recall ~90%; metallic glasses, HEAs.  
- **Use in paper:** Accuracy via conversational verification; prompt engineering.

**Ning, W., Li, M., Reimers, J. R., & Kobayashi, R.** (date). Optimizing data extraction from materials science literature: a study of tools using large language models.  
- **Content:** Comparison of ChemDataExtractor, BERT-PSIE, ChatExtract, LangChain, Kimi on bandgap extraction from 200 papers; precision and filtering irrelevant papers.  
- **Use in paper:** Comparative evaluation of extraction tools; materials science.

**Gupta, S., Mahmood, A., Shetty, P., Adeboye, A., & Ramprasad, R.** (2024). Data extraction from polymer literature using large language models. *Communications Materials*, 5.  
https://doi.org/10.1038/s43246-024-00708-9  

- **Content:** GPT-3.5 + LlaMa 2 + MaterialsBERT NER; ~681k polymer articles, >1M records, 24 properties; Polymer Scholar.  
- **Use in paper:** Scale of extraction; LLM + NER hybrid.

**Choi, J., & Lee, B.** (2024). Accelerating materials language processing with large language models. *Communications Materials*, 5.  
https://doi.org/10.1038/s43246-024-00449-9  

- **Content:** GPT for MLP (text classification, NER, QA); in-context few/zero-shot; reducing need for fine-tuning and labeled data.  
- **Use in paper:** LLMs for materials language processing; prompt-based.

---

## 4. Clinical / Pathology (Structured Extraction from Reports)

**Lee, D., Vaid, A., Menon, K. M., Freeman, R., Matteson, D. S., Marin, M. L., & Nadkarni, G. N.** (2025). Using Large Language Models to Automate Data Extraction From Surgical Pathology Reports: Retrospective Cohort Study. *JMIR Formative Research*, 9, e64544.  
https://formative.jmir.org/2025/1/e64544  

- **Content:** Locally deployed LLM (FastChat-T5 3B) for MQA from pathology reports; 89% concordance with reviewers; time savings.  
- **Use in paper:** Domain-specific extraction; human–LLM comparison.

**Balasubramanian, J. B., Adams, D., Roxanis, I., Berrington de Gonzalez, A., Coulson, P., Almeida, J. S., & García-Closas, M.** (2025). Leveraging large language models for structured information extraction from pathology reports. *Journal of Pathology Informatics*, 19, 100521.  
https://doi.org/10.1016/j.jpi.2025.100521  

- **Content:** Medical Report Information Extractor; GPT-4o and Llama 3; 51 pathology features; accuracy comparable to human (94.7–96.1%).  
- **Use in paper:** Zero-shot prompting; structured extraction; human-level accuracy.

---

## 5. Datasets / References Extraction

**Marini, P., Santos, A., Contaxis, N., & Freire, J.** (2025). Data Gatherer: LLM-Powered Dataset Reference Extraction from Scientific Literature. *Proceedings of the Fifth Workshop on Scholarly Document Processing (SDP 2025)*, 114–123.  

- **Content:** LLM to identify and extract dataset references from papers; benchmarks; precision and recall.  
- **Use in paper:** LLMs for metadata/reference extraction from literature.

---

## 6. Surveys / Broader Context

**Mustapha, K. B.** (date). A survey of emerging applications of large language models for problems in mechanics, product design, and manufacturing.  
- **Content:** Review of LLMs in mechanical engineering, design, manufacturing, digital twins, process planning, inverse mechanics.  
- **Use in paper:** Engineering applications of LLMs; positioning civil/durability alongside mechanics/manufacturing.

---

## Suggested Citation Order for Your Paper

1. **Introduction / problem:** Swain & Cole (2016) – manual extraction burden; Ning et al. – data scarcity in materials.  
2. **Automated extraction (rule-based):** Swain & Cole (2016).  
3. **LLM-based extraction:** Dagdelen et al. (2024), Polak & Morgan (2024), Shamsabadi et al. (2024), Moreira-Filho et al. (2025).  
4. **Prompt engineering / no fine-tuning:** Vijayan (2023), Polak & Morgan (2024), Choi & Lee (2024).  
5. **Validation / accuracy:** Polak & Morgan (2024), Balasubramanian et al. (2025), Lee et al. (2025).  
6. **Domain (materials/polymers):** Gupta et al. (2024), Ning et al., Dagdelen et al. (2024).  
7. **Engineering context:** Mustapha (survey).

---

*Generated from PDFs in your Literature Review folder. Check DOIs and page numbers in final manuscript.*
