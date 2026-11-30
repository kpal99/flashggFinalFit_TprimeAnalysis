import argparse
import csv
import ROOT
import numpy as np
import sys
import os
from tHgg_utils.utils import lumiMap, energyMap, getCrossSection

ROOT.gStyle.SetOptStat(0)
ROOT.gROOT.SetBatch(True)  # Disable graphical output for batch mode
ROOT.gErrorIgnoreLevel = ROOT.kWarning

# Colors used for the extra (band-less) central-line-only decay widths,
# cycled through if there are more than len(EXTRA_LINE_COLORS) extra widths.
EXTRA_LINE_COLORS = [ROOT.kCyan + 2, ROOT.kMagenta,  ROOT.kGreen + 2, ROOT.kOrange + 7]

# Signal channel whose cross-section is used to convert mu -> sigma
XS_CHANNEL = "XS"
B2G_21_007_theory = ["88.60 * 0.00227", "45.90 * 0.00227", "25.10 * 0.00227", "14.50 * 0.00227", "8.67 * 0.00227", "5.36 * 0.00227"]  # from mass 700 to 1200, converted to pb
B2G_21_007_exp_limit = [1.39, 2.52, 3.28, 5.17, 6.97, 10.31]

def readLimitTree(file_name, mass, label=""):
    """Open file_name, read the 5 quantile values from the 'limit' tree.
    Returns a list of 5 floats, or None if the file/tree/entries are invalid."""
    file_ = ROOT.TFile.Open(file_name, "READ")
    if not file_ or file_.IsZombie():
        print(f"Warning: cannot open {file_name}, skipping mass {mass}{label}")
        return None

    tree_ = file_.Get("limit")
    if not tree_:
        keyList = file_.GetListOfKeys()
        keys = [key.GetName() for key in keyList] if keyList else []
        print(f"Warning: {file_name} has no 'limit' tree (file contains: "
              f"{', '.join(keys) if keys else 'nothing'}), skipping mass {mass}{label}")
        file_.Close()
        return None

    if tree_.GetEntries() < 5:
        print(f"Warning: {file_name} has only {tree_.GetEntries()} entries (need 5), skipping mass {mass}{label}")
        file_.Close()
        return None

    tree_.SetBranchStatus("*", 1)
    qlimit = np.zeros(1, dtype=np.float64)
    tree_.SetBranchAddress("limit", qlimit)

    vals = [None] * 5
    for ievent in range(5):
        tree_.GetEntry(ievent)
        vals[ievent] = qlimit[0]
    if not all(np.isfinite(v) for v in vals):
        print(f"Warning: {file_name} has non-finite limit values, skipping mass {mass}{label}")
        file_.Close()
        return None
    file_.Close()
    return vals


def getXsJsonFile(args):
    """Return the cross-section json to use: --jsonFile if given, else run2/run3 json based on --year."""
    if args.jsonFile:
        return args.jsonFile

    import tHgg_utils
    base = os.path.dirname(tHgg_utils.__file__)
    if args.year in ("22plus23", "22", "23", "2022", "2023",
                     "22preEE", "22postEE", "23preBPix", "23postBPix",
                     "2022preEE", "2022postEE", "2023preBPix", "2023postBPix", "full"):
        jsonFile = os.path.join(base, "run3_xs.json")
    else:
        jsonFile = os.path.join(base, "run2_xs.json")
        if args.year == "full":
            print("Warning: --year full with --xs, defaulting to run2_xs.json; "
                  "pass --jsonFile to override.")
    return jsonFile


def getXs(mass, decayWidth, jsonFile):
    """Cross-section (fb) of TprimeM{mass}Decay{decayWidth}pct{XS_CHANNEL}, or None if it is
    missing, non-finite or non-positive (a non-positive xs cannot be drawn on a log axis)."""
    tprimeProcXs = f"TprimeM{mass}Decay{decayWidth}pct{XS_CHANNEL}"
    try:
        xs = getCrossSection(tprimeProcXs, jsonFile)
    except Exception as e:
        print(f"Error: could not get cross-section for {tprimeProcXs} from {jsonFile}: {e}")
        return None
    if not np.isfinite(xs) or xs <= 0:
        print(f"Warning: cross-section {tprimeProcXs} from {jsonFile} is {xs:.4g} fb, "
              f"not a positive finite number; skipping this mass")
        return None
    return xs


