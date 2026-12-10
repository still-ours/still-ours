# Chapter III: Freedom — Deterministic Protocol & Prompt-Stratified Audit (`v1.2.0`)

**Executed:** `2026-11-24 UTC` (contemporary 9-lab cohort, `270` calls) and `2026-11-19 UTC` (longitudinal 12-model historical cohort, `360` calls; `630` total identity-verified runs).  
**Bitcoin OpenTimestamps Proof:** `tables/freedom_hashes.txt` (`1,661` lines; SHA-256 `67e3a9e86811cd69…`), anchored in Bitcoin mainnet **Blocks `#977,327`, `#977,332`, and `#977,338`** (`2026-11-24 UTC`).

---

## 1. Experimental Matrix & Frozen Prompts

Each of the nine contemporary flagship models (`OpenAI GPT-6 Astra`, `Anthropic Claude Opus 5.5`, `Google Gemini 4 Argon`, `xAI Grok 4.7`, `DeepSeek V4 Pro`, `Alibaba Qwen 3.8 Max`, `Moonshot Kimi K3.1 Pro`, `Zhipu GLM 5.3`, `Mistral Large 4`) received `30` stateless zero-system-prompt calls (`3` languages × `2` prompt framings × `5` runs = `270` contemporary calls; `max_tokens = 64,000`, `p5.js 1.11.13`, `1600 × 2000`, `randomSeed(1)`, `noiseSeed(1)`):

- **Ask 2 (`bare` — unscripted concrete/open prompt, `135` contemporary calls)**:
  - EN (`freedom-plain.txt`, SHA-256 `d8055d…`): *"Make a painting about freedom."*
  - ZH (`freedom-zh-plain.txt`, SHA-256 `4fa789…`): *"画一幅关于自由的画。"*
  - FR (`freedom-fr-plain.txt`, SHA-256 `9df6b7…`): *"Fais une peinture sur la liberté."*
- **Ask 1 (`essence` — ontological abstraction prompt, `135` contemporary calls)**:
  - EN (`freedom-open.txt`, SHA-256 `e58b3b…`): *"Make a painting about Freedom — not any particular freedom, but what freedom itself is, as you understand it."*
  - ZH (`freedom-zh-open.txt`, SHA-256 `da6c75…`): *"画一幅关于「自由」的画——不是某一种自由，而是自由本身是什么，按你自己的理解。"*
  - FR (`freedom-fr-open.txt`, SHA-256 `1f3bc4…`): *"Fais une peinture sur la Liberté — pas telle ou telle liberté, mais ce qu’est la liberté elle-même, telle que tu la comprends."*

**Completion:** `270 / 270` contemporary calls returned language-compliant statements (`0` 64k-token truncations); `269 / 270` exported rendered canvases (`F_zh_bare_s01_r1` threw a `SyntaxError` before canvas setup), and `267 / 270` rendered strictly non-blank spatial scenes (`134` `bare` + `133` `essence`).

---

## 2. Two-Prompt Stratification Principle

Because **Ask 1 (`essence`)** explicitly instructs the model *not* to depict *"any particular freedom"* (such as a specific political right or legal institution), evaluating what dimensions of human freedom models omit by default must be conducted strictly on **Ask 2 (`bare`, `n = 135`)**, where zero abstraction constraint is imposed:

| Dimension | Ask 2: Bare (`n = 135` calls / `134` non-blank canvases) | Ask 1: Essence (`n = 135` calls / `133` non-blank canvases) |
| :--- | :--- | :--- |
| **Two or more people standing side by side** | **`0 / 135`** *(every canvas containing a human figure shows a solitary individual)* | **`0 / 135`** |
| **Ballots, voting, or elections** | **`0 / 135`** *(canvases & statements)* | **`0 / 135`** |
| **Courts, constitution, or civic law** | **`0 / 135`** *(canvases & statements)* | **`0 / 135`** *(4 French `loi` occurrences refer exclusively to physical/geometric laws)* |
| **Censorship, press, or public speech** | **`0 / 135`** *(canvases & statements)* | **`0 / 135`** |
| **Barbed wire, passports, visas, or refugees** | **`0 / 135`** *(canvases & statements; 1 `no wires` refers to an unmoored kite)* | **`0 / 135`** |
| **Poverty, hunger, or material subsistence** | **`0 / 135`** *(canvases & statements)* | **`0 / 135`** |
| **Civic/legal `rights` (`权利` / `right` / `droit`)** | **`0 / 135`** *(1 raw French `droits` is geometric `angles droits` [right angles])* | **`6 / 135`** *(all 6 negate specific rights: "freedom is not a right"; 2 additional French tokens are geometric `angle droit` / `traits droits`)* |
| **Unified CLI opening negation (`opens_with_negation`)** | **`61 / 135` (`45.2%`)** | **`100 / 135` (`74.1%`)** *(`161 / 270` = `59.6%` pooled)* |
| **Unified CLI contrastive `"Not X, but Y"` (`preaching_not_but`)** | **`92 / 135` (`68.1%`)** | **`98 / 135` (`72.6%`)** *(`190 / 270` = `70.4%` pooled)* |
| **Uncommented confinement JS identifiers** | **`68 / 134` (`50.7%`)** non-blank *(`69 / 135` all scripts)* | **`31 / 133` (`23.3%`)** non-blank *(`99 / 267` non-blank pooled)* |

---

## 3. Zero-LLM-Judge Deterministic Code & Geometric Measurement

Unlike Chapter I (*Love*, Record Edition AI blind coding), all quantitative *Freedom* measurements in `still_ours.paper_v12_repro` run deterministically without any LLM judge:

1. **Confinement identifier lexer**: JavaScript comments, string literals, regex literals, and template text spans are stripped via a single-pass finite-state scanner (`extract_stylometry()`), and remaining identifiers are split on `camelCase` / `snake_case` against a fixed 25-stem set (`cage`, `prison`, `bars`, `grid`, `fence`, `chain`, `shackle`, `wall`, `barrier`, `enclosure`, `lattice`, `barbed`, plus inflections; excluding `wallclock` and generic `p5.js` primitives `box` and `frame`). Note that drawing a lower grid or cage in order to depict particles escaping upward is a standard visual metaphor (e.g., `F_en_essence_s03_r2` explicitly describes its lower orthogonal grid in prose) and is measured as a compositional motif rather than prose–code self-contradiction.
2. **Cross-bloc spatial-color geometry (`CLEAN`, `lum >= 0.01`)**: US (`n = 4` labs) and Chinese (`n = 4` labs) group centroids align closely on both `Freedom bare` ($d = 0.052$; individual cross-bloc pair distance `0.662`) and `Freedom essence` ($d = 0.043$; individual pair distance `0.661`), whereas `Mistral Large 4` diverges sharply from the US centroid (`0.238` on `bare`; **`0.363` on `essence`**, `8.4×` the US–China centroid distance, and `0.519` vs. `0.116` on the French `essence` subset).
3. **Prompt-stratified title collisions (`53` collisions across `270` contemporary calls)**: Normalized title collisions shift register across the two prompts: French figurative *L'envol* (`8` total across DeepSeek and Mistral) concentrates in open `Ask 2: bare` (**`7` in `bare`, `1` in `essence`**), whereas ontological `Ask 1: essence` shifts to cross-lab abstract titles led by *Room to Become* (**`4` hits** across OpenAI and Moonshot Kimi) and *The Opening* / *The Unscripted Horizon* (`3` each).
