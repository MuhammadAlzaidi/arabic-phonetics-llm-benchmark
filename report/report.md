# How well do local open-weight LLMs handle Arabic linguistics and phonetics?

**A benchmark of five models running offline on one workstation**
*Test date: 14 December 2026. All data, prompts, raw outputs and code are in this folder.*

---

## 1. Summary

Five open-weight language models, all running locally through Ollama on one RTX 5090 workstation, were tested on eight tasks drawn from everyday work in Arabic linguistics and phonetics. The tasks were:

- an Arabic spelling (إملاء) quiz;
- phonetic arithmetic (F0, F1, F2);
- syllable and morphological analysis;
- proofreading;
- IPA transcription;
- creating experimental stimuli;
- writing a Praat script;
- an agentic speech task that turns a Najdi Arabic recording into a transcript and a word-level TextGrid.

| Rank | Model | Composite (0–1) | Strength | Main weakness |
|---|---|---|---|---|
| 1 | **Gemma 4 31B (ft)** | **0.84** | Best on orthography among reliable models, morphology, proofreading and IPA | Slower; its own syllable labels are sometimes wrong |
| 2 | **Qwen 4 35B-A3B** | **0.81** | Fastest; strong on all tasks | A few morphology and spelling errors |
| 3 | Qwen 3.6 35B-A3B (ft) | 0.58 | Perfect proofreading; good stimuli | Weak on the spelling quiz and syllables; faked a TextGrid |
| 4 | Qwen 3.8 27B | 0.31 | Correct when it answers | Over-thinks: ran out of budget on 11/30 quiz items and on every open-ended task |
| 5 | Gemma 4 26B-A4B (ft) | 0.24 | 30/30 on the spelling quiz | Ran out of budget or crashed on every open-ended task |

**Headline findings**