def makeBrazilPlot(args):
    massList = [700, 800, 900, 1000, 1100, 1200, 1400, 1600, 1800, 2000, 2200, 2400, 2600]

    try:
        decayWidthList = args.decayWidth.split(",")
    except AttributeError:
        decayWidthList = [args.decayWidth]
    decayWidthList = [int(d) for d in decayWidthList]

    year = args.year
    useXs = args.xs
    xsJsonFile = getXsJsonFile(args) if useXs else None
    if useXs:
        print(f"--xs: using cross-sections of Tprime{{mass}}Decay{{dw}}pct{XS_CHANNEL} from {xsJsonFile}")

    # ---- Primary decay width (first in list): full ±1/±2 sigma bands ----
    primaryDecayWidth = decayWidthList[0]
    extraDecayWidths = decayWidthList[1:]

    x_list = []
    xs_list = []  # cross-section (fb) corresponding to each mass point
    y_list = []
    y1SigmaLower_list = []
    y1SigmaHigher_list = []
    y2SigmaLower_list = []
    y2SigmaHigher_list = []

    for mass in massList:
        tprimeProc = f"TprimeM{mass}Decay{primaryDecayWidth}pct"
        file_name = f"higgsCombine_{tprimeProc}_{year}_withSyst.AsymptoticLimits.mH{args.mH}.root"

        vals = readLimitTree(file_name, mass)
        if vals is None:
            continue

        if useXs:
            xs_val = getXs(mass, primaryDecayWidth, xsJsonFile)
            if xs_val is None:
                continue
        else:
            xs_val = 1.0

        y2SigmaLower_val, y1SigmaLower_val, y_val, y1SigmaHigher_val, y2SigmaHigher_val = vals

        # Only now, having successfully read all values, commit this mass point
        x_list.append(mass)
        xs_list.append(xs_val)
        y2SigmaLower_list.append(y2SigmaLower_val)
        y1SigmaLower_list.append(y1SigmaLower_val)
        y_list.append(y_val)
        y1SigmaHigher_list.append(y1SigmaHigher_val)
        y2SigmaHigher_list.append(y2SigmaHigher_val)

        print(f"{tprimeProc}: {round(y2SigmaLower_val, 2)}, {round(y1SigmaLower_val, 2)}, "
              f"{round(y_val, 2)}, {round(y1SigmaHigher_val, 2)}, {round(y2SigmaHigher_val, 2)}"
              + (f"  (xs = {xs_val:.4g} fb)" if useXs else ""))

    if not x_list:
        print("Error: No valid mass points found for primary decay width, nothing to plot.")
        return

    # Convert to numpy arrays now that we know which masses actually succeeded
    massCount = len(x_list)
    x = np.array(x_list, dtype=np.float64)
    xs = np.array(xs_list, dtype=np.float64)
    y = np.array(y_list, dtype=np.float64)
    y1SigmaLower = np.array(y1SigmaLower_list, dtype=np.float64)
    y1SigmaHigher = np.array(y1SigmaHigher_list, dtype=np.float64)
    y2SigmaLower = np.array(y2SigmaLower_list, dtype=np.float64)
    y2SigmaHigher = np.array(y2SigmaHigher_list, dtype=np.float64)
    massLengthZeros = np.zeros(massCount)

    # Theory line is mu = 1 at every mass
    theory = np.ones(massCount, dtype=np.float64)

    # --- Stat-only (woSyst) overlay: fully independent pass, so a bad/missing
    # woSyst file for a given mass doesn't remove that mass from the withSyst
    # curves above, and vice versa. Uses the primary decay width.
    x_wo_list = []
    xs_wo_list = []
    y_wo_list = []
    if args.woSyst:
        for mass in massList:
            tprimeProc = f"TprimeM{mass}Decay{primaryDecayWidth}pct"
            file_name_wo = f"higgsCombine_{tprimeProc}_{year}_woSyst.AsymptoticLimits.mH{args.mH}.root"

            vals_wo = readLimitTree(file_name_wo, mass, label=" for Stat-only")
            if vals_wo is None:
                continue

            if useXs:
                xs_wo_val = getXs(mass, primaryDecayWidth, xsJsonFile)
                if xs_wo_val is None:
                    continue
            else:
                xs_wo_val = 1.0

            # Order is: -2sigma, -1sigma, central (0.5 quantile), +1sigma, +2sigma
            y_wo_val = vals_wo[2]

            x_wo_list.append(mass)
            xs_wo_list.append(xs_wo_val)
            y_wo_list.append(y_wo_val)

            print(f"{tprimeProc} (Stat-only): {round(y_wo_val, 2)}")

        if not x_wo_list:
            print("Warning: --woSyst was set but no valid Stat-only mass points were found; "
                  "skipping Stat-only overlay.")

    # --- Extra decay widths: central line only, no error bands ---
    # Each entry: (decayWidth, x_array, xs_array, y_array)
    extraLines_data = []
    for dw in extraDecayWidths:
        x_extra_list = []
        xs_extra_list = []
        y_extra_list = []
        for mass in massList:
            tprimeProc = f"TprimeM{mass}Decay{dw}pct"
            file_name_extra = f"higgsCombine_{tprimeProc}_{year}_withSyst.AsymptoticLimits.mH{args.mH}.root"

            vals_extra = readLimitTree(file_name_extra, mass, label=f" for Decay{dw}pct")
            if vals_extra is None:
                continue

            if useXs:
                xs_extra_val = getXs(mass, dw, xsJsonFile)
                if xs_extra_val is None:
                    continue
            else:
                xs_extra_val = 1.0

            y_extra_val = vals_extra[2]  # central (0.5 quantile) only

            x_extra_list.append(mass)
            xs_extra_list.append(xs_extra_val)
            y_extra_list.append(y_extra_val)

            print(f"{tprimeProc}: {round(y_extra_val, 2)}")

        if not x_extra_list:
            print(f"Warning: No valid mass points found for Decay{dw}pct; skipping this overlay.")
            continue

        extraLines_data.append((
            dw,
            np.array(x_extra_list, dtype=np.float64),
            np.array(xs_extra_list, dtype=np.float64),
            np.array(y_extra_list, dtype=np.float64),
        ))

    # --- Optional B2G-21-007 theory/expected cross-section overlay ---
    # Only meaningful in the cross-section panel: the provided theory values and
    # limits are already cross-section (not mu) quantities.
    xscompare_x = None
    xscompare_theory = None
    xscompare_expected = None
    if args.xscompare:
        if not useXs:
            print("Warning: --xscompare only applies together with --xs; ignoring it.")
        elif len(B2G_21_007_theory) != len(B2G_21_007_exp_limit):
            print("Warning: B2G-21-007 theory and expected-limit arrays differ in length; "
                  "skipping --xscompare overlay.")
        else:
            xscompare_x = np.arange(700.0, 1201.0, 100.0, dtype=np.float64)
            xscompare_theory = np.array([eval(v) for v in B2G_21_007_theory], dtype=np.float64)
            # Expected = limit on mu times the B2G-21-007 theory cross-section
            xscompare_expected = np.array(B2G_21_007_exp_limit, dtype=np.float64) * xscompare_theory

    # --- Optional comparison curve from B2G-21-007 (mu limits at fixed masses) ---
    compare_x = None
    compare_xs = None
    compare_y = None
    if args.compare:
        tprime_prsaha = [700, 800, 900, 1000, 1100, 1200]
        limit_prsaha = [1.39, 2.52, 3.28, 5.17, 6.97, 10.31]

        cmp_x_list, cmp_xs_list, cmp_y_list = [], [], []
        for m, lim in zip(tprime_prsaha, limit_prsaha):
            if useXs:
                # use the xs of the primary decay width at the corresponding mass
                xs_cmp = getXs(m, primaryDecayWidth, xsJsonFile)
                if xs_cmp is None:
                    continue
            else:
                xs_cmp = 1.0
            cmp_x_list.append(m)
            cmp_xs_list.append(xs_cmp)
            cmp_y_list.append(lim)

        if cmp_x_list:
            compare_x = np.array(cmp_x_list, dtype=np.float64)
            compare_xs = np.array(cmp_xs_list, dtype=np.float64)
            compare_y = np.array(cmp_y_list, dtype=np.float64)

    # ---------------------------------------------------------------
    # mu -> sigma conversion: mu = mu * xs, done right before plotting.
    # (xs is all ones when --xs is not given, so this is a no-op then.)
    # ---------------------------------------------------------------
    y = y * xs
    y1SigmaLower = y1SigmaLower * xs
    y1SigmaHigher = y1SigmaHigher * xs
    y2SigmaLower = y2SigmaLower * xs
    y2SigmaHigher = y2SigmaHigher * xs
    theory = theory * xs

    y_wo = None
    x_wo = None
    if args.woSyst and x_wo_list:
        x_wo = np.array(x_wo_list, dtype=np.float64)
        y_wo = np.array(y_wo_list, dtype=np.float64) * np.array(xs_wo_list, dtype=np.float64)

    extraLines_scaled = [(dw, xe, ye * xse) for (dw, xe, xse, ye) in extraLines_data]

    if compare_y is not None:
        compare_y = compare_y * compare_xs

    # got from CAT tutorial
    # https://gitlab.cern.ch/cms-analysis/analysisexamples/plotting-demo/-/blob/master/3-tutorial_CAT_limitplot.ipynb
    oneStdDevColor = ROOT.TColor.GetColor("#FFDF7Fff")
    twoStdDevColor = ROOT.TColor.GetColor("#85D1FBff")
    statOnlyColor = ROOT.TColor.GetColor("#00008B")  # dark blue

    # Create graphs
    canvas = ROOT.TCanvas("", "", 0, 0, 600, 500)
    canvas.SetGridx()
    canvas.SetGridy()
    canvas.SetLogy()

    y1SigmaLowerError = abs(y - y1SigmaLower)
    y1SigmaHigherError = abs(y - y1SigmaHigher)
    oneStdDevLine = ROOT.TGraphAsymmErrors(massCount, x, y,
                           massLengthZeros, massLengthZeros, y1SigmaLowerError, y1SigmaHigherError)
    oneStdDevLine.SetFillColor(oneStdDevColor)
    oneStdDevLine.SetLineWidth(0)

    # ---- Y-axis range ----
    if useXs:
        # fixed range for the cross-section panel
        yMin = 1e-6
        yMax = 1e2
    else:
        yMin = 0.5
        yMax = 10000

    dummy_hist = ROOT.TH1F("dummy", "", 100, 650, 2650)
    dummy_hist.SetMinimum(yMin)
    dummy_hist.SetMaximum(yMax)
    dummy_hist.GetXaxis().SetTitle("T mass [GeV]")
    if useXs:
        dummy_hist.GetYaxis().SetTitle("#sigma(pp #rightarrow Tbj #rightarrow tHbj) #times #font[12]{#scale[1.2]{B}}(H #rightarrow #gamma#gamma) [fb]")
    else:
        dummy_hist.GetYaxis().SetTitle("95% CL limit on #mu")
    dummy_hist.SetTitle("")
    # Draw the dummy histogram first to define the axes
    dummy_hist.Draw()

    y2SigmaLowerError = abs(y - y2SigmaLower)
    y2SigmaHigherError = abs(y - y2SigmaHigher)
    twoStdDevLine = ROOT.TGraphAsymmErrors(massCount, x, y,
                           massLengthZeros, massLengthZeros, y2SigmaLowerError, y2SigmaHigherError)
    twoStdDevLine.SetFillColor(twoStdDevColor)
    twoStdDevLine.SetLineWidth(0)

    centralLine = ROOT.TGraph(massCount, np.array(x, dtype=np.float64), np.array(y, dtype=np.float64))
    centralLine.SetLineWidth(2)

    # Theory: mu = 1, i.e. sigma = xs(mass) when --xs is set
    theoryXsLine = ROOT.TGraph(massCount, np.array(x, dtype=np.float64), np.array(theory, dtype=np.float64))
    theoryXsLine.SetLineWidth(2)
    theoryXsLine.SetLineStyle(2)

    twoStdDevLine.Draw("SAME 3l")
    oneStdDevLine.Draw("SAME 3l")
    centralLine.Draw("SAME")
    theoryXsLine.Draw("SAME")

    # Optional overlay: Stat-only (woSyst) central limit curve
    statOnlyLine = None
    if y_wo is not None:
        statOnlyLine = ROOT.TGraph(len(x_wo), x_wo, y_wo)
        statOnlyLine.SetLineWidth(2)
        statOnlyLine.SetLineStyle(1)
        statOnlyLine.SetLineColor(statOnlyColor)
        statOnlyLine.Draw("SAME")

    # Optional overlay: comparison limit curve from B2G-21-007
    compareLine = None
    if compare_y is not None:
        compareLine = ROOT.TGraph(len(compare_x), compare_x, compare_y)
        compareLine.SetLineWidth(2)
        compareLine.SetLineStyle(1)
        compareLine.SetLineColor(ROOT.kRed)
        compareLine.Draw("SAME")

    # Optional overlay: B2G-21-007 theory and expected cross-section lines
    xsCompareTheoryLine = None
    xsCompareExpectedLine = None
    if xscompare_theory is not None:
        xsCompareTheoryLine = ROOT.TGraph(len(xscompare_x), xscompare_x, xscompare_theory)
        xsCompareTheoryLine.SetLineWidth(2)
        xsCompareTheoryLine.SetLineStyle(2)
        xsCompareTheoryLine.SetLineColor(ROOT.kRed)
        xsCompareTheoryLine.Draw("SAME")

        xsCompareExpectedLine = ROOT.TGraph(len(xscompare_x), xscompare_x, xscompare_expected)
        xsCompareExpectedLine.SetLineWidth(2)
        xsCompareExpectedLine.SetLineStyle(1)
        xsCompareExpectedLine.SetLineColor(ROOT.kRed)
        xsCompareExpectedLine.Draw("SAME")

    # Overlay: extra decay-width central lines (no error bands), each a distinct color
    extraLineObjs = []  # keep refs alive: (graph, decayWidth)
    for i, (dw, x_extra, y_extra) in enumerate(extraLines_scaled):
        color = EXTRA_LINE_COLORS[i % len(EXTRA_LINE_COLORS)]
        gr = ROOT.TGraph(len(x_extra), x_extra, y_extra)
        gr.SetLineWidth(2)
        gr.SetLineStyle(1)
        gr.SetLineColor(color)
        gr.Draw("SAME")
        extraLineObjs.append((gr, dw))

    # Canva3 and plotting
    tex1 = ROOT.TLatex()
    tex1.SetNDC()
    tex1.SetTextSize(0.05)
    tex1.DrawLatex(0.115, 0.85, "CMS #it{#bf{Preliminary}}")

    tex3 = ROOT.TLatex()
    tex3.SetNDC()
    tex3.SetTextSize(0.04)
    if year == "full":
        lumiRun2 = lumiMap["Run2"]
        energyRun2 = energyMap["Run2"]

        lumi22plus23 = lumiMap["22plus23"]
        energy22plus23 = energyMap["22plus23"]

        tex3.DrawLatex(0.385, 0.91, f"#bf{{{lumiRun2} fb^{{-1}} ({energyRun2} TeV) + {lumi22plus23} fb^{{-1}} ({energy22plus23} TeV)}}")
    else:
        lumi = lumiMap[year]
        energy = energyMap[year]
        if energy == 13:
            tex3.DrawLatex(0.68, 0.91, f"#bf{{{lumi} fb^{{-1}} ({energy} TeV)}}")
        elif energy == 13.6:
            tex3.DrawLatex(0.65, 0.91, f"#bf{{{lumi} fb^{{-1}} ({energy} TeV)}}")

    # Legend labels: drop the (#mu) when plotting cross-section
    sym = "" if useXs else " (#mu)"

    legend = ROOT.TLegend(0.15, 0.63, 0.88, 0.84)
    legend.SetNColumns(2)
    legend.SetBorderSize(0)
    legend.SetTextSize(0.03)
    legend.SetFillStyle(0)
    legend.AddEntry(centralLine, f"Expected{sym}, #Gamma/m_{{T}}={primaryDecayWidth}%", "l")
    if useXs:
        legend.AddEntry(theoryXsLine, f"Theoretical{sym}, #Gamma/m_{{T}}={primaryDecayWidth}%", "l")
    else:
        legend.AddEntry(theoryXsLine, f"Theoretical{sym}", "l")
    legend.AddEntry(oneStdDevLine, "#pm 1 std. deviation", "f")
    legend.AddEntry(twoStdDevLine, "#pm 2 std. deviation", "f")
    if args.woSyst and statOnlyLine is not None:
        legend.AddEntry(statOnlyLine, "Stat-only", "l")
    if args.compare and compareLine is not None:
        legend.AddEntry(compareLine, "B2G-21-007", "l")
    if xsCompareTheoryLine is not None:
        legend.AddEntry(xsCompareTheoryLine, "B2G-21-007 theory", "l")
        legend.AddEntry(xsCompareExpectedLine, "B2G-21-007 expected", "l")
    for gr, dw in extraLineObjs:
        legend.AddEntry(gr, f"Expected{sym}, #Gamma/m_{{T}}={dw}%", "l")

    legend.Draw()
    canvas.Update()

    # If outDir doesn't exist, create it
    os.makedirs(args.outDir, exist_ok=True)

    # Save outputs
    if args.outFile:
        fileName = f"{args.outDir}/{args.outFile}"
    else:
        allDecayWidths = "_".join(str(d) for d in decayWidthList)
        quantity = "xs" if useXs else "mu"
        fileName = f"{args.outDir}/{year}_limit_{quantity}_decay{allDecayWidths}pct"
    canvas.SaveAs(f"{fileName}.png")
    canvas.SaveAs(f"{fileName}.pdf")
    canvas.SaveAs(f"{fileName}.C")
    canvas.SaveAs(f"{fileName}.root")
    print(f"Saved png, pdf, root, C: {fileName}")
    canvas.Close()

