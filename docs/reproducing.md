# Reproducing the study

## A. Re-create the tables and figures (no OMNeT++ needed)

```bash
pip install -r requirements.txt
python analysis/summarize_results.py     # reads results/raw/ipact_results_sca.zip, writes results/summary/summary.csv
python analysis/plot_results.py          # writes results/figures/*_ci.png
python analysis/validate.py              # analytical consistency checks; exit code 1 if one fails
```

`analysis/plotting_original.py` is the unmodified script used in the project. It expects the `.sca` files in a folder called
`results/` next to the script's working directory: extract the zip first (`unzip results/raw/ipact_results_sca.zip`) and run it there.

## B. Rebuild and re-run the simulation

**Requirements:** OMNeT++ 6.x and a C++ compiler. The project was developed with OMNeT++ 6.4 (the generated message code was
produced by `opp_msgtool` 6.4); the original runs used a debug build (executable `Project5_dbg`).

1. Create a new empty OMNeT++ project and copy the contents of `src/` into its root folder (or open `src/` as the project folder).
   `ipact_m.cc` and `ipact_m.h` are generated from `ipact.msg` during the build; they are not stored in the repository.
2. Generate the makefile with the command recorded in the original project: `opp_makemake -f --deep -O out -I.`
3. Build: `make` (add `MODE=release` for a faster optimised build).
4. Run. Each configuration (`Fixed`, `Limited`, `ConstCredit`, `LinearCredit`, `Elastic`) iterates over 19 loads and 10 repetitions,
   i.e. 190 runs per configuration (run numbers 0-189). Use the IDE's run-number range or the command line
   (see `./Project5 -h`, the Cmdenv `-c` and `-r` options and `opp_runall` in the OMNeT++ manual for your version).
5. Results are written to `results/<Config>-<run>.sca` (`output-scalar-file` in `omnetpp.ini`).
6. Analyse: `python analysis/summarize_results.py --results results` (directory instead of the zip).

Seeds are controlled by `seed-set = ${repetition}`, so a run is reproducible for a given OMNeT++ version and platform.
