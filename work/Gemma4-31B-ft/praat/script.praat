# Praat Script for Syllable Acoustic Analysis
# Target: Praat 6.4

# 1. Setup and File Loading
# Ensure files are in the same directory as the script
dir$ = directory$
soundFile$ = dir$ + "A1R1.wav"
tgFile$ = dir$ + "A1R1.TextGrid"
outputFile$ = dir$ + "measures.tsv"

# Remove existing output file to start fresh
removeFile(outputFile$)

# Read the files
Read(soundFile$)
sound = selectedObject
Read(tgFile$)
tg = selectedObject

# 2. Set Analysis Settings
Set pitch: 0, 75, 500
Set intensity: 100, 0, "yes"
Set formants: 0, 5, 5500, 0.025, 50

# Create the global analysis objects
# These are created once to optimize performance
down_to_Pitch: 0, 75, 500
pitchObj = selectedObject
down_to_Intensity: 100, 0, "yes"
intensityObj = selectedObject
down_to_Formant (burg): 0, 5, 5500, 0.025, 50
formantObj = selectedObject

# 3. Initialize the Output File with Header
header$ = "stress" + tab$ + "weight" + tab$ + "sposition" + tab$ + "pword" + tab$ + "focus" + tab$ + "start" + tab$ + "end" + tab$ + "duration_ms" + tab$ + "f0_max" + tab$ + "f0_min" + tab$ + "f0_mean" + tab$ + "excursion_st" + tab$ + "intensity_mean" + tab$ + "f1_mid" + tab$ + "f2_mid" + newline$
appendFile(outputFile$, header$)

# 4. Iteration and Measurement
# Analyze Tier 1 (Stress) and assume others are aligned
numIntervals = Get number of intervals: 1
for i from 1 to numIntervals
    label1$ = Get label of interval: 1, i
    
    # Process only non-empty intervals
    if label1$ <> ""
        # Get Labels from Tiers 1-5
        l1$ = Get label of interval: 1, i
        l2$ = Get label of interval: 2, i
        l3$ = Get label of interval: 3, i
        l4$ = Get label of interval: 4, i
        l5$ = Get label of interval: 5, i
        
        # Time boundaries
        start = Get start of interval: 1, i
        end = Get end of interval: 1, i
        mid = (start + end) / 2
        duration = (end - start) * 1000
        
        # F0 Measurements (Extract region to get local stats)
        selectObject(pitchObj)
        extract region: start, end, "tempPitch"
        tempPitch = selectedObject
        f0_max = Get pitch: "maximum"
        f0_min = Get pitch: "minimum"
        f0_mean = Get pitch: "mean"
        removeObject(tempPitch)
        
        # Calculate F0 excursion in semitones
        if f0_min > 0 && f0_max > 0
            excursion = 12 * log2(f0_max / f0_min)
        else
            excursion = 0
        endif
        
        # Intensity Measurements
        selectObject(intensityObj)
        extract region: start, end, "tempInt"
        tempInt = selectedObject
        int_mean = Get intensity: "mean"
        removeObject(tempInt)
        
        # Formant Measurements (at midpoint)
        selectObject(formantObj)
        f1 = Get formant: 1, mid
        f2 = Get formant: 2, mid
        
        # Format the row for the TSV
        row$ = l1$ + tab$ + l2$ + tab$ + l3$ + tab$ + l4$ + tab$ + l5$ + tab$ + 
                start + tab$ + end + tab$ + duration + tab$ + 
                f0_max + tab$ + f0_min + tab$ + f0_mean + tab$ + 
                excursion + tab$ + int_mean + tab$ + f1 + tab$ + f2 + newline$
        
        appendFile(outputFile$, row$)
    endif
endfor

# Clean up
select all
remove
