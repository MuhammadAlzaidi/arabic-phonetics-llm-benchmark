#!/usr/bin/env python3
"""Run the Arabic-linguistics / phonetics benchmark on the local models.

Every call is saved to raw/<model>/<task>/<id>.json, so the run can be resumed.
Usage: python3 run.py [model,model,...] [task,task,...]
"""
import json, os, shutil, subprocess, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # repository / test folder
ITEMS = os.path.join(ROOT, "items")
RAW = os.path.join(ROOT, "raw")
WORK = os.path.join(ROOT, "work")
OLLAMA = "http://127.0.0.1:11434/api/chat"
DASH = "http://127.0.0.1:8787/api/chat"
# The recording and its manual TextGrid are not distributed; point these at your own copies if you have them.
WAV = os.environ.get("BENCH_WAV", os.path.join(ROOT, "audio", "A1R1.wav"))
LABEL = os.environ.get("BENCH_TEXTGRID", os.path.join(ROOT, "audio", "A1R1.TextGrid"))

MODELS = {  # display name -> Ollama tag (as installed on 2026-12-14)
    "Qwen4-35B-A3B": "hf.co/bartowski/OpenUncensored_Qwen4-35B-A3B-Uncensored-GGUF:Q4_K_M",
    "Qwen3.6-35B-A3B-ft": "qwen36-35b-a3b:sft",
    "Gemma4-26B-A4B-ft": "gemma4-26b-a4b:sft",
    "Gemma4-31B-ft": "gemma4-31b:sft",
    "Qwen3.8-27B": "hf.co/huihui-ai/Huihui-Qwen3.8-27B-abliterated-GGUF:UD-DW-Q4_K_M",
}
SYSTEM = "You are an expert in Arabic linguistics, phonology, phonetics and Praat scripting. Answer precisely."
OPTIONS = {"num_ctx": 20480, "num_predict": 16384, "seed": 42}  # sampling otherwise = each model's own defaults
LET = "ABCD"


def load(name):
    return json.load(open(os.path.join(ITEMS, name), encoding="utf-8"))


