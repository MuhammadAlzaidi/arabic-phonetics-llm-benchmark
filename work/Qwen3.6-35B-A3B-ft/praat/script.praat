form
    # No form needed
endform
script_dir$ = script_directory$()
wav_file$ = script_dir$ + "A1R1.wav"
tg_file$ = script_dir$ + "A1R1.TextGrid"
out_file$ = script_dir$ + "measures.tsv"

if fileReadable(wav_file$) = 1
    Read from file... <wav_file$>
    wav = Selected "Sound"
else
    exit
endif

if fileReadable(tg_file$) = 1
    Read from file... <tg_file$>
    tg = Selected "TextGrid"
else
    exit
endif

# Create analysis objects
SelectObject wav
toPitch 0 75 500
pitch = Selected "Pitch"

SelectObject wav
toFormantBurg 0 5 5500 0.025 50
formant = Selected "Formant"

SelectObject wav
toIntensity 100 0 yes
intensity = Selected "Intensity"

# Prepare output file
file = create FileWrite: out_file$
write line <file> <"stress\tweight\tsposition\tpword\tfocus\tstart\tend\tduration_ms\tf0_max\tf0_min\tf0_mean\texcursion_st\tintensity_mean\tf1_mid\tf2_mid">

# Loop over tier 1 intervals
n = numberOfIntervals(tg, 1)
for i from 1 to n
    # Get labels from tiers 1-5
    stress = getLabel(tg, 1, i)
    weight = getLabel(tg, 2, i)
    sposition = getLabel(tg, 3, i)
    pword = getLabel(tg, 4, i)
    focus = getLabel(tg, 5, i)
    
    # Get boundaries
    start = getStartPoint(tg, 1, i)
    end = getEndPoint(tg, 1, i)
    duration_ms = (end - start) * 1000
    
    # Process only non-empty intervals
    if stress <> ""
        mid = (start + end) / 2
        
        # F0 measures
        f0_max = getMaximum: <pitch>, 0, "Hertz", <start>, <end>, "maximum"
        f0_min = getMinimum: <pitch>, 0, "Hertz", <start>, <end>, "minimum"
        f0_mean = getMean: <pitch>, 0, "Hertz", <start>, <end>
        
        # Excursion in semitones = 12 * log2(max/min)
        if f0_min > 0
            excursion_st = 12 * log10(f0_max / f0_min) / log10(2)
        else
            excursion_st = 0
        endif
        
        # Mean intensity
        intensity_mean = getMean: <intensity>, 0, "dB", <start>, <end>
        
        # Formants at midpoint
        f1_mid = getFormant: <formant>, 1, 1, <mid>
        f2_mid = getFormant: <formant>, 1, 2, <mid>
        
        # Write row
        write line <file> <stress + "\t" + weight + "\t" + sposition + "\t" + pword + "\t" + focus + "\t" + start + "\t" + end + "\t" + duration_ms + "\t" + f0_max + "\t" + f0_min + "\t" + f0_mean + "\t" + excursion_st + "\t" + intensity_mean + "\t" + f1_mid + "\t" + f2_mid>
    endif
endfor

closeFile <file>
removeObject: <pitch>
removeObject: <formant>
removeObject: <intensity>
removeObject: <wav>
removeObject: <tg>