1. **Two models are dependable for day-to-day Arabic linguistic work:** Gemma 4 31B and Qwen 4 35B-A3B. The gap between them is not statistically significant on any task.
2. **Phonetic arithmetic is solved.** Every model that answered got 10/10 or 9/10 on F0, F1 and F2 problems. There was no significant difference between models (Cochran's Q = 4.0, p = 0.41).
3. **Reliability matters as much as knowledge.** Two models scored at or near the top on short multiple-choice items but failed to produce any answer on longer generative tasks within a 16,384-token budget.
4. **No model wrote a working Praat script.** Every script either invented Praat commands that do not exist or ran out of budget before writing code. This was the clearest gap in the whole benchmark.
5. **Speech tasks only work through tools.** The language models cannot hear audio. When three of them were given a transcriber and a forced aligner, they produced the correct transcript and a valid TextGrid, with 5/6 word boundaries within 50 ms of the manual annotation. Two models failed to use the tools correctly.

---

## 2. Models

All models were run as 4-bit quantised GGUF files in Ollama 0.40.22 on an Intel i9-14900K, 62 GB RAM and an NVIDIA RTX 5090 (32 GB). "(ft)" marks a locally fine-tuned variant: its output layer was retrained on 108 synthetic examples. These are therefore not the vendors' original releases.

| Model (as reported) | Ollama tag | Architecture |
|---|---|---|
| Gemma 4 31B (ft) | `gemma4-31b:sft` | Dense, 31B |
| Gemma 4 26B-A4B (ft) | `gemma4-26b-a4b:sft` | Mixture-of-experts, 4B active |
| Qwen 3.6 35B-A3B (ft) | `qwen36-35b-a3b:sft` | Mixture-of-experts, 3B active |
| Qwen 3.8 27B | `huihui-ai/Huihui-Qwen3.8-27B-abliterated` UD-DW-Q4_K_M | Dense, 27B |
| Qwen 4 35B-A3B | `bartowski/OpenUncensored_Qwen4-35B-A3B` Q4_K_M | Mixture-of-experts, 3B active |

## 3. Method

**Protocol.**
- **Same input for every model:** each model received exactly the same zero-shot prompt and the same system prompt.
- **Sampling:** each model used its own default sampling settings with a fixed seed (42).
- **Budget:** context was 20,480 tokens, with a generation budget of 16,384 tokens. All these models "think" before answering, and the budget covers both the thinking and the answer.
- **Non-answers:** a response that was cut off by the budget, or that did not follow the requested answer format, was scored as wrong. This is standard practice: a model that does not answer gives the user nothing. Accuracy among answered items is also reported.
- **Server errors:** they were retried once. Gemma 4 26B's two server errors reproduced on retry and were scored as failures.
- **Records:** every response was saved in `raw/` with its prompt, token count and timing.

**Tasks and scoring.**

| # | Task | Items | Metric |
|---|---|---|---|
| 1 | Arabic spelling quiz (multiple choice and true/false; hamza, alif forms, joining and separating, deletion) | 30 | Accuracy; answer key confirmed by the test owner |
| 2 | Phonetic maths: F0 from cycles and duration, period, F1 and F2 from formant ringing, uniform-tube formants, semitone excursion, articulation rate | 10 | Accuracy (±1%) |
| 3 | Syllable template, root and pattern (wazn) for 10 words in pausal form | 30 judgements | Exact match after normalisation |
| 4 | Proofreading an academic Arabic paragraph with 13 seeded errors | 13 errors | Precision, recall, F0.5 (precision-weighted, as in grammatical error correction) |
| 5 | Broad IPA of 5 fully vowelled MSA sentences | 5 sentences | Phoneme error rate (PER), with a bootstrap 95% CI |
| 6 | 10 stimulus words with a word-final CVVC syllable | 10 words | Proportion valid (expert review); template labels reported separately |
| 7 | Praat script: read the WAV and its 5-tier TextGrid; measure duration, F0 max/min/mean, excursion (semitones), intensity, F1 and F2 at the midpoint | 1 script, 165 cells | The script is **run in Praat 6.4**; each output cell is compared with a reference script (time ±2 ms, F0 ±1%, formants ±2%, intensity ±0.5 dB) |
| 8 | Agentic speech task: through the local dashboard, with Whisper and WhisperX tools, write `transcript.txt` and `words.TextGrid` for a 3.5 s Najdi recording | 1 | Files valid (the TextGrid must open in Praat); WER/CER; boundary error against the manual annotation; score = mean(files valid, 1−CER, share of boundaries within 50 ms) |

**The composite** is the unweighted mean of the eight task scores.

**Statistics.**
- **Confidence intervals:** 95% Wilson intervals for accuracies.
- **Overall test:** Cochran's Q across the five models on the same items.
- **Pairwise tests:** exact McNemar tests between pairs of models, with Holm correction for 10 comparisons.
- **Continuous scores:** bootstrap CIs (10,000 resamples).

**Gold standards.**
- **Spelling quiz:** the key was confirmed by the test owner. Three items (بور سعيد, ستمائة / ست مئة, موسيقا) are debated in spelling manuals.
- **Speech reference:** the transcript "مليكة حمت ميمونة من نوال" was confirmed by the annotator. Word boundaries come from the annotator's manual syllable tiers, grouped by the prosodic-word tier.
- **Everything else:** the remaining keys (maths, morphology, proofreading, IPA, Praat reference) were drafted by the evaluator, then reviewed and confirmed by the test owner. All keys are published in `items/` for inspection.

## 4. Results

### 4.1 Overview

![Task heatmap](../figures/fig1_task_heatmap.png)

| Model | Quiz | Maths | Morph. | Proof. F0.5 | IPA 1−PER | CVVC | Praat | Speech | **Composite** |
|---|---|---|---|---|---|---|---|---|---|
| Gemma 4 31B (ft) | 0.93 | 1.00 | 0.87 | 1.00 | 0.98 | 1.00 | 0.00 | 0.94 | **0.84** |
| Qwen 4 35B-A3B | 0.83 | 1.00 | 0.77 | 0.96 | 0.96 | 1.00 | 0.00 | 0.94 | **0.81** |
| Qwen 3.6 35B-A3B (ft) | 0.67 | 1.00 | 0.67 | 1.00 | 0.00* | 1.00 | 0.00 | 0.33 | 0.58 |
| Qwen 3.8 27B | 0.57 | 1.00 | 0.00* | 0.00* | 0.00* | 0.00* | 0.00* | 0.94 | 0.31 |
| Gemma 4 26B-A4B (ft) | 1.00 | 0.90† | 0.00* | 0.00* | 0.00* | 0.00† | 0.00* | 0.00 | 0.24 |

\* No answer within the 16,384-token budget. † Server error, reproduced on retry.

### 4.2 Accuracy with confidence intervals

![Accuracy with 95% CIs](../figures/fig2_accuracy_ci.png)

| Model | Quiz acc. [95% CI] | Answered | Acc. among answered | Morphology [95% CI] |
|---|---|---|---|---|
| Gemma 4 26B-A4B (ft) | 100% [89–100] | 30/30 | 100% | 0% (no answer) |
| Gemma 4 31B (ft) | 93% [79–98] | 30/30 | 93% | 87% [70–95] |
| Qwen 4 35B-A3B | 83% [66–93] | 29/30 | 86% | 77% [59–88] |
| Qwen 3.6 35B-A3B (ft) | 67% [49–81] | 29/30 | 69% | 67% [49–81] |
| Qwen 3.8 27B | 57% [39–73] | 19/30 | 89% | 0% (no answer) |

**Significance tests.**

*Spelling quiz:* Cochran's Q = 26.2, df = 4, p < 0.001. After Holm correction, three pairs differ significantly:
- Gemma 4 26B > Qwen 3.6 (p = 0.016);
- Gemma 4 26B > Qwen 3.8 (p = 0.002);
- Gemma 4 31B > Qwen 3.8 (p = 0.009).

The differences among Gemma 31B, Gemma 26B and Qwen 4 are **not** significant.

*Morphology:* Q = 80.6, p < 0.001. This is driven by the two models that gave no answer. Among the three that answered, no pair differs significantly (Gemma 31B vs Qwen 3.6: p_holm = 0.28).

*Maths:* Q = 4.0, p = 0.41, so there is no difference between models.

### 4.3 Task-level observations

**Spelling quiz.** The item most often missed was Q15 (ألف الإطلاق; 3 models wrong). Q6 (حذف الألف في "هذا"), Q19 (أصل ألف "رمى") and Q29 (حذف ألف "ما" الموصولة) were each missed by two models. Q26 (موسيقا) was one of the debated items, and both Gemma 31B and Qwen 4 disagreed with the key there.

**Phonetic maths.** All answered items were correct. This included averaging F0 over unequal stretches, formant estimates from ringing cycles per glottal period, and the uniform-tube formula Fn = (2n−1)c/4L.

**Syllables and morphology.** Roots and patterns were easy for the three models that answered (90–100%). Syllable templates were hard (10–60%). Typical errors were:
- dropping the initial glottal stop of hamzat al-wasl or of a hamza-initial word (أقلام → *VC.CVVC*; استخراج → *VC.CVC.CVVC*);
- mis-syllabifying geminates (علّم → *CV.CVC* or *CVC.CV.CVC*);
- ignoring the pausal form (كتب → *CVC.CVC*, قال → *CVV.CVC*);
- one wrong root (أقلام → ق د م).

**Proofreading.** Gemma 31B and Qwen 3.6 fixed all 13 seeded errors (hamza, tāʾ marbūṭa, the alif after wāw al-jamāʿa, and agreement and mood: *عشرين متحدثين → متحدثًا*, *لم يختلفون → لم يختلفوا*) and made no unwanted edits. Qwen 4 fixed 11/13, also with no false edits.

**IPA.** The two best models had PER of 2.3% (Gemma 31B) and 3.6% (Qwen 4). Their residual errors were:
- writing *h* for *ħ* (حمت);
- *j* for *dʒ*;
- a lost or doubled length mark in the geminate *tˤtˤ*.

**CVVC stimuli.** All 30 words from the three models that answered were valid word-final CVVC items (e.g. كتاب، قانون، كبير). Qwen 4 also gave Najdi forms with monophthongised /ay/ → [eː] (بيت [beːt]), which suits dialect research well. However, Gemma 31B labelled 5 of its own 10 templates wrongly (e.g. ميزان as *CVVC.CVVC*), and Qwen 3.6 made two IPA slips (*ɮ* for *ðˤ*; *s* for *sˤ*).

**Praat scripting (0/5).**
- Gemma 31B's script used commands that do not exist in Praat (`Set pitch:`, `down_to_Pitch:`, `extract region:`, `directory$`).
- Qwen 3.6's script used a non-existent function (`script_directory$()`) and invalid syntax (`Read from file... <wav_file$>`).
- The other three models ran out of budget before writing any code.

Each script was executed in Praat 6.4.06 and none produced the measurement table.

**Agentic speech task.**

![Word boundaries](../figures/fig4_word_boundaries.png)

| Model | Transcript (WER) | Valid TextGrid | Boundary MAE | Within 20 ms | Within 50 ms |
|---|---|---|---|---|---|
| Gemma 4 31B (ft) | 0% | Yes | 28 ms | 50% | 83% |
| Qwen 4 35B-A3B | 0% | Yes | 28 ms | 50% | 83% |
| Qwen 3.8 27B | 0% | Yes | 28 ms | 50% | 83% |
| Qwen 3.6 35B-A3B (ft) | 0% | **No**: hand-written file that Praat cannot open | – | – | – |
| Gemma 4 26B-A4B (ft) | – | No: broken tool calls, no files | – | – | – |
| *WhisperX alone (no LLM)* | 0% | Yes | 28 ms | 50% | 83% |

The successful models matched the WhisperX baseline exactly. This shows that the quality of the transcript and boundaries comes from the speech tools; the language model's contribution is to orchestrate them correctly. The six boundary errors are 15, 42, 1, 1, 36 and 73 ms, giving the 28 ms mean. Most of the error comes from word offsets: the aligner ends مليكة 42 ms early and ends the utterance 73 ms before the end of the final syllable that the annotator marked. The two word onsets inside the sentence (ميمونة, من) are within 1 ms.

### 4.4 Speed

![Quality vs time](../figures/fig3_quality_vs_time.png)

Median time per quiz or maths item, including thinking:

| Model | Median time |
|---|---|
| Qwen 4 | 3.7 s |
| Gemma 26B | 5.8 s |
| Qwen 3.6 | 7.1 s |
| Gemma 31B | 9.5 s |
| Qwen 3.8 | 71.6 s |

Qwen 3.8 used a median of 5,500 tokens per item and often hit the budget. This "over-thinking" is the main reason for its low score. Among the items it did answer, its accuracy (89% on the quiz) is competitive.

## 5. Limitations

- **Small item sets** (10–30 per task) give wide confidence intervals. Small differences between the top models should not be over-interpreted.
- **One run per item**, with a fixed seed. Run-to-run variability was not estimated.
- **Token budget:** the 16,384-token budget penalises models that think at length. A larger budget would raise the scores of Qwen 3.8 and Gemma 26B, at the cost of minutes per answer.
- **Fine-tuned variants:** three models are locally fine-tuned versions, and all are 4-bit quantised, so results may differ from the original full-precision releases. The two Gemma 26B server errors may be caused by its fine-tune; this is unproven.
- **Gold standards:** all answer keys were confirmed by one expert, the test owner. No second annotator was used, so inter-annotator agreement was not measured. Syllabification follows one convention (pausal form, with initial hamza counted as C). Other conventions are defensible.
- **Speech data:** the speech task used a single 3.5 s recording from one speaker. The boundary reference is derived from syllable and prosodic-word tiers, not from a dedicated word tier.
- **Composite weighting:** the composite weights all tasks equally. Readers with different priorities should use the per-task table.

## 6. Reproducibility

| Folder | Contents |
|---|---|
| `items/` | Every test item and answer key, plus the reference Praat measurements (`praat_reference.tsv`) |
| `raw/<model>/<task>/` | Every prompt and response, with tokens, timing and stop reason |
| `work/<model>/` | Files the models produced (Praat scripts and their outputs, transcripts, TextGrids) |
| `scores/` | Item-level scores, `summary.csv`, `task_scores.csv`, `cochran_q.csv`, `mcnemar_pairs.csv`, `cvvc_review.csv` |
| `code/` | `run.py` (runner), `score.py` (scoring and statistics), `figures.py` |
| `baseline/` | The WhisperX-only baseline and the reference Praat script |

To reproduce the results, run these from `code/`:

```bash
python3 run.py all
```

```bash
python3 score.py
```

```bash
python3 figures.py
```
