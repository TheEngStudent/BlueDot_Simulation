# Simulation 5 — EV charging & taxi-rank simulation

This repository contains Python scripts used to simulate electric vehicle (EV) driving and charging behaviour for a fleet of vehicles (taxi dataset). The simulation models charging at fixed clusters (e.g., a taxi rank), optional home charging, charger assignment, CP/CV battery charging behaviour, and produces outputs and visualisations that measure day completion and vehicle completion statistics.

The README below explains the repository layout, dependencies, basic usage, and recommendations when publishing to GitHub.

## Quick summary
- Primary simulation runner: `sim_charge.py` — orchestrates the charging simulation and battery model (the main processing step).
- Pre-processing / input helpers: `simulation_input.py` — organises raw BlueDot input data into the `Inputs/Vehicle_X/YYYY-MM-DD/` structure (first step for raw telemetry).
- Pre-processing & data-prep helpers: scripts such as `stop_create.py`, `stop_locations.py`, `map_boundaries.py`, `area_location.py`, `available_charging.py`, `usable_data.py`, and `original_data.py` perform data cleaning, stop/area assignment and aggregation that feed into `sim_charge.py` (see the recommended sequence below).
- Visualisation helpers: `bluedot_heatmap.py`, `grid_plot.py` and plotting utilities provide mapping and load/heatmap visualisations; `bluedot_heatmap.py` is primarily for exploratory visualisation and can be run independently once stop locations and map boundaries exist.
- Post-processing / visualisation: `results.py` — reads the simulation outputs and produces plots and summary statistics (steady-state analysis, charger utilisation).

## Repository structure (top-level files)
- `sim_charge.py` — Main simulation logic. Configure source/destination paths and `grid_parameters` at the top of the file. Produces iteration outputs under `Outputs/` (soc, distance, charger cluster files, grid power, etc.).
- `simulation_input.py` — Organises raw BlueDot CSV data into the `Inputs/Vehicle_X/YYYY-MM-DD/` structure; provides a verification helper.
- `results.py` — Aggregates results after a simulation run, computes steady-state metrics and charger utilisation and generates plots.
- `available_charging.py` — (helper) computes available charging masks / availability per cluster.
- `bluedot_heatmap.py` — (helper) plotting script for bluedot heatmaps (visualisation of spatial data).
- `EC_efficiency_change.py` — (helper) experiments / scripts to change energy consumption or efficiency parameters.
- `grid_plot.py` — (helper) plotting utility for grid/load visualisations.
- `map_boundaries.py` — (helper) map boundary utilities used by mapping/heatmap scripts.
- `original_data.py` — (helper) functions to read / convert original raw data into the usable formats.
- `stop_create.py` — (helper) generate stop definitions used by the simulation.
- `stop_locations.py` — (helper) location utilities for stops.
- `usable_data.py` — (helper) data transformation script to create the `Usable_Data/` set from inputs.
- `area_location.py` — (helper) compute area/location labels per vehicle/time.
- `grid_plot.py` — grid plotting helper (visualisations).

Note: several of the helper scripts must be run in a specific order to build the `Usable_Data/` used by `sim_charge.py`. See the "Recommended preprocessing sequence" section below.

If any file above is unfamiliar, open it in an editor to view its docstring and comments — most files include notes at the top describing purpose and usage.

## Data layout and important folders
- `Inputs/` — expected folder for per-vehicle per-day CSV inputs produced by `simulation_input.py`.
- `Usable_Data/` — working dataset used by `sim_charge.py` (vehicle daily files and cluster summary CSVs).
- `Outputs/` — destination folder used by `sim_charge.py` for iteration outputs, charger cluster CSVs and final `soc.csv`, `distance.csv`, `area_location.csv` for each iteration.
- `cache/` — small cached JSON files used by helper scripts.

Note: The repository does not include raw BlueDot data.

## Recommended preprocessing sequence
The repository contains multiple preprocessing scripts. The exact dependencies vary slightly between datasets, but the following recommended sequence reflects typical usage and the dependencies between scripts. Run these steps to build the `Usable_Data/` and `Inputs/` required by `sim_charge.py`.

1. `simulation_input.py` — (optional first step) organise your raw BlueDot CSV into the per-vehicle/per-day `Inputs/Vehicle_X/YYYY-MM-DD/` folders. This makes subsequent cleaning and per-vehicle processing simpler.
2. `original_data.py` — clean and normalise the raw inputs produced above (converts, filters and standardises fields expected by downstream scripts).
3. `stop_create.py` — (derive stop definitions) identify candidate stops / POIs from the cleaned data. This produces definitions that other scripts use to tag events.
4. `map_boundaries.py` — create or load geographic boundaries / area polygons used for area assignment (used by `stop_locations.py` and `area_location.py`).
5. `stop_locations.py` — match stops to coordinates and assign stop IDs to geographic areas (requires stops and map boundaries).
6. `area_location.py` — compute area/location labels per vehicle and timestamp using stop locations and map boundaries (produces area/location time series used downstream).
7. `available_charging.py` — compute available charging masks and cluster availability per timestep (uses area_location outputs and stop/charger definitions).
8. `usable_data.py` — aggregate daily per-vehicle time-series (ec, soc, charging flags, distance, speed, etc.) and export the `Usable_Data/` folder and `cluster_summary_edited.csv` expected by `sim_charge.py`.

