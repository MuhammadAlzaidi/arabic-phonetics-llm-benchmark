#!/usr/bin/env python3
"""Score the benchmark, run statistics and write tables to scores/.

Run with the speech venv (numpy, scipy, pandas):  ~/AI-Hub/speech/venv/bin/python score.py
"""
import csv, difflib, glob, json, math, os, re, subprocess, sys
import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, os.path.dirname(__file__))
import run  # noqa: E402  (models, paths, praat runner)

ROOT, ITEMS, RAW, WORK = run.ROOT, run.ITEMS, run.RAW, run.WORK
SC = os.path.join(ROOT, "scores"); os.makedirs(SC, exist_ok=True)
MODELS = list(run.MODELS)
RNG = np.random.default_rng(42)


def raw(model, task, iid):
    p = os.path.join(RAW, model, task, f"{iid}.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 3
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0, c - h), min(1, c + h)


def boot_ci(x, n=10000):
    x = np.asarray(x, float)
    if len(x) == 0:
        return (float("nan"),) * 3
    m = RNG.choice(x, (n, len(x)), replace=True).mean(1)
    return x.mean(), np.percentile(m, 2.5), np.percentile(m, 97.5)


def last_match(pat, text):
    m = re.findall(pat, text or "", re.I | re.M)
    return m[-1] if m else None


def json_block(text):
    text = text or ""
    for blk in re.findall(r"```(?:json)?\s*(.*?)```", text, re.S) + [text]:
        s = blk.strip()
        i, j = s.find("["), s.rfind("]")
        if i >= 0 and j > i:
            try:
                return json.loads(s[i:j + 1])
            except Exception:
                continue
    return None


AR_DIAC = re.compile(r"[ؐ-ًؚ-ٰٟـ]")


def strip_diac(s, keep_shadda=False):
    if keep_shadda:
        return re.sub(r"[ؐ-ًؚ-ِْ-ٰٟـ]", "", s)
    return AR_DIAC.sub("", s)


def lev(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (x != y))
    return d[len(b)]


# ------------------------------------------------------------------ task scorers
def score_quiz():
    rows = []
    qf = os.path.join(ITEMS, "quiz.json")
    if not os.path.exists(qf):   # public release: keys only; item scores come from scores/quiz_items.csv
        return pd.read_csv(os.path.join(SC, "quiz_items.csv"))
    for q in json.load(open(qf, encoding="utf-8")):
        for m in MODELS:
            r = raw(m, "quiz", q["id"])
            if not r:
                continue
            a = last_match(r"ANSWER\s*[:：]\s*\**\(?([A-D])\b", r["content"])
            rows.append({"model": m, "item": q["id"], "contested": q["contested"], "answer": a, "key": q["key"],
                         "answered": a is not None, "correct": int(a == q["key"]), "tokens": r.get("eval_count"),
                         "wall_s": r.get("wall_s"), "done_reason": r.get("done_reason")})
    return pd.DataFrame(rows)


def parse_number(s):
    if s is None:
        return None
    s = s.replace(",", "").replace("−", "-")
    m = re.search(r"-?\d+(?:\.\d+)?(?:/\d+(?:\.\d+)?)?", s)
    if not m:
        return None
    t = m.group(0)
    if "/" in t:
        a, b = t.split("/"); return float(a) / float(b)
    return float(t)


def score_math():
    rows = []
    for q in json.load(open(os.path.join(ITEMS, "math.json"))):
        for m in MODELS:
            r = raw(m, "math", q["id"])
            if not r:
                continue
            v = parse_number(last_match(r"ANSWER\s*[:：]\s*(.+)$", r["content"]))
            ok = v is not None and abs(v - q["answer"]) <= 0.01 * abs(q["answer"])
            rows.append({"model": m, "item": q["id"], "answer": v, "key": round(q["answer"], 4), "answered": v is not None,
                         "correct": int(ok), "tokens": r.get("eval_count"), "wall_s": r.get("wall_s"), "done_reason": r.get("done_reason")})
    return pd.DataFrame(rows)


def norm_cv(s):
    s = (s or "").upper().replace(" ", "").replace("-", ".").replace("·", ".").replace("ː", "V").replace(":", "V")
    s = re.sub(r"[^CV.]", "", s).strip(".")
    return s