def main():
    parser = argparse.ArgumentParser(description="Used to print brazilian plots of asymptotic limits", epilog ="")

# Add the arguments
    parser.add_argument("--jsonFile", help="Name of the XS json file (only used with --xs). "
                                           "Default: run2_xs.json or run3_xs.json in tHgg_utils, chosen from --year")
    parser.add_argument("--outDir", required=True, help="Name of the output directory")
    parser.add_argument("--outFile", help="Name of the limit file")
    parser.add_argument("--year", required=True, default="", help="Year that's written in higgAnalysis filename")
    parser.add_argument("--decayWidth", default="5",
                         help="Comma-separated list of decay widths of Higgs used for limit extraction, e.g. "
                              "'5,10,20,30'. The FIRST value gets the full +/-1/2 sigma bands; any additional "
                              "values are overlaid as central-line-only curves (no error bands). Default is '5'.")
    parser.add_argument("--mH", default=125.38, type=float, help="Mass of Higgs using during asymptotic limit calculations, default is 125.38")
    parser.add_argument("--compare", action="store_true", help="If set, overlay the B2G-21-007 comparison limit curve")
    parser.add_argument("--xscompare", action="store_true",
                        help="Only with --xs: overlay the B2G-21-007 theory and expected cross-section lines "
                             "(expected = B2G-21-007 limit on mu times the B2G-21-007 theory cross-section)")
    parser.add_argument("--woSyst", action="store_true", help="If set, overlay the Stat-only (woSyst) central limit curve, read from separate woSyst files")
    parser.add_argument("--xs", action="store_true",
                        help=f"If set, multiply every mu value (expected, bands, theory, overlays) by the cross-section "
                             f"of TprimeM<mass>Decay<width>pct{XS_CHANNEL} for its own mass and decay width, "
                             f"and plot sigma(pp -> Tbj -> tHbj) [fb] instead of mu")

# Parse the arguments
    args = parser.parse_args(None if sys.argv[1:] else ['--help'])
    makeBrazilPlot(args)

# Example usage
if __name__ == "__main__":
    main()