Notes on order and optional steps:
- `bluedot_heatmap.py` is a visualization-only script. It can be run anytime after you have stop locations and map boundaries and is not required to generate `Usable_Data/`.
- `original_data.py` vs `usable_data.py`: `original_data.py` focuses on cleaning/formatting raw inputs; `usable_data.py` aggregates cleaned inputs into the time-series structure used by the simulation. Depending on your dataset you may combine or split these steps.
- If you already have a ready-made `Usable_Data/` and `cluster_summary_edited.csv`, you can skip the full preprocessing and run `sim_charge.py` directly.

## Requirements
- Python 3.8 or newer
- Required packages (minimum):
  - pandas
  - numpy
  - matplotlib
  - seaborn
  - tqdm
  - scipy

Some helper scripts may optionally use geopandas or other mapping libraries. If you use mapping/heatmap scripts, install `geopandas` and its dependencies.

You can install the core packages with the provided `requirements.txt`:

```powershell
# Windows PowerShell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Basic usage
1. Place (or create) input data. If you have raw BlueDot CSVs, run `simulation_input.py` to generate the `Inputs/Vehicle_X/YYYY-MM-DD/*.csv` structure. Edit the `input_file` path inside `simulation_input.py` to point to your BlueDot CSV.
2. Prepare usable data. If your pipeline requires it, run `usable_data.py` (or `original_data.py`) to create the `Usable_Data/` files used by `sim_charge.py`. Ensure `cluster_summary_edited.csv` is present at the `cluster_file_path` referenced in the scripts.

  Note: one of the important inputs is a cluster summary file — human-readable cluster labels must be added manually (edit the generated `cluster_summary.csv` or equivalent and save it as `cluster_summary_edited.csv`) before running `sim_charge.py` so the script can map cluster IDs to labels correctly.
3. Configure and run the simulation:
   - Open `sim_charge.py` and edit the top-level variables to match your environment:
     - `source_folder` — path to the `Usable_Data/` folder
     - `destination_folder` — where `Outputs/` will be written
     - `cluster_file_path` — path to cluster summary CSV
     - `grid_parameters` — control charger topology, hub power, home charging options and limits
   - Run the simulation: `python sim_charge.py` (this script is long and may take time depending on data size).
4. Analyse results: once the simulation finishes, run `results.py` and point its `source_folder` variable to the appropriate `Outputs/` folder (or edit within the file) to generate plots and summary CSVs.

Notes:
- The scripts use absolute Windows-style paths by default. Either edit them to match your local paths or change them to relative paths before committing.
- The simulation expects daily time-series data (the existing code assumes minute-resolution; see comment at top of `sim_charge.py` about secondly data). Adjust constants if your data resolution differs.

## Configuration tips
- Many parameters are configured at the top of `sim_charge.py` (battery model, grid model, number of vehicles, day range). Tweak these values for experiments.
- `grid_parameters['home_charge']` toggles home charging behaviour.
- `battery_parameters` contains pack-level parameters used by the CP/CV battery model.

## Notes about analysis scripts
- `results.py` and `grid_plot.py` should be considered post-processing / analysis tools — run them after completing `sim_charge.py` to generate steady-state analysis, distance histograms, and charger utilisation plots.
- `EC_efficiency_change.py` is a sensitivity-test script used to experiment with energy-consumption or efficiency parameter variations; it is not part of the canonical preprocessing -> sim -> results pipeline but is useful for what-if analyses.

## Publishing to GitHub
- Add a `.gitignore` file that excludes large data and environment folders, e.g.:
  - `venv/`
  - `__pycache__/`
  - `Outputs/`
  - `Inputs/` (if raw data is private)
  - `*.pyc`
- Consider adding a `LICENSE` (e.g., MIT) if you intend to publish publicly.
- Add a short `CONTRIBUTING.md` if you want others to submit issues/PRs.

## Suggested next steps (proactive extras)
- Add a `requirements.txt` (included) and `.gitignore`.
- Add a small example dataset (or a synthetic, tiny dataset) under `example/` so others can quickly run a short simulation without large data.
- Add a CLI wrapper for `sim_charge.py` that reads a YAML/JSON config file (makes reproducible runs easier).

## Contact / Author
bgpretorius@sun.ac.za
mjbooysen@sun.ac.za