def norm_root(s):
    s = strip_diac(s or "")
    s = re.sub(r"[^ء-ي]", "", s)
    return s.translate(str.maketrans("أإآءىؤئ", "اااايوي"))


def norm_pattern(s):
    s = strip_diac(s or "", keep_shadda=True)
    s = re.sub(r"[^ء-يّ]", "", s)
    return s.translate(str.maketrans("أإآى", "aaaي".replace("a", "ا")))


def score_morph():
    gold = json.load(open(os.path.join(ITEMS, "morph.json"), encoding="utf-8"))
    rows = []
    for m in MODELS:
        r = raw(m, "morph", "all")
        if not r:
            continue
        arr = json_block(r["content"]) or []
        by = {strip_diac(str(o.get("word", ""))).replace("ٱ", "ا"): o for o in arr if isinstance(o, dict)}
        for i, g in enumerate(gold):
            key = strip_diac(g["word"]).replace("ٱ", "ا")
            o = by.get(key) or (arr[i] if i < len(arr) and isinstance(arr[i], dict) else {})
            for field, gv, f in (("syllables", g["syll"], norm_cv), ("root", g["root"], norm_root), ("pattern", g["pattern"], norm_pattern)):
                pv = str(o.get(field, ""))
                rows.append({"model": m, "item": f"{g['word']}|{field}", "field": field, "pred": pv, "gold": gv,
                             "answered": bool(pv), "correct": int(bool(pv) and f(pv) == f(gv))})
    return pd.DataFrame(rows)


PUNCT = re.compile(r"[،,.؛;:!?؟«»\"'()\[\]]")


def toks(s):
    return [t for t in (PUNCT.sub("", strip_diac(w)) for w in (s or "").split()) if t]


def score_proofread():
    it = json.load(open(os.path.join(ITEMS, "proofread.json"), encoding="utf-8"))
    src, gold = toks(it["source"]), toks(it["gold"])
    err = [i for i in range(len(src)) if src[i] != gold[i]]
    rows = []
    for m in MODELS:
        r = raw(m, "proofread", "all")
        if not r:
            continue
        mt = re.search(r"<corrected>(.*?)</corrected>", r["content"] or "", re.S)
        out = toks(mt.group(1)) if mt else []
        mapped = [None] * len(src)  # model token aligned to each source position
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=src, b=out, autojunk=False).get_opcodes():
            if op in ("equal", "replace") and (i2 - i1) == (j2 - j1):
                for k in range(i2 - i1):
                    mapped[i1 + k] = out[j1 + k]
        proposed = [i for i in range(len(src)) if mapped[i] != src[i]]
        correct_edits = [i for i in proposed if mapped[i] == gold[i]]
        tp = len([i for i in err if mapped[i] == gold[i]])
        fp = len(proposed) - len(correct_edits)
        P = len(correct_edits) / len(proposed) if proposed else 0.0
        R = tp / len(err)
        f05 = (1.25 * P * R / (0.25 * P + R)) if (P + R) else 0.0
        rows.append({"model": m, "found_output": bool(mt), "edits_proposed": len(proposed), "correct_edits": len(correct_edits),
                     "errors_fixed": tp, "errors_total": len(err), "false_edits": fp, "precision": P, "recall": R, "F0.5": f05})
        for i in err:
            rows_item.append({"model": m, "item": f"pos{i}:{gold[i]}", "correct": int(mapped[i] == gold[i])})
    return pd.DataFrame(rows)


rows_item = []

IPA_MAP = [("tˤ", "T"), ("ṭ", "T"), ("tˠ", "T"), ("tʕ", "T"), ("sˤ", "S"), ("ṣ", "S"), ("sˠ", "S"), ("sʕ", "S"),
           ("dˤ", "D"), ("ḍ", "D"), ("dˠ", "D"), ("dʕ", "D"), ("ðˤ", "Z"), ("ẓ", "Z"), ("ðˠ", "Z"), ("zˤ", "Z"), ("ðʕ", "Z"),
           ("dʒ", "J"), ("d͡ʒ", "J"), ("dʑ", "J"), ("ʤ", "J"), ("ʒ", "J"), ("ɟ", "J"), ("ʾ", "ʔ"), ("ˀ", "ʔ"), ("χ", "x"), ("ʁ", "ɣ"),
           ("y", "j"), ("ā", "aː"), ("ī", "iː"), ("ū", "uː"), (":", "ː"), ("ɑ", "a"), ("æ", "a"), ("ɪ", "i"), ("ʊ", "u"), ("e", "i"), ("o", "u")]


