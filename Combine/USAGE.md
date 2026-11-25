# flashggFinalFit/Combine usage

## Copy datacards to the CAT datacards repository

`copy_to_datacards.sh` syncs the
`Datacard_Tprime*_{Run2,22plus23,full}_withSyst.txt` cards and every ROOT file
they reference into the sibling `datacards/` clone. It needs only `bash`,
`sed`, `awk` and `cp`; no CMSSW, Combine or ROOT installation is required.

The default destination is `<src>/datacards`, i.e. two directories above this
one. Run the script from anywhere:

```bash
flashggFinalFit/Combine/copy_to_datacards.sh --clean
```

or, from this directory:

```bash
./copy_to_datacards.sh --clean
```

`--clean` first removes the managed `input/{Run2,22plus23,full}` and
`models/{Run2,22plus23}` trees. Without it, matching files are overwritten and
stale files are left in place.

Options:

```text
--dest DIR          datacards clone (default: sibling ../../datacards)
--ci-point POINT    point whose full card is promoted to input/
                    (default: TprimeM1200Decay10pct)
--clean             remove managed input/ and models/ subtrees before copying
--no-rename-dict    do not create or copy rename_dict.yml
-h, --help          show this help
```

Output layout:

```text
datacards/input/Run2/<point>/Datacard_<point>_Run2_withSyst.txt
datacards/input/22plus23/<point>/Datacard_<point>_22plus23_withSyst.txt
datacards/input/full/<point>/Datacard_<point>_full_withSyst.txt
datacards/input/Datacard_<CI_POINT>_full_withSyst.txt   # the single CI-facing card
datacards/models/<Run2|22plus23>/<point>/{signal,background}/*.root
```

The script rewrites card model paths from `./Models/...` to `models/...`, so
run `combine` or `text2workspace.py` from the `datacards/` clone root. On first
run it also writes an identity `rename_dict.yml` to both this directory and
`datacards/`; replace the names after each colon with the recommended CMS names
later. Existing `rename_dict.yml` files are never overwritten, but the script
warns if the two copies differ.

Cards are copied per label. A card is skipped, with a warning, when the card is
absent, empty, or references a ROOT file that does not exist in `Models/`. With
the current inputs that yields 52 `Run2`, 48 `22plus23` and 48 `full` cards plus
400 ROOT files; the skipped points are `TprimeM1000Decay10pct`,
`TprimeM1200Decay5pct`, `TprimeM2400Decay20pct` (no `22plus23` card / empty full
card) and `TprimeM2000Decay5pct` (missing `22plus23` signal ROOTs).

## Limit calculation and plotting

1. Limit calculation using `./runCombine_all.sh`

```bash
Usage: ./runCombine_all.sh [-n] [-h] [-t] -y YEAR
  -n: dry run, just print the commands to be run for any given flag
  -t: run test scripts
  -y: year
  -h: print this help message
```

1. 1D plots using `python3 makeBrazilPlot.py`

```bash
usage: makeBrazilPlot.py [-h] --csvFile CSVFILE --outDir OUTDIR --mH MH

Used to print brazilian plots of asymptotic limits

optional arguments:
  -h, --help         show this help message and exit
  --csvFile CSVFILE  Name of the XS csv file
  --outDir OUTDIR    Name of the output directory
  --mH MH            Mass of Higgs using during asymptotic limit calculations
```

1. 2D plots using `python3 make2DPlot.py` **TODO**
