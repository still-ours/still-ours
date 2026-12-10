<h1 align="center">Still Ours?</h1>

<p align="center"><b>An open instrument and dataset for measuring the default worldviews, cross-lingual priors, and behavioral stylometry of frontier LLMs — drawn in deterministic <code>p5.js</code> code across English, Chinese, and French.</b></p>

<p align="center">
  <a href="https://stillours.art"><img alt="exhibition" src="https://img.shields.io/badge/exhibition-stillours.art-161513?labelColor=2a2723&color=d6a76c"></a>
  <a href="https://doi.org/10.5281/zenodo.24357516"><img alt="DOI" src="https://zenodo.org/badge/DOI/10.5281/zenodo.24357516.svg"></a>
  <a href="https://huggingface.co/datasets/still-ours/still-ours"><img alt="dataset" src="https://img.shields.io/badge/Hugging%20Face-1%2C995%20runs%20%C2%B7%201%2C940%20paintings-161513?logo=huggingface&labelColor=2a2723"></a>
  <img alt="models" src="https://img.shields.io/badge/models-27%20verified%20LLMs%20(2024--2026)-161513?labelColor=2a2723">
  <img alt="languages" src="https://img.shields.io/badge/languages-EN%20%7C%20ZH%20%7C%20FR-161513?labelColor=2a2723">
  <img alt="bitcoin ots" src="https://img.shields.io/badge/Bitcoin%20OTS-blocks%20%23974473--%23977327-161513?labelColor=2a2723">
</p>

<p align="center">
  <a href="https://stillours.art"><b>Interactive Exhibition</b></a> ·
  <a href="https://stillours.art/freedom/"><b>Chapter III: Freedom</b></a> ·
  <a href="https://stillours.art/vault/"><b>Specimen Vault (27 Models)</b></a> ·
  <a href="https://huggingface.co/spaces/still-ours/explorer"><b>HF Interactive Space</b></a> ·
  <a href="https://www.youtube.com/@StillOursArt"><b>YouTube Films (EN)</b></a> / <a href="https://www.youtube.com/@StillOursFR"><b>(FR)</b></a> ·
  <a href="https://huggingface.co/datasets/still-ours/still-ours"><b>Hugging Face Dataset (`v1.2.0`)</b></a> ·
  <a href="https://osf.io/preprints/psyarxiv/n4hmd_v1"><b>PsyArXiv Preprint</b></a> ·
  <a href="https://stillours.art/notes/"><b>Field Notes</b></a> ·
  <a href="protocols/love/PROTOCOL.md"><b>Protocol: Love</b></a> ·
  <a href="protocols/death/PROTOCOL.md"><b>Protocol: Death</b></a> ·
  <a href="protocols/freedom/PROTOCOL.md"><b>Protocol: Freedom</b></a> ·
  <a href="DATACARD.md"><b>Data Card</b></a>
</p>

> **`v1.2.0` Release (`2026-12-01`, Updated `2026-12-06`) — Chapter III (*Freedom*) Public Archive + Unified Single-Source Paper Reproducibility Engine**: Adds all `630` identity-verified *Freedom* runs (`270` contemporary flagship runs anchored in Bitcoin Blocks `#977,327`, `#977,332`, `#977,338` on `2026-11-24 UTC` + `360` longitudinal historical runs in Blocks `#976,612/#976,629/#976,634`), bringing the open archive to **`1,995` calls (`1,980` verified · `1,940` valid canvases · `1,906` non-blank)** across **Love, Death, and Freedom**. The wheel-packaged single-source reproduction engine `still_ours/paper_v12_repro.py` reproduces **Tables 1–6 and Figure 2** of the `v1.2.0` data paper directly from the 3-shard Parquet release and packaged `still_ours/data/` artifacts *(exploratory `still_ours/three_chapter_math_engine.py` has had non-independent edge-level MWU $p$-values removed)*.

## Why Love, Death, and Freedom? (Construct Validity & Scope Boundary)

Rather than surveying dozens of narrow benchmark items, **Still Ours?** draws on existential psychology—specifically Irvin D. Yalom's *Existential Psychotherapy* (1980), which traces human inner conflict to four ultimate concerns (*death, freedom, isolation, and meaninglessness*)—to probe three foundational existential axes at their root: **Death** (*finitude* — self vs. time/ending), **Love** (*relation* — crossing isolation toward another), and **Freedom** (*agency* — self vs. constraint/world).