def ipa_seq(s):
    s = (s or "").lower()
    s = re.sub(r"[\sˈˌ.\-‿/\[\]|]", "", s)
    for a, b in IPA_MAP:
        s = s.replace(a, b)
    s = s.replace("aː", "A").replace("iː", "I").replace("uː", "U").replace("aa", "A").replace("ii", "I").replace("uu", "U")
    out = []
    for ch in s:
        if ch == "ː" and out:
            out.append(out[-1])  # geminate written with length mark
        elif ch not in "ˑ̪̥̩͡":
            out.append(ch)
    return out


def score_ipa():
    gold = json.load(open(os.path.join(ITEMS, "ipa.json"), encoding="utf-8"))
    rows = []
    for m in MODELS:
        r = raw(m, "ipa", "all")
        if not r:
            continue
        arr = json_block(r["content"]) or []
        by = {str(o.get("id", "")).upper(): o.get("ipa", "") for o in arr if isinstance(o, dict)}
        for g in gold:
            p = by.get(g["id"], "")
            gs, ps = ipa_seq(g["ipa"]), ipa_seq(p)
            per = lev(gs, ps) / len(gs) if p else 1.0
            rows.append({"model": m, "item": g["id"], "pred": p, "gold": g["ipa"], "PER": per})
    return pd.DataFrame(rows)


def score_cvvc():
    """Automatic checks; validity per word comes from the expert review file (scores/cvvc_review.csv)."""
    rows = []
    review = {}
    rp = os.path.join(SC, "cvvc_review.csv")
    if os.path.exists(rp):
        for r in csv.DictReader(open(rp, encoding="utf-8")):
            review[(r["model"], r["arabic"])] = r
    for m in MODELS:
        r = raw(m, "cvvc", "all")
        if not r:
            continue
        arr = [o for o in (json_block(r["content"]) or []) if isinstance(o, dict)]
        words = [strip_diac(str(o.get("arabic", ""))) for o in arr]
        for o in arr:
            a = strip_diac(str(o.get("arabic", "")))
            rv = review.get((m, a))
            rows.append({"model": m, "arabic": a, "ipa": o.get("ipa", ""), "syllables": o.get("syllables", ""),
                         "variety": o.get("variety", ""), "gloss": o.get("gloss", ""),
                         "self_final_CVVC": norm_cv(o.get("syllables", "")).split(".")[-1] == "CVVC",
                         "duplicate": words.count(a) > 1,
                         "valid": (int(rv["valid"]) if rv and rv["valid"] != "" else None),
                         "template_ok": (int(rv["template_ok"]) if rv and rv.get("template_ok", "") != "" else None),
                         "note": rv["note"] if rv else ""})
    return pd.DataFrame(rows)


def read_textgrid(path):
    """Minimal TextGrid reader (long or short text format). Returns {tier: [(xmin, xmax, label)]}."""
    t = open(path, encoding="utf-8", errors="replace").read()
    t = re.sub(r"\[\d*\]", " ", t)  # drop "item [1]" / "intervals [3]" indices (long format)
    tok = re.findall(r'"(?:[^"]|"")*"|[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?|<exists>', t)
    vals = [x for x in tok]
    tiers = {}
    i = 0
    while i < len(vals):
        if vals[i] in ('"IntervalTier"', '"TextTier"'):
            kind = vals[i]; name = vals[i + 1].strip('"'); n = int(float(vals[i + 4])); i += 5
            iv = []
            for _ in range(n):
                if kind == '"IntervalTier"':
                    iv.append((float(vals[i]), float(vals[i + 1]), vals[i + 2].strip('"'))); i += 3
                else:
                    iv.append((float(vals[i]), float(vals[i]), vals[i + 1].strip('"'))); i += 2
            tiers[name] = iv
        else:
            i += 1
    return tiers


def praat_opens(path):
    """A TextGrid counts as valid only if Praat itself can read it."""
    sc = os.path.join(SC, "_check.praat")
    open(sc, "w").write('form f\n  sentence p\nendform\nRead from file: p$\n')
    r = subprocess.run(["praat", "--run", sc, os.path.abspath(path)], capture_output=True, text=True, timeout=60)
    return r.returncode == 0


