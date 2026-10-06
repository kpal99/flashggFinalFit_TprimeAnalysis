# T' Bias Study Framework

This directory contains the automated pipeline for running signal injection bias studies using the CMS Higgs Combine tool. It generates pseudodata (toys), fits the data across different expected signal strengths ($\mu$), and extracts the pull distributions to evaluate systematic biases in the chosen background parameterizations.

## Core Scripts

* **`runBias_.sh`**
The main steering script for a single signal point. It merges the `Hadronic` and `Leptonic` datacards, creates the ROOT workspaces, and loops over injected signal strengths ($\mu = 0$ to $10$). For each $\mu$, it triggers toy generation, fitting, and pull extraction.
* **`runBias_all_condor.sh`**
The HTCondor batch submission script. It loops over the full parameter grid—T' masses from 700 to 2600 GeV and decay widths of 5%, 10%, 20%, and 30%—submitting parallel jobs for both `Run2` and `22plus23` datasets using `condor_wrap.py` (`workday` flavor).
* **`RunBiasStudy.py` & `biasUtils.py**`
Python wrappers that execute the underlying CMS Combine commands.
* `--toys`: Runs `Combine -M GenerateOnly`.
* `--fits`: Runs `Combine -M MultiDimFit`.
* `--plots`: Reads the output ROOT trees, calculates the pull, fits it to a Gaussian, and outputs the Minuit statistics to a `.log` file.


* **`plotBias.py`**
The plotting script that digests the Minuit `.log` files produced by `RunBiasStudy.py`. It extracts the mean pull for each polynomial, transforms it into a percentage fractional change `(Mean - 1) * 100`, and plots the bias as a function of injected $\mu$ with standard $\pm 10\%$ and $\pm 20\%$ CMS-style shaded reference bands.

## Quick Start Workflow

**1. Run a local test for a single point**

```bash
./runBias_.sh -y Run2 -m 800 -d 5 -n 1000
```

**2. Submit the entire grid to Condor**

```bash
bash runBias_all_condor.sh
```

**3. Generate summary plots (after jobs finish)**
Once the log files (e.g., `output_Hadronic_mu0.log`) are generated in the target directory, run the plotter:

```bash
python3 plotBias.py --dir BiasPlots/Run2/TprimeM800Decay5pct --channel Hadronic
python3 plotBias.py --dir BiasPlots/Run2/TprimeM800Decay5pct --channel Leptonic
```
