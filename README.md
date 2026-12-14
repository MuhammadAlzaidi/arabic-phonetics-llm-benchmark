# Arabic Linguistics & Phonetics LLM Benchmark (pilot)

How well do local, open-weight language models handle everyday tasks in Arabic linguistics and phonetics?
Five models were run offline (Ollama, 4-bit GGUF, one RTX 5090 workstation) on eight tasks, with identical zero-shot
prompts, a fixed seed, item-level scoring, Wilson 95% confidence intervals, and Cochran's Q / McNemar tests (Holm-corrected).

📄 **Report:** [English](report/report.md) · [العربية](report/report_ar.md) · [Word (Arabic)](report/report_ar.docx)
🤗 **Dataset (items, scores, model outputs):** https://huggingface.co/datasets/malzaidi1/arabic-phonetics-llm-benchmark

## Tasks

1. Arabic spelling (إملاء) quiz, 30 items
2. Phonetic maths: F0 from cycles and duration, F1/F2 from formant ringing, tube formants, semitone excursion (10)
3. Syllable template, root and pattern for 10 words (30 judgements)
4. Proofreading an academic Arabic paragraph with 13 seeded errors (precision / recall / F0.5)
5. Broad IPA transcription of 5 vowelled MSA sentences (phoneme error rate)
6. Ten stimulus words with a word-final CVVC syllable (expert review)
7. A Praat script measuring duration, F0, excursion, intensity, F1 and F2 from a 5-tier TextGrid (run in Praat 6.4 and checked cell by cell)
8. An agentic speech task: transcribe a Najdi Arabic recording and build a word-level TextGrid with Whisper/WhisperX tools

## Results

| Rank | Model | Quiz | Maths | Morph. | Proof. F0.5 | IPA 1−PER | CVVC | Praat | Speech agent | **Composite** |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Gemma 4 31B (ft) | 0.93 | 1.00 | 0.87 | 1.00 | 0.98 | 1.00 | 0.00 | 0.94 | **0.84** |
| 2 | Qwen 4 35B-A3B | 0.83 | 1.00 | 0.77 | 0.96 | 0.96 | 1.00 | 0.00 | 0.94 | **0.81** |
| 3 | Qwen 3.6 35B-A3B (ft) | 0.67 | 1.00 | 0.67 | 1.00 | 0.00* | 1.00 | 0.00 | 0.33 | 0.58 |
| 4 | Qwen 3.8 27B | 0.57 | 1.00 | 0.00* | 0.00* | 0.00* | 0.00* | 0.00* | 0.94 | 0.31 |
| 5 | Gemma 4 26B-A4B (ft) | 1.00 | 0.90† | 0.00* | 0.00* | 0.00* | 0.00† | 0.00* | 0.00 | 0.24 |

\* No answer within the 16,384-token budget. † Server error, reproduced on retry. "(ft)" = locally fine-tuned variant, not the vendor release.

![Task scores](figures/fig1_task_heatmap.png)

**Key findings**

- Gemma 4 31B and Qwen 4 35B-A3B were the most dependable; the difference between them is not significant on any task.
- Phonetic arithmetic is solved: every model that answered scored 9–10/10 (Cochran's Q = 4.0, p = 0.41).
- Roots and patterns were easy (90–100%); CV syllable templates were not (10–60%).
- No model wrote a Praat script that runs.
- Models cannot hear audio; with Whisper and a forced aligner as tools, three produced a correct transcript and a valid TextGrid, with 5 of 6 boundaries within 50 ms of the manual annotation.

This is a **pilot**: 10–30 items per task, one run per item. See the report for methods, statistics and limitations.

## Repository layout

| Path | Contents |
|---|---|
| `report/` | Full report in English and Arabic (Markdown and Word) |
| `figures/` | The four figures |
| `items/` | Test items and answer keys (see `KEYS_STATUS.md`), reference Praat measurements |
| `scores/` | Item-level scores, summary, Cochran's Q and McNemar tables, CVVC expert review |
| `raw/<model>/<task>/` | Every prompt and response with tokens, timing and stop reason |
| `work/<model>/` | Files the models produced: Praat scripts, transcripts, TextGrids |
| `baseline/` | WhisperX-only baseline outputs and the reference Praat script |
| `code/` | `run.py` (runner), `score.py` (scoring and statistics), `figures.py`, `make_docx_ar.py` |

### Not included

- **The speech recording and its manual annotation.** `A1R1.wav` is a research recording from an unpublished Najdi Arabic dataset and is not redistributed. The derived word timings (`items/speech_ref.json`) and reference measurements (`items/praat_reference.tsv`) are included, so all scores can be checked.
- **The spelling-quiz question text.** Only the answer key (`items/quiz_key.json`) and each model's answers (`scores/quiz_items.csv`) are published; raw quiz prompts and responses are omitted because they repeat the questions.
- **Model weights.** The "(ft)" models are local fine-tunes and are not distributed.

## Reproducing

Scoring and figures run from the published files (Python 3.10+, `pip install -r requirements.txt`; [Praat](https://www.fon.hum.uva.nl/praat/) on the PATH to validate TextGrids):

```bash
cd code
python3 score.py
python3 figures.py
```

Re-running the models needs [Ollama](https://ollama.com) with the five models pulled (tags in `code/run.py`). The speech-agent task also
needs the author's local dashboard and Whisper/WhisperX tool scripts, which are not part of this repository; the other seven tasks
run against Ollama directly. Without the quiz text and the recording, `run.py` skips the quiz, and the Praat task needs your own
`audio/A1R1.wav` and `audio/A1R1.TextGrid` (or the `BENCH_WAV` / `BENCH_TEXTGRID` environment variables).

```bash
cd code
python3 run.py all
```

## Authorship and AI assistance

The test design, answer-key confirmation, manual annotation and interpretation are the author's. The benchmark harness, scoring code,
figures, first drafts of the answer keys and the report were produced with the help of an AI assistant (Claude); all answer keys were
then reviewed and confirmed by the author.

## Licence and citation

Code: MIT ([LICENSE](LICENSE)). Items, scores, model outputs, figures and report: CC BY 4.0 ([LICENSE-DATA.md](LICENSE-DATA.md)).
Model outputs remain subject to the licences of the respective models. Please cite using [CITATION.cff](CITATION.cff).