def ar_norm(s):
    s = strip_diac(s or "")
    s = re.sub(r"[^ء-ي\s]", " ", s)
    s = s.translate(str.maketrans("أإآىة", "ااايه"))
    return s.split()


def boundary_metrics(words, ref):
    gb = sorted({round(t, 4) for w in ref for t in (w[1], w[2])})
    pb = sorted({t for w in words for t in (w[0], w[1])})
    if not pb:
        return {"boundary_MAE_ms": None, "within_20ms": 0.0, "within_50ms": 0.0}
    e = [min(abs(g - p) for p in pb) * 1000 for g in gb]
    return {"boundary_MAE_ms": float(np.mean(e)), "within_20ms": float(np.mean([x <= 20 for x in e])),
            "within_50ms": float(np.mean([x <= 50 for x in e])), "errors_ms": e}


def score_agent():
    ref = json.load(open(os.path.join(ITEMS, "speech_ref.json"), encoding="utf-8"))
    rw = ar_norm(ref["reference_text"])
    rows = []
    cands = [(m, os.path.join(WORK, m, "agent")) for m in MODELS]
    cands += [("Baseline: WhisperX (no LLM)", os.path.join(ROOT, "baseline"))]
    for m, d in cands:
        r = raw(m, "agent", "all") if not m.startswith("Baseline") else {"tool_calls": [], "wall_s": None}
        if r is None:
            continue
        tp = os.path.join(d, "transcript.txt") if not m.startswith("Baseline") else os.path.join(d, "A1R1.txt")
        gp = os.path.join(d, "words.TextGrid") if not m.startswith("Baseline") else os.path.join(d, "A1R1.TextGrid")
        hyp = open(tp, encoding="utf-8").read() if os.path.exists(tp) else ""
        hw = ar_norm(hyp)
        wer = lev(rw, hw) / len(rw) if hw else 1.0
        cer = lev(list("".join(rw)), list("".join(hw))) / len("".join(rw)) if hw else 1.0
        words, tg_ok, tier_ok = [], False, False
        if os.path.exists(gp) and praat_opens(gp):
            try:
                tiers = read_textgrid(gp); tg_ok = True
                tier = tiers.get("words") or (list(tiers.values())[0] if tiers else [])
                tier_ok = "words" in tiers
                words = [(a, b, l) for a, b, l in tier if l.strip()]
            except Exception:
                pass
        bm = boundary_metrics(words, ref["words"])
        rows.append({"model": m, "transcript_file": os.path.exists(tp), "textgrid_valid": tg_ok, "tier_named_words": tier_ok,
                     "n_words": len(words), "transcript": " ".join(hyp.split()), "WER": wer, "CER": cer,
                     "boundary_MAE_ms": bm["boundary_MAE_ms"], "within_20ms": bm["within_20ms"], "within_50ms": bm["within_50ms"],
                     "tool_calls": len(r.get("tool_calls", [])), "wall_s": r.get("wall_s")})
    return pd.DataFrame(rows)


PRAAT_COLS = ["stress", "weight", "sposition", "pword", "focus", "start", "end", "duration_ms", "f0_max", "f0_min", "f0_mean",
              "excursion_st", "intensity_mean", "f1_mid", "f2_mid"]
TOL = {"start": ("abs", 0.002), "end": ("abs", 0.002), "duration_ms": ("abs", 2), "f0_max": ("rel", 0.01), "f0_min": ("rel", 0.01),
       "f0_mean": ("rel", 0.01), "excursion_st": ("abs", 0.1), "intensity_mean": ("abs", 0.5), "f1_mid": ("rel", 0.02), "f2_mid": ("rel", 0.02)}


