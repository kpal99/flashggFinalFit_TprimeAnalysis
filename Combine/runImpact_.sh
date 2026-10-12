#!/bin/bash

RUN=true
systExt="withSyst"
while getopts "hy:s:p:" opt;
do
case $opt in
    y) YEAR=$OPTARG;;
    s) TPRIMEPROC=$OPTARG;;
    p) PLOTDIR=$OPTARG;;
    h) echo "Usage: $0 [-n] [-h] -y YEAR -s TPRIMEPROC"
       echo "  -y: year"
       echo "  -s: signal process to use, TPRIMEPROC"
       echo "  -p: plot directory"
       echo "  -h: print this help message"
       exit 0;;
    \?) exit ;;
esac
done

cd $(dirname $0)
FINALFITDIR=$CMSSW_BASE/src/flashggFinalFit/
DATACARD=Datacard_${TPRIMEPROC}_${YEAR}_${systExt}_mu_inclusive.root

mkdir -pv Impact/${TPRIMEPROC}_${YEAR}
cp -v $DATACARD Impact/${TPRIMEPROC}_${YEAR}/
cd Impact/${TPRIMEPROC}_${YEAR}

# Removed MINIMIZER_multiMin_maskConstraints and maskChannels=2
# so Gaussian constraints remain active during discrete pdfindex profiling
COMMON_OPTS="--cminDefaultMinimizerStrategy 0 \
--cminDefaultMinimizerTolerance 0.01 \
--X-rtd MINIMIZER_freezeDisassociatedParams \
--X-rtd MINIMIZER_multiMin_hideConstants"

# 1. Run the initial fit to find the best-fit POI
combineTool.py -M Impacts \
    -d $DATACARD \
    -m 125.38 \
    --doInitialFit \
    --robustFit 1 \
    -t -1 \
    --setParameters r=1 \
    --setParameterRanges r=-5,20 \
    $COMMON_OPTS \
    --freezeParameters MH

# 2. Run all nuisance parameter fits (excluding unconstrained multipdf branch params)
combineTool.py -M Impacts \
    -d $DATACARD \
    -m 125.38 \
    --doFits \
    --robustFit 1 --stepSize 0.05 \
    -t -1 \
    --setParameters r=1 \
    --setParameterRanges r=-5,20 \
    --exclude 'rgx{env_pdf_.*}' \
    $COMMON_OPTS \
    --freezeParameters MH

# 3. Refine CMS_hgg_nuisance_ShowerShape and CMS_hgg_nuisance_PhotonIDMVAShape
# with --robustFit 0 (Minos) so outward stepping never trips discrete pdfindex jumps
#for P in CMS_hgg_nuisance_ShowerShape CMS_hgg_nuisance_PhotonIDMVAShape; do
#    combine -M MultiDimFit -n _paramFit_Test_${P} \
#        --algo impact --redefineSignalPOIs r -P ${P} \
#        --floatOtherPOIs 1 --saveInactivePOI 1 \
#        --robustFit 0 -t -1 \
#        --setParameters r=1 \
#        --setParameterRanges r=-5,20 \
#        $COMMON_OPTS \
#        --freezeParameters MH \
#        -m 125.38 -d $DATACARD
#done

# 4. Collect all fit results into one JSON file
combineTool.py -M Impacts \
    -d $DATACARD \
    -m 125.38 \
    --exclude 'rgx{env_pdf_.*}' \
    -o impacts.json

# 5. Plot the initial impacts
plotImpacts.py \
    -i impacts.json \
    -o impacts_allParams

# 6. Correct impacts JSON to drop background-model parameters
python3 ../../../Plots/correctImpacts.py \
    --impactsJson impacts.json \
    --dropBkgModelParams \
    --frozenParam MH

# 7. Plot the final impact plot (PDF + PNG)
plotImpacts.py \
    -i impacts_corrected_dropBkgModelParams.json \
    -o impacts_corrected_dropBkgModelParams

# Copy to plot dir
mkdir -pv $PLOTDIR/$YEAR/$TPRIMEPROC
cp -v $PLOTDIR/index.php $PLOTDIR/$YEAR/
cp -v $PLOTDIR/index.php $PLOTDIR/$YEAR/$TPRIMEPROC

cp -v impacts_allParams.pdf $PLOTDIR/$YEAR/$TPRIMEPROC/
convert -density 300 impacts_allParams.pdf -quality 90 -background white -alpha remove -trim +repage impacts_allParams-%02d.png
convert impacts_allParams-*.png -append impacts_allParams.png
cp -v impacts_allParams.png $PLOTDIR/$YEAR/$TPRIMEPROC/

cp -v impacts_corrected_dropBkgModelParams.pdf $PLOTDIR/$YEAR/$TPRIMEPROC/
convert -density 300 impacts_corrected_dropBkgModelParams.pdf -quality 90 -background white -alpha remove -trim +repage impacts_corrected_dropBkgModelParams-%02d.png
convert impacts_corrected_dropBkgModelParams-*.png -append impacts_corrected_dropBkgModelParams.png
cp -v impacts_corrected_dropBkgModelParams.png $PLOTDIR/$YEAR/$TPRIMEPROC/