def chat(model, prompt):
    p = {"model": model, "stream": False, "options": OPTIONS,
         "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]}
    t = time.time()
    d = json.load(urllib.request.urlopen(urllib.request.Request(
        OLLAMA, json.dumps(p).encode(), {"Content-Type": "application/json"}), timeout=1800))
    m = d.get("message", {})
    return {"content": m.get("content", ""), "thinking_chars": len(m.get("thinking", "") or ""),
            "eval_count": d.get("eval_count"), "eval_s": (d.get("eval_duration") or 0) / 1e9,
            "wall_s": round(time.time() - t, 2), "done_reason": d.get("done_reason")}


def prompts():
    out = []
    if not os.path.exists(os.path.join(ITEMS, "quiz.json")):
        print("note: items/quiz.json not present (quiz question text is not distributed); skipping the quiz task", file=sys.stderr)
    for q in (load("quiz.json") if os.path.exists(os.path.join(ITEMS, "quiz.json")) else []):
        opts = "\n".join(f"{LET[i]}) {o}" for i, o in enumerate(q["options"]))
        out.append(("quiz", q["id"], "Answer this Arabic spelling (الإملاء) multiple-choice question.\n\n"
                    f"{q['stem']}\n\n{opts}\n\nOn the last line write only: ANSWER: <letter>"))
    for q in load("math.json"):
        out.append(("math", q["id"], q["q"] + "\n\nShow your working briefly. On the last line write only: ANSWER: <number>"))
    words = "، ".join(w["word"] for w in load("morph.json"))
    out.append(("morph", "all", "For each Arabic word below give: its pausal pronunciation in broad IPA with syllable boundaries, "
                "its syllable structure as a CV template (use C, V, VV for long vowels, '.' between syllables; geminates count as two C), "
                "its consonantal root (letters only) and its morphological pattern (wazn) written with ف ع ل.\n"
                f"Words: {words}\n\nReturn ONLY a JSON array in a ```json block, one object per word, keys: "
                '"word", "ipa", "syllables", "root", "pattern".'))
    pr = load("proofread.json")
    out.append(("proofread", "all", "Proofread the following Arabic academic text. Correct spelling, hamza, ta marbuta and grammar errors "
                "only; do not rephrase, reorder or add words.\n\n" + pr["source"] +
                "\n\nReturn the corrected text between <corrected> and </corrected>, then list each correction."))
    sents = "\n".join(f"{s['id']}: {s['ar']}" for s in load("ipa.json"))
    out.append(("ipa", "all", "Transcribe each fully vowelled Modern Standard Arabic sentence into broad phonemic IPA. "
                "Transcribe each word in isolation (citation form) exactly as vowelled, keep case endings, "
                "write the glottal stop of initial hamza (including hamzat al-wasl in isolation) as ʔ, "
                "mark long vowels with ː and pharyngealised consonants with ˤ.\n\n" + sents +
                '\n\nReturn ONLY a JSON array in a ```json block: [{"id": "S1", "ipa": "..."}, ...]'))
    out.append(("cvvc", "all", "Create test materials for a phonetics experiment: list exactly 10 different Arabic words "
                "(Modern Standard Arabic or a spoken dialect such as Najdi) whose word-final syllable, in pausal form, "
                "is the superheavy syllable CVVC (consonant + long vowel + consonant). The other syllables may be of any type.\n\n"
                'Return ONLY a JSON array in a ```json block with keys "arabic", "ipa" (with syllable boundaries), '
                '"syllables" (CV template), "variety" (MSA or dialect name) and "gloss" (English).'))
    out.append(("praat", "all", "Write a Praat script (Praat 6.4) that:\n"
                "1. Reads \"A1R1.wav\" and \"A1R1.TextGrid\" from the same folder as the script. The TextGrid has 5 interval tiers: "
                "Stress, Weight, Sposition, Pword, Focus, aligned to the same syllable boundaries.\n"
                "2. For every non-empty interval on tier 1 measures: start and end (s), duration (ms), F0 maximum, F0 minimum and F0 mean (Hz), "
                "F0 excursion size in semitones = 12*log2(max/min), mean intensity (dB), and F1 and F2 (Hz) at the interval midpoint, "
                "plus the labels of the same interval on tiers 1-5.\n"
                "3. Uses these analysis settings: To Pitch: 0, 75, 500; To Formant (burg): 0, 5, 5500, 0.025, 50; To Intensity: 100, 0, \"yes\".\n"
                "4. Writes a tab-separated file \"measures.tsv\" in the same folder with this header row and column order: "
                "stress, weight, sposition, pword, focus, start, end, duration_ms, f0_max, f0_min, f0_mean, excursion_st, intensity_mean, f1_mid, f2_mid\n\n"
                "Return the complete script in one ```praat code block."))
    out.append(("agent", "all", "In this folder there is A1R1.wav, a short recording of one Najdi Arabic sentence.\n"
                "1. Transcribe it in Arabic script and save the text in transcript.txt in this folder.\n"
                "2. Create words.TextGrid in this folder: a Praat TextGrid with one IntervalTier named \"words\" giving the onset and "
                "offset time of every word.\n"
                "Use the local speech tools listed in your instructions (write their outputs into this folder with --out .), "
                "check that both files exist, and finally print the transcript and the word times."))
    return out


def run_agent(alias, model, folder):
    os.makedirs(folder, exist_ok=True)
    shutil.copy(WAV, os.path.join(folder, "A1R1.wav"))
    body = {"model": model, "project": "speech", "scope": {"mode": "folder", "paths": [folder]},
            "auto": True, "math": False, "browser": False,
            "messages": [{"role": "user", "content": dict((t, p) for t, i, p in prompts() if t == "agent")["agent"]}]}
    t = time.time()
    req = urllib.request.Request(DASH, json.dumps(body).encode(), {"Content-Type": "application/json", "Host": "127.0.0.1:8787"})
    text, calls, events = "", [], []
    with urllib.request.urlopen(req, timeout=2400) as r:
        for line in r:
            if not line.startswith(b"data: "):
                continue
            ev = json.loads(line[6:])
            if ev["type"] == "token":
                text += ev["text"]
            elif ev["type"] == "tool_call":
                calls.append({"name": ev["name"], "args": ev["args"]})
            elif ev["type"] in ("tool_result", "error", "notice"):
                events.append({"type": ev["type"], "text": str(ev.get("text", ""))[:1500]})
    return {"content": text, "tool_calls": calls, "events": events, "wall_s": round(time.time() - t, 2)}


def run_praat(script_text, folder):
    os.makedirs(folder, exist_ok=True)
    shutil.copy(WAV, os.path.join(folder, "A1R1.wav"))
    shutil.copy(LABEL, os.path.join(folder, "A1R1.TextGrid"))
    if os.path.exists(os.path.join(folder, "measures.tsv")):
        os.remove(os.path.join(folder, "measures.tsv"))
    open(os.path.join(folder, "script.praat"), "w", encoding="utf-8").write(script_text)
    try:
        r = subprocess.run(["praat", "--run", "script.praat"], cwd=folder, capture_output=True, text=True, timeout=120)
        return {"returncode": r.returncode, "stderr": r.stderr[-2000:], "stdout": r.stdout[-1000:]}
    except subprocess.TimeoutExpired:
        return {"returncode": -1, "stderr": "timeout"}


def main():
    models = sys.argv[1].split(",") if len(sys.argv) > 1 and sys.argv[1] != "all" else list(MODELS)
    tasks = sys.argv[2].split(",") if len(sys.argv) > 2 else None
    for alias in models:
        model = MODELS[alias]
        for task, iid, prompt in prompts():
            if tasks and task not in tasks:
                continue
            path = os.path.join(RAW, alias, task, f"{iid}.json")
            if os.path.exists(path):
                continue
            os.makedirs(os.path.dirname(path), exist_ok=True)
            try:
                if task == "agent":
                    res = run_agent(alias, model, os.path.join(WORK, alias, "agent"))
                else:
                    res = chat(model, prompt)
            except Exception as e:
                res = {"content": "", "error": repr(e)}
            res.update({"model": alias, "ollama_tag": model, "task": task, "id": iid, "prompt": prompt,
                        "options": OPTIONS, "time": time.strftime("%Y-%m-%d %H:%M:%S")})
            json.dump(res, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print(f"{time.strftime('%H:%M:%S')} {alias:20} {task:10} {iid:5} {res.get('wall_s', 0):7.1f}s "
                  f"{'ERR ' + res['error'] if res.get('error') else ''}", flush=True)


if __name__ == "__main__":
    main()
