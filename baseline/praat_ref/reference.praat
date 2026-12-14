# Reference script (written by Claude) - used only to score the models' scripts
dir$ = "./"
sound = Read from file: dir$ + "A1R1.wav"
tg = Read from file: dir$ + "A1R1.TextGrid"
selectObject: sound
pitch = To Pitch: 0, 75, 500
selectObject: sound
formant = To Formant (burg): 0, 5, 5500, 0.025, 50
selectObject: sound
intensity = To Intensity: 100, 0, "yes"
out$ = dir$ + "measures.tsv"
writeFileLine: out$, "stress", tab$, "weight", tab$, "sposition", tab$, "pword", tab$, "focus", tab$, "start", tab$, "end", tab$, "duration_ms", tab$, "f0_max", tab$, "f0_min", tab$, "f0_mean", tab$, "excursion_st", tab$, "intensity_mean", tab$, "f1_mid", tab$, "f2_mid"
selectObject: tg
n = Get number of intervals: 1
for i to n
  selectObject: tg
  lab$ = Get label of interval: 1, i
  if lab$ <> ""
    t1 = Get start time of interval: 1, i
    t2 = Get end time of interval: 1, i
    mid = (t1 + t2) / 2
    j = Get interval at time: 2, mid
    w$ = Get label of interval: 2, j
    j = Get interval at time: 3, mid
    p$ = Get label of interval: 3, j
    j = Get interval at time: 4, mid
    pw$ = Get label of interval: 4, j
    j = Get interval at time: 5, mid
    f$ = Get label of interval: 5, j
    selectObject: pitch
    mx = Get maximum: t1, t2, "Hertz", "parabolic"
    mn = Get minimum: t1, t2, "Hertz", "parabolic"
    me = Get mean: t1, t2, "Hertz"
    if mx <> undefined and mn <> undefined
      ex = 12 * log2(mx / mn)
    else
      ex = undefined
    endif
    selectObject: intensity
    im = Get mean: t1, t2, "energy"
    selectObject: formant
    f1 = Get value at time: 1, mid, "hertz", "linear"
    f2 = Get value at time: 2, mid, "hertz", "linear"
    appendFileLine: out$, lab$, tab$, w$, tab$, p$, tab$, pw$, tab$, f$, tab$, fixed$(t1,4), tab$, fixed$(t2,4), tab$, fixed$((t2-t1)*1000,1), tab$, fixed$(mx,2), tab$, fixed$(mn,2), tab$, fixed$(me,2), tab$, fixed$(ex,3), tab$, fixed$(im,2), tab$, fixed$(f1,1), tab$, fixed$(f2,1)
  endif
endfor