def score_praat():
    ref = pd.read_csv(os.path.join(ITEMS, "praat_reference.tsv"), sep="\t", dtype=str)
    rows = []
    for m in MODELS:
        r = raw(m, "praat", "all")
        if not r:
            continue
        code = re.findall(r"```(?:praat)?\s*\n(.*?)```", r["content"] or "", re.S)
        code = max(code, key=len) if code else ""
        folder = os.path.join(WORK, m, "praat")
        saved = os.path.join(folder, "run_result.json")
        if code and os.path.exists(run.WAV) and os.path.exists(run.LABEL):
            res = run.run_praat(code, folder)
        elif code and os.path.exists(saved):   # no audio available: reuse the recorded Praat run
            res = json.load(open(saved, encoding="utf-8"))
        else:
            res = {"returncode": None, "stderr": "no code block" if not code else "audio not available"}
        os.makedirs(folder, exist_ok=True)
        json.dump(res, open(saved, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        out = os.path.join(folder, "measures.tsv")
        ran = res["returncode"] == 0 and os.path.exists(out)
        header_ok, nrows, cells_ok, cells = False, 0, 0, len(ref) * len(PRAAT_COLS)
        if ran:
            try:
                df = pd.read_csv(out, sep="\t", dtype=str)
                df.columns = [c.strip().lower() for c in df.columns]
                header_ok = list(df.columns) == PRAAT_COLS
                nrows = len(df)
                for i in range(min(len(df), len(ref))):
                    for c in PRAAT_COLS:
                        if c not in df.columns:
                            continue
                        g, p = ref.iloc[i][c], str(df.iloc[i][c]).strip()
                        if c in TOL:
                            try:
                                gv, pv = float(g), float(p)
                                kind, t = TOL[c]
                                ok = abs(gv - pv) <= (t if kind == "abs" else t * abs(gv))
                            except ValueError:
                                ok = False
                        else:
                            ok = p == g
                        cells_ok += ok
            except Exception as e:
                res["stderr"] = (res.get("stderr") or "") + f" | parse error {e}"
        rows.append({"model": m, "has_code": bool(code), "runs": ran, "header_exact": header_ok, "rows": nrows,
                     "cell_accuracy": cells_ok / cells, "error": (res.get("stderr") or "").strip().splitlines()[0][:160] if not ran and res.get("stderr") else ""})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ statistics
def paired_tests(df, label):
    """Cochran's Q across models + pairwise exact McNemar (Holm-corrected) on paired binary items."""
    piv = df.pivot_table(index="item", columns="model", values="correct", aggfunc="first").dropna()
    piv = piv[[m for m in MODELS if m in piv.columns]]
    k, n = piv.shape[1], piv.shape[0]
    out = {"set": label, "items": n}
    if k >= 2 and n > 0:
        X = piv.values
        C, R = X.sum(0), X.sum(1); T = X.sum()
        den = k * T - (R ** 2).sum()
        Q = (k - 1) * (k * (C ** 2).sum() - T ** 2) / den if den else 0.0
        out.update({"cochran_Q": Q, "df": k - 1, "p": float(stats.chi2.sf(Q, k - 1)) if den else 1.0})
    pairs = []
    cols = list(piv.columns)
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            a, b = piv[cols[i]].values, piv[cols[j]].values
            b01, b10 = int(((a == 1) & (b == 0)).sum()), int(((a == 0) & (b == 1)).sum())
            p = float(stats.binomtest(b01, b01 + b10, 0.5).pvalue) if b01 + b10 else 1.0
            pairs.append({"set": label, "A": cols[i], "B": cols[j], "A_only": b01, "B_only": b10, "p_exact": p})
    if pairs:  # Holm
        order = sorted(range(len(pairs)), key=lambda i: pairs[i]["p_exact"])
        mx = 0
        for rank, i in enumerate(order):
            mx = max(mx, min(1, (len(pairs) - rank) * pairs[i]["p_exact"]))
            pairs[i]["p_holm"] = mx
    return out, pairs


def main():
    quiz, math_, morph, proof, ipa, cvvc, praat, agent = (score_quiz(), score_math(), score_morph(), score_proofread(),
                                                         score_ipa(), score_cvvc(), score_praat(), score_agent())
    for name, df in [("quiz", quiz), ("math", math_), ("morph", morph), ("proofread", proof), ("ipa", ipa),
                     ("cvvc", cvvc), ("praat", praat), ("agent", agent)]:
        df.to_csv(os.path.join(SC, f"{name}_items.csv"), index=False, encoding="utf-8")

    summ = []
    for m in MODELS:
        row = {"model": m}
        q = quiz[(quiz.model == m) & (~quiz.contested)]
        row["quiz_acc"], row["quiz_lo"], row["quiz_hi"] = wilson(q.correct.sum(), len(q))
        row["quiz_answer_rate"] = q.answered.mean() if len(q) else float("nan")
        mm = math_[math_.model == m]
        row["math_acc"], row["math_lo"], row["math_hi"] = wilson(mm.correct.sum(), len(mm))
        mo = morph[morph.model == m]
        row["morph_acc"], row["morph_lo"], row["morph_hi"] = wilson(mo.correct.sum(), len(mo))
        for f in ("syllables", "root", "pattern"):
            x = mo[mo.field == f]; row[f"morph_{f}"] = x.correct.mean() if len(x) else float("nan")
        pr = proof[proof.model == m]
        row["proof_F05"] = float(pr["F0.5"].iloc[0]) if len(pr) else float("nan")
        row["proof_P"] = float(pr["precision"].iloc[0]) if len(pr) else float("nan")
        row["proof_R"] = float(pr["recall"].iloc[0]) if len(pr) else float("nan")
        ip = ipa[ipa.model == m]
        row["ipa_PER"], row["ipa_lo"], row["ipa_hi"] = boot_ci(ip.PER) if len(ip) else (float("nan"),) * 3
        cv = cvvc[cvvc.model == m] if len(cvvc) else cvvc
        nval = cv.valid.dropna() if len(cv) else pd.Series(dtype=float)
        row["cvvc_n_words"] = len(cv)
        row["cvvc_valid"] = (nval.sum() / 10) if len(nval) else 0.0
        row["cvvc_template_ok"] = (cv.template_ok.dropna().mean() if len(cv) and "template_ok" in cv else float("nan"))
        pa = praat[praat.model == m]
        row["praat_runs"] = bool(pa.runs.iloc[0]) if len(pa) else False
        row["praat_cells"] = float(pa.cell_accuracy.iloc[0]) if len(pa) else float("nan")
        ag = agent[agent.model == m]
        if len(ag):
            a = ag.iloc[0]
            row.update({"agent_files": bool(a.transcript_file and a.textgrid_valid), "agent_WER": a.WER, "agent_CER": a.CER,
                        "agent_MAE_ms": a.boundary_MAE_ms, "agent_within50": a.within_50ms})
        tok = pd.concat([quiz[quiz.model == m][["tokens", "wall_s"]], math_[math_.model == m][["tokens", "wall_s"]]])
        row["median_s_per_item"] = tok.wall_s.median()
        row["median_tokens_per_item"] = tok.tokens.median()
        summ.append(row)
    S = pd.DataFrame(summ)
    # composite (unweighted mean of 8 task scores in [0,1])
    comp = pd.DataFrame({
        "Orthography quiz": S.quiz_acc, "Phonetic maths": S.math_acc, "Syllable & morphology": S.morph_acc,
        "Proofreading (F0.5)": S.proof_F05, "IPA (1-PER)": (1 - S.ipa_PER).clip(lower=0),
        "CVVC materials": S.cvvc_valid, "Praat script": S.praat_cells,
        "Speech agent": [np.nanmean([float(f), max(0, 1 - c) if c == c else 0, w if w == w else 0]) if f == f else np.nan
                         for f, c, w in zip(S.get("agent_files", [np.nan] * len(S)), S.get("agent_CER", [np.nan] * len(S)),
                                            S.get("agent_within50", [np.nan] * len(S)))]})
    comp.index = S.model
    comp["Composite (mean)"] = comp.mean(axis=1)
    S.to_csv(os.path.join(SC, "summary.csv"), index=False)
    comp.to_csv(os.path.join(SC, "task_scores.csv"))
    tests, pairs = [], []
    for label, df in [("quiz (30)", quiz[~quiz.contested]), ("maths (10)", math_), ("morphology (30)", morph)]:
        o, p = paired_tests(df, label); tests.append(o); pairs += p
    pd.DataFrame(tests).to_csv(os.path.join(SC, "cochran_q.csv"), index=False)
    pd.DataFrame(pairs).to_csv(os.path.join(SC, "mcnemar_pairs.csv"), index=False)
    pd.set_option("display.width", 220)
    print(comp.round(3).to_string())
    print(pd.DataFrame(tests).round(4).to_string())


if __name__ == "__main__":
    main()