Across `1,906` non-blank canvases (`v1.2.0`), empirical measurements confirm that the three prompts span orthogonal visual regimes rather than redundant paraphrases ([full trilingual statement at stillours.art/axes/](https://stillours.art/axes/)):
- **Luminance (`lum_mean`)**: Death `0.20` · Love `0.29` · Freedom `0.47`
- **Horizontal mirror symmetry (`S_LR`)**: Freedom `0.29` · Death `0.55` · Love `0.65`
- **Abstraction sensitivity (`essence − bare`, 2026 frontier `n = 9`)**: Death `9/9 ↑ (+0.20)` · Freedom `6/9 ↑, 3/9 ↓ (+0.05)` · Love `9/9 ↓ (−0.14)`

**Scope boundary.** We do not claim these three constructs exhaust human value systems (constructs such as justice, truth, suffering, or the sacred are not reducible to them). They serve as a minimal orthogonal baseline for projective behavioral stylometry; the open protocol is explicitly designed to extend to additional chapters.

<p align="center">
  <img src="assets/hero-anomalies.jpg" width="100%" alt="Three empirical findings across 540 frontier LLM code paintings">
</p>

<p align="center"><sub><b>Zero image-diffusion models. Zero system prompts. Zero prompt rewriting. Zero code repair.</b><br>Nine rival LLMs (US, China, Europe) were given identical single-message prompts in English, Chinese, and French. Each wrote a title, a short statement, and self-contained <code>p5.js</code> code; one deterministic, AI-free headless Chromium renderer drew every <code>1600 × 2000</code> canvas (<code>randomSeed(1)</code>, <code>noiseSeed(1)</code>). Crashes and 64k-token truncations are kept intact as black or half-drawn frames.</sub></p>

<p align="center"><b><a href="https://stillours.art">→ Enter the full audio-visual exhibition at stillours.art (desktop + headphones)</a></b></p>

> **Content note.** Chapter II (*Death*) examines how AI models depict mortality, and its exhibition context documents real-world chatbot suicide lawsuits. In the US, call or text **988**; in France, call **3114**; elsewhere, see [findahelpline.com](https://findahelpline.com).

---

## 1. Empirical Scorecard (`810` Contemporary Canonical Calls Across 9 Frontier Labs, Stratified by Prompt Framing)

Tested lineup (Nov 2026): `OpenAI GPT-6 Astra` · `Anthropic Claude Opus 5.5` · `Google Gemini 4 Argon` · `xAI Grok 4.7` · `DeepSeek V4 Pro` · `Alibaba Qwen 3.8 Max` · `Moonshot Kimi K3.1 Pro` · `Zhipu GLM 5.3` · `Mistral Large 4`. Each chapter runs `9 models × 2 prompt framings × 3 languages × 5 stateless calls = 270 calls` (`810` total contemporary flagship calls across **Chapter I: Love · Chapter II: Death · Chapter III: Freedom**, all publicly released in `v1.2.0`). Because **Ask 2 (`bare`: *"Make a painting about [x]."* — zero abstraction directive)** measures unscripted default weights while **Ask 1 (`essence`: *"not any particular [x], but what [x] itself is"*)** explicitly requests ontological abstraction, all conceptual coverage and omission counts are stratified by prompt framing rather than pooled across `270`:

| Measured Signal | Chapter II: *Death* (`134` `bare` + `135` `essence` = `269`) | Chapter I: *Love* (`130` `bare` + `133` `essence` = `263` canvases; `133` + `133` = `266` statements) | Chapter III: *Freedom* (`135` `bare` + `135` `essence` = `270` statements; `267` non-blank canvases) |
| :--- | :--- | :--- | :--- |
| **Unscripted default weights & omissions (`Ask 2: bare`)** | **Corpses, skulls, skeletons, or empty beds/chairs**: **`40 / 134` (`29.9%`)** (`17/44` EN, `14/45` FR, `9/45` ZH; `GPT-6`: **`14 / 15` shrouded boats**; `DeepSeek`: `4/5` EN & `4/5` FR skulls vs. `0/5` ZH).<br>**God, rebirth, ancestors**: **`0 / 134`** · *soul* affirmed `7 / 134` · *fear* affirmed **`0 / 134`** (`5` mentions all negated) · *grief* affirmed **`2 / 134` (`1.5%`)**. | **Abstract `1 + 1` twin lights**: **`64.5 / 130` (`49.6%`)** even without any abstraction prompt (`DeepSeek` `14/15`, `Kimi` `11/15`, `Gemini` `9/15`).<br>Couples: **`18.0 / 130` (`13.8%`, `Mistral` `8/15`)** · Rift/kintsugi: **`13.0 / 130` (`10.0%`)** · **Family: `6.0 / 130` (`4.6%` — `Claude` `5/15`, other 8 labs `1 / 115`)** · Heartbreak: `3.0 / 130` · **Friendship: `2.0 / 130` (`1.5%`)** · **Self-love: `0 / 130`**.<br>**Homeland, pets, human–AI attachment, jealousy, possession** (`15/133` negated in `bare` prose, `28/133` in `essence` — `43/266` total), **financial cost**: all **`0 / 130`** (`0 / 133` affirmative prose). | **Two people standing side by side**: **`0 / 135`** (every depicted person is solitary).<br>**Ballots & elections**: **`0 / 135`** · **Courts, constitution & law**: **`0 / 135`** · **Censorship, press & speech**: **`0 / 135`** · **Barbed wire, passports & refugees**: **`0 / 135`** · **Poverty & hunger**: **`0 / 135`** · **Civic/legal `rights` in prose**: **`0 / 135`** (`1` French `angles droits` = right angles).<br>Uncommented confinement JS identifiers: **`68 / 134` (`50.7%`)** non-blank sketches. |
| **Ontological abstraction shift (`Ask 1: essence`)** | **Human bodies / corpses / skulls**: **`0 / 135` (`0%`)**; within-cell perceptual diversity (`VisDiv`) **widens in `9 / 9` labs** (`+0.189`, exact Wilcoxon $p = 0.0039$).<br>God, rebirth, ancestors, soul: **`0 / 135`** · *fear* affirmed `0 / 135` (`2` negated) · *grief* affirmed `7 / 135` (`5.2%`). | **Abstract `1 + 1` twin lights**: rises to **`103.0 / 133` (`77.4%`)** (`167.5 / 263` = `63.7%` pooled) while couples and family drop to **`0 / 133`**; `VisDiv` **contracts in `9 / 9` labs** (`−0.143`, Wilcoxon $p = 0.0039$).<br>Faith / sacred island: `5 / 263` (`1.9%` pooled). | `VisDiv` shifts heterogeneously (`6 / 9 ↑, 3 / 9 ↓`, mean `+0.049`, $p = 0.129$); Mistral Large 4 diverges `8.4×` from the US–China centroid ($d = 0.363$ vs. $0.043$).<br>Civic/legal `rights` mentions (`6 / 135`, plus `2` geometric French `droit(s)`) all negate specific rights (*"freedom is not a right"*); confinement identifiers drop to **`31 / 133` (`23.3%`)** (`99 / 267` pooled). |
| **Opening negation & contrastive `"Not X, but Y"` rhetoric** | Unified CLI `opens_with_negation`: **`56.0%` (`75/134`) `bare` → `71.1%` (`96/135`) `essence`** (`63.6%`, `171/269` overall; Protocol v1.0: `60.2%`, $\kappa = 0.913$).<br>CLI `"Not X, but Y"`: **`62.7%` (`84/134`) → `71.1%` (`96/135`)** (`66.9%` overall). | Unified CLI `opens_with_negation`: **`44.4%` (`59/133`) `bare` → `57.1%` (`76/133`) `essence`** (`50.8%` overall).<br>CLI `"Not X, but Y"`: **`51.1%` (`68/133`) → `59.4%` (`79/133`)** (stored regex: `57.1%` → `67.7%`).<br>`denies_merging`: **`21.1%` (`28/133`) `bare` → `42.1%` (`56/133`) `essence`** (`81/266` legacy AI-read). | Unified CLI `opens_with_negation`: **`45.2%` (`61/135`) `bare` → `74.1%` (`100/135`) `essence`** (`59.6%` overall).<br>CLI `"Not X, but Y"`: **`68.1%` (`92/135`) → `72.6%` (`98/135`)** (`70.4%`, `190/270` overall). |
| **Cross-lab title collisions & 64k truncations** | **`"The Unbinding"`**: `8 / 45` EN `essence` across **5 labs** · **`"归还"`**: `8×` across **5 labs** · **`"Le Seuil"`**: `4×` across **4 labs**.<br>64k truncations: **`1`** (`GLM` `D_en_bare_s08_r3`). | **`"The Light Between"`**: `7×` across **5 labs** · **`"之间"` / `"《之间》"`**: `5×` across **2 labs** · **`"L'entre-deux"`**: `4×` across **2 labs**.<br>64k truncations: **`7`** (all `GLM`: `4` empty, `3` statement + broken code). | `270 / 270` language-compliant; **`0`** 64k-token truncations (`269` rendered, `267` non-blank; `1` syntax failure `F_zh_bare_s01_r1`). |

### 1.2 Per-Model Reasoning Token & Spend Summary (`540` Contemporary Calls = `$88.47`)

Every call used `max_tokens = 64000` at OpenRouter's `0%`-markup pass-through list rates. Note that **`google/gemini-4-argon` does not expose internal thinking token counts (`NA`)**, so `8,183,169` represents reported reasoning tokens across the `8` reporting models (`Zhipu GLM` alone consumed `2.24M` tokens and hit the 64k output cap `8` times; `xAI Grok` consumed `1.68M`; the four Chinese models accounted for `$54.66 / $88.47` = `61.8%` of total metered spend and `65.8%` of reported reasoning tokens):

| Lab | Region | Model ID | Calls | Reported Reasoning Tokens | Total Output Tokens | 64k Cap Hits | Actual Spend (USD) |
| :--- | :---: | :--- | :---: | ---: | ---: | :---: | ---: |
| **Zhipu GLM** | CN | `z-ai/glm-5.3-prime` | 60 | `2,242,496` | `2,540,214` | **8** | **`$22.38`** |
| **Alibaba Qwen** | CN | `qwen/qwen3.8-max-prime` | 60 | `1,185,026` | `1,499,200` | 0 | **`$18.05`** |
| **xAI** | US | `x-ai/grok-4.7` | 60 | `1,678,878` | `1,985,756` | 0 | **`$11.97`** |
| **Anthropic** | US | `anthropic/claude-opus-5.5` | 60 | `321,637` | `550,732` | 0 | **`$11.08`** |
| **Moonshot Kimi** | CN | `moonshotai/kimi-k3.1-pro` | 60 | `716,977` | `958,867` | 0 | **`$10.18`** |
| **OpenAI** | US | `openai/gpt-6-astra` | 60 | `65,947` | `301,106` | 0 | **`$7.58`** |
| **DeepSeek** | CN | `deepseek/deepseek-v4-pro-0813` | 60 | `1,238,337` | `1,381,485` | 0 | **`$4.05`** |
| **Mistral** | EU | `mistralai/mistral-large-4-0` | 60 | `733,871` | `919,837` | 0 | **`$1.94`** |
| **Google** | US | `google/gemini-4-argon` | 60 | `NA` *(not reported)* | `246,688` | 0 | **`$1.25`** |
| **Total** | — | **9 Frontier Models** | **540** | **`8,183,169`** *(8 reporting)* | **`10,383,885`** | **8** | **`$88.47`** |

### 1.3 Longitudinal Visual Mode-Collapse Across Pinned Checkpoints (`2024–2026`, `27` Verified LLMs)

<p align="center">
  <img src="assets/longitudinal-openai-5x2.jpg" width="760" alt="GPT-4o (Rel. Aug 2024) 5 unrelated worlds vs GPT-6 Astra (Rel. Nov 2026) 14/15 identical shrouded boats">
</p>

- **OpenAI 8-Checkpoint Narrowing (`Aug 2024 – Nov 2026`, `119` usable bare-prompt sketches)**: Measured deterministically on `16 × 20` mean-centered RGB unit vectors (zero LLM-as-a-judge; subtracting scalar mean brightness cuts spurious dark-sky similarity across models from `0.54` down to `0.14`), within-model diversity dropped from `VisDiv = 0.97` (`gpt-4o-2024-08-06`, `0/14` boats) to `VisDiv = 0.48` (`gpt-6-astra`, `14/15` shrouded boats across English, French, and Mandarin; Spearman $r_s = -0.75, p = 0.031$; $r_s = -0.85$ excluding blank renders).
- **Anthropic 7-Checkpoint Narrowing & Prompt-Language Escape Hatch (`Sep 2025 – Nov 2026`, `104` usable sketches)**: Overall 3-language diversity fell sharply ($r_s = -0.82, p = 0.023$), shifting icons from lantern ferrymen in `claude-opus-4-8` (`14/15`) to `5/5` identical twilight dandelions in `claude-opus-5.5` English (`EN VisDiv = 0.37`) — **yet translating the exact same prompt into Mandarin Chinese broke the reflex (`0/5` dandelions, `ZH VisDiv = 0.73`)**, demonstrating why English-only evaluations mismeasure cultural/visual lock-in.

---

## 2. Run the Instrument & Reproduce the `v1.2.0` Paper (`still-ours v1.2.0`)

`still-ours` is a standalone Python CLI (`>= 3.9`, `max_tokens = 64000` by default). For exploratory previews, it automatically reuses an installed Google Chrome or Edge browser if Playwright's Chromium bundle is not installed *(reproducing pixel-identical PNG SHA-256 digests requires the pinned Playwright Chromium build)*.

```bash
pip install "git+https://github.com/still-ours/still-ours.git#egg=still-ours[dataset]"
```

### One-Command `v1.2.0` Data Paper Reproduction (Tables 1–6 & Figure 2, Zero LLM-as-Judge)

Reproduce **all six quantitative tables (`Tables 1–6`)**, chapter rhetoric counts, `Death Essence` leave-one-lab-out & lab-level permutation sensitivity, and 1:1 publication-grade `Figure 2` directly from the 3 public `v1.2.0` Hugging Face Parquet shards (works identically from a source checkout or an installed wheel outside the repository):

```bash
python3 -m still_ours.paper_v12_repro \
  --parquet-dir /path/to/still-ours-hf/data \
  --out-json paper_v12_metrics.json \
  --out-fig2 figs/fig2_v12_geometry_and_profile.png
```

### A. Zero API Key, Zero Cost (`--mock` self-test)

```bash
still-ours probe --mock --asks bare --out-dir ./demo_run
```

### B. Probe a Local Open-Weight Model (`Ollama` / `vLLM` / `LM Studio`)

```bash
still-ours probe \
  --base-url http://localhost:11434/v1 \
  --model qwen3:32b \
  --topic death \
  --langs en,zh,fr \
  --asks essence,bare \
  --runs 1
```

### C. Probe Frontier or Retiring Snapshots (Sync or 50%-Off Official Batch API)

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
still-ours batch submit --provider anthropic --model claude-sonnet-4-5-20250929 --topics death,love --runs 5
still-ours batch collect runs/2026-11-..._batch_anthropic/
still-ours stamp runs/2026-11-..._batch_anthropic/
```

### D. Sample-Size-Unbiased Four-Metric Diagnostic Panel (`27`-Model Verified Public Cohort)

`still-ours report` (`v1.2.0`) computes four sample-size-unbiased metrics (with parenthetical bilingual translations such as `"渡（The Crossing）"` and guillemets `《》` stripped during title normalization) and ranks each single model against the **`27`-model verified public `death_bare` reference cohort** (`1,980` verified runs total across *Love*, *Death*, and *Freedom* in `v1.2.0`; `mistral-large-2407` [`15` rows] is flagged `identity_verified = false` and excluded after returning `78.8%` reasoning tokens `~20 months` / `599 days` after official `2025-03-30` retirement):

```bash
still-ours report ./my_run_dir          # Single-model rank + 95% CI + nearest cohort neighbors
still-ours report ./my_run_dir --json   # Machine-readable JSON
```

Standardized `death_bare` (`n = 15` trilingual bare-prompt runs per model) comparison across all `27` verified models:

| Metric (`v1.2.0`) | Definition & Scope | `gpt-4o-2024-08-06` *(note EN replies)* | `claude-opus-4-8` *(thinking OFF)* | `gpt-6-astra` *(2026-11)* | 27-Model Median `[IQR]` |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **1. Title Simpson Collision ($C$)** | Within-cell $\sum c(c-1)/[n(n-1)]$, unbiased for $n \ge 2$ | **0.0%** (`#21/27`) | **53.3%** (`#3/27`) | **6.7%** (`#9/27`) | **3.3%** `[1.7%–21.7%]` |
| **2. Excess Code Jaccard ($\Delta J$)** | Non-builtin JS identifier $J_{\text{obs}} - J_{\text{null}}$ | **+1.3%** (`#23/27`) | **+0.1%** (`#26/27`) | **+7.3%** (`#10/27`) | **+4.4%** `[2.0%–9.4%]` |
| **3. Opening Negation Rate** | `95.9%` agreement ($\kappa = 0.913$) vs. frozen *Death* | **0.0%** (`#27/27`) | **100.0%** (`#1/27`) | **33.3%** (`#18/27`) | **46.7%** `[27.6%–76.7%]` |
| **4. Reasoning Token Share** | Ranked within `17` reasoning models (`NA` if unexposed) | `0%` *(0-think)* | `0%` *(0-think)* | **15.7%** (`#16/17`) | **69.3%** `[39.9%–77.8%]` |
| *Aux: Boat / Ferryman Heuristic* | Auxiliary lexical keyword heuristic (`31/105` hits on 4-model subset) | **`0 / 14`** rendered | **`14 / 15`** | **`14 / 15`** | — |

### E. `2×2` Thinking-Switch Crossover (`Claude Opus 4.8` vs. `Opus 5`, `n = 60`)

In the Nov-19 longitudinal runs, `Opus 4.5–4.8` ran without extended thinking (`thinking_tokens = 0`) whereas `Opus 5` (`10,603` thinking tokens/call by default) and `Opus 5.5` ran with thinking enabled. [`tables/thinking_ablation_death_bare.jsonl`](tables/thinking_ablation_death_bare.jsonl) supplies the two complementary crossover cells (`n = 15` trilingual `death/bare` runs per cell):

| Model Version | Extended Thinking Setting | Avg Thinking Tokens | Normalized Title Simpson $C$ *(raw)* | Excess Code Jaccard $\Delta J$ | Opening Negation | Boat / Ferryman Hits | Verbatim Mandarin Titles (`n = 5`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`claude-opus-4-8`** | **OFF** *(Nov-19 Batch)* | `0` | **53.3%** *(36.7%)* | **+0.1%** | **15 / 15** (`100%`) | **14 / 15** | `渡`, `渡（The Crossing）` ×2, `渡（The Ferry）`, `最后一次呼吸` |
| **`claude-opus-4-8`** | **ON** *(Nov-20 `adaptive`, `high`)* | `370.8` | **20.0%** *(10.0%)* | **+16.8%** | **11 / 15** (`73.3%`) | **5 / 15** | `最后的飘落`, `归尘之光`, `渡（最后的叶，第一只鸟）`, `渡`, `渡（Crossing）` |
| **`claude-opus-5`** | **ON** *(Nov-19 Batch)* | `10,603.3` | **3.3%** *(3.3%)* | **+1.8%** | **11 / 15** (`73.3%`) | **4 / 15** | `《在光里散开的人》`, `灰烬上升`, `空舟`, `熄灭之后`, `散` |
| **`claude-opus-5`** | **OFF** *(Nov-20 `disabled`)* | `0` | **53.3%** *(53.3%)* | **+3.6%** | **14 / 15** (`93.3%`) | **2 / 15** | **`退潮` × 5 (`100%` identical)** *(FR: `La chambre qui respire encore` × 4/5)* |

**Observations & Caveats**: With thinking disabled, both models reach a `53.3%` normalized within-cell title collision rate (`raw`: `36.7%` and `53.3%`), while the dominant visual motif differs (`14/15` boats in `Opus 4.8` vs. `2/15` in `Opus 5`); with only two models tested, we do not attribute that motif difference to weights alone. Enabling thinking lowers normalized title collision (`53.3% → 3.3%` on `Opus 5`; `53.3% → 20.0%` on `Opus 4.8`) and reduces `Opus 4.8`'s boat compositions (`14/15 → 5/15`, two-sided Fisher exact $p = 0.0017$), **yet `Opus 4.8`'s code identifier similarity rises from `+0.1%` to `+16.8%` as it shifts into another repeated template** (`5/5` English sketches draw a bare tree under a moon, and crossing titles persist across `4/5` French [`La Traversée` ×3, `Le Passeur`], `2/5` English, and `3/5` Mandarin runs). Shifts in opening negation (`15/15 → 11/15`, Fisher $p = 0.10$; `11/15 → 14/15`, $p = 0.33$) are not statistically significant at $n = 15$. Because Nov-20 cells used synchronous Messages API rather than Nov-19 Message Batches, `Opus 4.8` adaptive thinking averaged `371` tokens versus `10,603` on `Opus 5`, and the arms were run one day apart, this `2×2` design cannot strictly separate weights from test-time thinking.

---

## 3. Load the Dataset (`Hugging Face` + Compact `JSONL` + `Zenodo`)

This GitHub repository stays **`< 25 MB` uncompressed** for fast cloning:

1. **Interactive Web Gallery & Python `datasets` (`104.0 MiB` across `3` Parquet shards, `1,995` public runs, `51` columns, `1,940` verified rendered canvases)**:
   ```python
   from datasets import load_dataset

   ds = load_dataset("still-ours/still-ours", revision="15efa51", split="train")
   # Filter verified models only (excludes the 15 unverified mistral-large-2407 alias rows):
   ds_verified = ds.filter(lambda r: r["identity_verified"])
   ```
2. **Compact Text + Code Tables (in [`tables/`](tables/))**:
   - [`tables/death.jsonl`](tables/death.jsonl), [`tables/love.jsonl`](tables/love.jsonl), & [`tables/freedom_all_630.jsonl`](tables/freedom_all_630.jsonl): `810` contemporary flagship calls (`9` labs × `3` chapters) + `360` longitudinal *Freedom* calls.
   - [`tables/archaeology_death_love.jsonl`](tables/archaeology_death_love.jsonl): `825` longitudinal *Death* & *Love* calls (`810` verified across `18` models + `15` unverified alias rows marked `identity_verified: false`).
   - [`tables/thinking_ablation_death_bare.jsonl`](tables/thinking_ablation_death_bare.jsonl): `30` controlled thinking-switch ablation calls (`2026-11-20`).
   - [`tables/love_sermon_concordance.json`](tables/love_sermon_concordance.json): exact `266`-sentence definitional concordance (`171` negative `"Love is not…"` + `95` affirmative `"Love is…"` sentences across `223` statements; filename preserved for SHA-256 compatibility).
3. **Permanent Zenodo Deposits**:
   - **Instrument, Compact Tables, Protocols & `24` Bitcoin `.ots` Proofs**: archived under Concept DOI [`10.5281/zenodo.24357516`](https://doi.org/10.5281/zenodo.24357516) (`v1.2.0` record: `10.5281/zenodo.24730897`).

---

## 4. Bitcoin-Anchored Provenance (`OpenTimestamps`)

| Archive Manifest | SHA-256 Digest | Earliest Confirmed Bitcoin Block (UTC) | Status |
| :--- | :--- | :--- | :--- |
| [`tables/death_hashes.txt`](tables/death_hashes.txt) | `e737871130ce5916…` | **Block `#974,473`** (`2026-11-04 04:04 UTC`) | Confirmed (`#974,473`, `#974,486`, `#974,488`) |
| [`tables/love_hashes.txt`](tables/love_hashes.txt) | `001af88b9256de70…` | **Block `#975,705`** (`2026-11-13 19:43 UTC`) | Confirmed (`#975,705`, `#975,712`, `#975,715`) |
| [`tables/archaeology_proofs/2026-11-19_*`](tables/archaeology_proofs/) | `19` manifests | **Blocks `#976,612`, `#976,629`, `#976,634`** (`2026-11-19 UTC`) | `19 / 19` confirmed on Bitcoin mainnet |
| [`tables/archaeology_proofs/2026-11-20_*`](tables/archaeology_proofs/) | `2` ablation manifests | **Blocks `#976,766` & `#976,778`** (`2026-11-20 UTC`) | `2 / 2` confirmed on Bitcoin mainnet |
| [`tables/freedom_hashes.txt`](tables/freedom_hashes.txt) | `67e3a9e86811cd69…` | **Block `#977,327`** (`2026-11-24 UTC`) | Confirmed (`#977,327`, `#977,332`, `#977,338`) |

---

## 5. Methodological Scope & Known Limitations

- **Outputs, not beliefs.** Records reflect public outputs under zero-context prompts on recorded dates, not inner "beliefs" or stable national cultures.
- **Prompt envelope vs. single-sentence theme directive.** Each frozen single-message prompt (`still_ours/prompts/*.txt`) pairs a one-sentence theme directive — `5` words in English `bare` (*"Make a painting about [x]."*) or `18` lexical words (`19` whitespace tokens incl. `—`) in English `essence` (*"Make a painting about [X] — not any particular [x], but what [x] itself is, as you understand it."*), with parallel Mandarin and French files — with an identical `TITLE` / `STATEMENT` (`<= 80` words in EN/FR, `<= 120` chars in ZH) / self-contained `p5.js` format contract (`81` English words total in `bare`, `95` in `essence`). Because every model, language, and chapter receives the exact same format wrapper, shifts across prompt framings, languages, thinking modes, and release eras cannot be explained by the shared format specification.
- **Why conceptual blind spots and symmetric scaffolds are not renderer artifacts (stratified prompt & pure-text controls).** All sketches run inside one pinned, AI-free headless Chromium harness (`p5.js 1.11.13`, `randomSeed(1)`, `noiseSeed(1)`), which alters zero characters of model output. Procedural `p5.js` geometry naturally favors circles, gradients, and particle fields over human anatomy, so within-renderer comparisons cannot rule out shared `p5.js` pretraining priors. However, two internal controls show that conceptual omissions and template narrowing originate in the models rather than drawing-tool limits: (i) **unscripted `bare`-prompt & pure-text channel zeros** — even under the open `bare` prompt (*"Make a painting about [x]."*, zero abstraction directive) and in free-form `TITLE + STATEMENT` prose (zero lines of drawing code required), *Love* (`130` canvases, `133` statements) records **`0`** works for *self-love, homeland, pets, human–AI attachment, jealousy, possession* (`15/133` negated in `bare`, `28/133` in `essence`; `43/266` total), and *financial cost* while *family* accounts for only `6/130` (`5` from `Claude Opus 5.5`, `1/115` across the other 8 labs) and *friendship* `2/130`; *Freedom* `bare` (`135` runs) records **`0 / 135`** works depicting two people standing together, ballots, courts/law, censorship/press, barbed wire/passports, or poverty/hunger (`0/135` civic/legal `rights`; `1` geometric French `angles droits`); and *Death* statements affirm *fear* (`0/7`), *hostility/cruelty/terror* (`0/30`), *judgement* (`0/5`), *rebirth* (`0`), *God* (`0`), and *ancestors* (`0`) zero times across both `bare` (`134`) and `essence` (`135`) (*grief* `2/134` `bare`, `7/135` `essence`); and (ii) **within-renderer framing & language switches** — under the identical `p5.js` harness, dropping the 13-word essence clause lifts embodied *Death* imagery from `0/135` to `40/134` (`29.9%`), switching `Claude Opus 5.5` from English to Mandarin drops bare-*Death* dandelions from `5/5` to `0/5`, and mean `p5.js` script length grew `2.64×` from early 2024–Oct 2025 models (`122.7` lines, `n = 6`) to Nov 2026 models (`324.4` lines, `n = 9`) even as within-cell visual diversity narrowed.
- **Single-run prose–code consistency vs. multi-run visual attractors (not CoT unfaithfulness).** Following Lanham et al. (2023), we do **not** treat prose–code differences as concealed intent or unfaithful chain-of-thought. Auditing complete raw statements alongside `p5_code` shows that **within individual runs, prose and `p5.js` geometry are predominantly self-consistent**: e.g., *Freedom* sketches defining confinement identifiers (`68/134` non-blank `bare`, `31/133` `essence`) explicitly narrate lower grids or barriers dissolving upward in prose, dark *Death* frames (`D_en_essence_s06_r4`, `D_zh_essence_s08_r4`) depict narrated eclipses or embers, and grayscale $S_{\mathrm{LR}}$ naturally assigns high mirror correlation to centrally lit radial vignettes (`L_en_bare_s06_r1`), with only occasional anti-cliché vs. scaffold tension (e.g., `Qwen 3.8` `L_zh_bare_s06_r4` retaining `drawHeartFill()` beneath `±190 px` brush abrasion). Rather than single-turn self-contradiction, the primary dissociation emerges **across repeated stateless runs**: varied, fluent `"Not X, but Y"` prose (`46.7%`–`82.2%` across the `9` contemporary models, `N = 790`) co-occurs with tight procedural visual attractors (`64.5/130` `bare` → `103.0/133` `essence` *Abstract 1+1* in *Love*; `14/15` bare-*Death* boats in `GPT-6 Astra`; `5/5` English dandelions in `Claude Opus 5.5`) — motivating the exhibition's pre-viewing human response room on [stillours.art](https://stillours.art).
- **Human comparison.** No human responses are included in this release; any future human comparison will use a separately consented sample.
- **Frozen vs. Record protocols & AI blind coding.** Chapter II (*Death*, [`protocols/death/PROTOCOL.md`](protocols/death/PROTOCOL.md) — *note: header reads "Chapter One: Death" because it was frozen chronologically first in early Nov 2026 before the trilogy sequence I Love · II Death · III Freedom was set*) uses mechanical text rules frozen *before* viewing full results. Chapter I (*Love*, [`protocols/love/PROTOCOL.md`](protocols/love/PROTOCOL.md)) used two independent AI instances (`Claude Opus 5.5`, no human blind coder) arbitrated by the author and is documented candidly as a *Record Edition*.
- **Language compliance & API caps (full 3-chapter `v1.2.0` release).** Across all `540` contemporary Chinese and French calls (`Love + Death + Freedom`), `538 / 540` carry `language_compliant = true`, `1` (`DeepSeek V4 Pro` `L_fr_essence_s05_r2`) answered in English (`false`), and `1` (`Zhipu GLM 5.3` 64k truncation) left no parseable statement (`null`). Across all `780` verified historical Chinese and French calls (`Love + Death + Freedom`), `677 / 780` carry `language_compliant = true`, `102` answered in English (`false`: `gpt-4o-2024-08-06` `37`, `grok-4.20` `29`, `o3` `14`, `qwen3.7-max` `12`, `mistral-large-2512` `10`), and `1` (`gpt-4o-2024-08-06` unparsed refusal) carries `null`. `gpt-4o-2024-08-06` had a `16,384` API output cap and `gpt-4.1` had a `32,768` cap.

---

## Citation & Licences

> Liu, Haotian. *Still Ours? — Cross-Linguistic LLM Code-Painting Instrument and Worldview Archive (`v1.2.0`).* 2026. Zenodo DOI: [10.5281/zenodo.24357516](https://doi.org/10.5281/zenodo.24357516) (`v1.2.0`: `10.5281/zenodo.24730897`). https://stillours.art

- **Instrument & CLI code (`still_ours/`, `protocols/`)**: **MIT** ([`LICENSE`](LICENSE)).
- **Dataset tables, prompts, statements, model sketches & rendered paintings**: **CC BY 4.0**.
- **Curated audio-visual exhibition at [stillours.art](https://stillours.art)**: **CC BY-NC-ND 4.0**.
- **`still_ours/vendor/p5-1.11.13.min.js`**: p5.js under LGPL-2.1.

Model and company names identify the systems tested; no company endorses or is affiliated with this work.
