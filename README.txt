CNC SPARE CUTTER RESEARCH — RECONSTRUCTION

The earlier research ZIP and exact output files are unavailable here. This is a
new implementation based on the Section 6 description, not the original script.
No individual forecasts or audit rows have been fabricated. The historical score
summary is transcribed from the conversation and is not independent evidence.

1. Download FeatureAndMetadata_Milling.csv from the original public dataset:
   https://doi.org/10.6084/m9.figshare.28589216
   Alternative: https://www.kaggle.com/datasets/grzegorzpiecuch/cnc-milling
   Source paper: https://doi.org/10.1038/s41597-025-04923-y
   Prefer the original Figshare version; retain its unmodified bytes.
2. Put the CSV beside Analysis.py. Install dependencies:
   python -m pip install -r requirements.txt
3. Run:
   python Analysis.py FeatureAndMetadata_Milling.csv
4. Inspect results/predictions.csv, results/Scores.csv, results/Audit.csv and
   results/run_metadata.json. If headers are not automatically recognised,
   use --columns mapping.json. Example:
   {"tool":"Tool Number","cycle":"NumberOfCycle","remaining":"CycleToFailure",
    "type":"ToolType","adoc":"ADOC","rdoc":"RDOC","holder":"ToolHolderLength",
    "hardness":"Hardness","current":["exact header 1","exact header 2","exact header 3"],
    "vibration":["exact header 4","exact header 5","exact header 6"]}
   Replace example values with actual headers; confirm that current channels are
   spindle L1/L2/L3 and vibration channels are the three spindle axes.

Protocol: review at cycle 1, then every H cycles (H=2,5,10); exclude failure
measurements and ambiguous duplicate pre-failure cycles from training, carry last
reliable record forward for missing review cycles, fit only on other tools.
The terminal record supplies failure time. Audit flags disagreement between
cycle + remaining life and terminal cycle; examine these rows before publication.
The original implementation could have made different data-cleaning choices;
exact reproduction has not been established. Review intervals, threshold ties,
solver version and source version can affect results. Expected prior pilot
checks: 968 original rows, 14 cutters, 13 eligible cutters, 952 training rows,
60 positive H=5 training observations, 198 H=5 reviews per model. If any differ,
investigate; do not adjust data just to force matching results.
