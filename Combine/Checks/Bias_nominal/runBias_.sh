#!/bin/bash

set -x
NTOYS=1000

while getopts "hy:d:m:n:" opt;
do
case $opt in
    y) YEAR=$OPTARG;;
    d) DECAY=$OPTARG;;
    m) MASS=$OPTARG;;
    n) NTOYS=$OPTARG;;
    h) echo "Usage: $0 [-h] -y YEAR -m MASS -d DECAY -n NTOYS"
       echo "  -y: year"
       echo "  -m: mass"
       echo "  -d: decay"
       echo "  -n: number of toys"
       echo "  -h: print this help message"
       exit 0;;
    \?) exit ;;
esac
done

TPRIMEPROC=TprimeM"$MASS"Decay"$DECAY"pct

SEED=$MASS$DECAY
# if Run2 in year, add 2 to SEED
if [[ $YEAR == "Run2" ]]; then
    SEED=$SEED"2"
elif [[ $YEAR == "22plus23" ]]; then
    SEED=$SEED"3"
fi

# ---- Original location ----
ORIGPWD=$PWD
SCRIPTDIR=$(cd "$(dirname "$0")" && pwd)
DCDIR=$(cd "$SCRIPTDIR/../.." && pwd)
OUTDIR="$SCRIPTDIR/$YEAR/BiasPlots/$TPRIMEPROC"
mkdir -pv $OUTDIR

# ---- Scratch location ----
WORKDIR=/tmp/kpal/$YEAR/$TPRIMEPROC
mkdir -pv "$WORKDIR"

echo -e "\n==> Copying scripts to $WORKDIR..."
cp -v "$SCRIPTDIR"/runBias_.sh "$SCRIPTDIR"/*.py "$WORKDIR"/

# setup.sh is sourced from the original PWD
source ../../../setup.sh

cd "$WORKDIR" || exit 1

echo "==> Running combineCards..."
combineCards.py \
    "$DCDIR"/Datacard_"$TPRIMEPROC"_"$YEAR"_woSyst.txt \
    --include-channel Hadronic \
    > Datacard_"$TPRIMEPROC"_"$YEAR"_woSyst_Hadronic.txt
combineCards.py \
    "$DCDIR"/Datacard_"$TPRIMEPROC"_"$YEAR"_woSyst.txt \
    --include-channel Leptonic \
    > Datacard_"$TPRIMEPROC"_"$YEAR"_woSyst_Leptonic.txt

echo -e "\n==> Cleaning datacard with sed..."
sed -i '/pdfindex_Leptonic/d' Datacard_"$TPRIMEPROC"_"$YEAR"_woSyst_Hadronic.txt
sed -i '/pdfindex_Hadronic/d' Datacard_"$TPRIMEPROC"_"$YEAR"_woSyst_Leptonic.txt

echo -e "\n==> Creating directory..."
mkdir -pv Datacard/"$TPRIMEPROC"_"$YEAR"_Hadronic/
mkdir -pv Datacard/"$TPRIMEPROC"_"$YEAR"_Leptonic/
mkdir -pv BiasPlots/$YEAR/$TPRIMEPROC/


echo -e "\n==> Converting text datacard to workspace..."
text2workspace.py \
    Datacard_"$TPRIMEPROC"_"$YEAR"_woSyst_Hadronic.txt \
    --out Datacard/"$TPRIMEPROC"_"$YEAR"_Hadronic/Datacard_"$TPRIMEPROC"_"$YEAR"_woSyst_Hadronic.root \
    --mass 125 \
    higgsMassRange=122,128 \
    --physics-model HiggsAnalysis.CombinedLimit.PhysicsModel:multiSignalModel \
    --physics-option map=".*/Tprime.*:r[1,-1,1000]" \
    --physics-option map=".*/ggh.*:1" \
    --physics-option map=".*/VH.*:1" \
    --physics-option map=".*/tHq.*:1" \
    --physics-option map=".*/ttH.*:1" \
    --physics-option map=".*/qqH.*:1" > /dev/null

text2workspace.py \
    Datacard_"$TPRIMEPROC"_"$YEAR"_woSyst_Leptonic.txt \
    --out Datacard/"$TPRIMEPROC"_"$YEAR"_Leptonic/Datacard_"$TPRIMEPROC"_"$YEAR"_woSyst_Leptonic.root \
    --mass 125 \
    higgsMassRange=122,128 \
    --physics-model HiggsAnalysis.CombinedLimit.PhysicsModel:multiSignalModel \
    --physics-option map=".*/Tprime.*:r[1,-1,1000]" \
    --physics-option map=".*/ggh.*:1" \
    --physics-option map=".*/VH.*:1" \
    --physics-option map=".*/tHq.*:1" \
    --physics-option map=".*/ttH.*:1" \
    --physics-option map=".*/qqH.*:1" > /dev/null

for mu in {0..10}
do
    echo -e "\n==> Bias study for mu = $mu...\n"
    echo -e "\n==> Running bias study (toys)..."
    python3 RunBiasStudy.py \
        --split 1000 \
        --datacard Datacard/"$TPRIMEPROC"_"$YEAR"_Hadronic/Datacard_"$TPRIMEPROC"_"$YEAR"_woSyst_Hadronic.root \
        --toys \
        --nToys $NTOYS \
        --seed $SEED \
        --expectSignal $mu \
        --subDir $YEAR/$TPRIMEPROC/Hadronic_mu"$mu" > /dev/null
    python3 RunBiasStudy.py \
        --split 1000 \
        --datacard Datacard/"$TPRIMEPROC"_"$YEAR"_Leptonic/Datacard_"$TPRIMEPROC"_"$YEAR"_woSyst_Leptonic.root \
        --toys \
        --nToys $NTOYS \
        --seed $SEED \
        --expectSignal $mu \
        --subDir $YEAR/$TPRIMEPROC/Leptonic_mu"$mu" > /dev/null

    echo -e "\n==> Running bias study (fits)..."
    python3 RunBiasStudy.py \
        --split 1000 \
        --datacard Datacard/"$TPRIMEPROC"_"$YEAR"_Hadronic/Datacard_"$TPRIMEPROC"_"$YEAR"_woSyst_Hadronic.root \
        --fits \
        --nToys $NTOYS \
        --seed $SEED \
        --expectSignal $mu \
        --subDir $YEAR/$TPRIMEPROC/Hadronic_mu"$mu" \
        --combineOptions "--cminDefaultMinimizerStrategy 0 --X-rtd MINIMIZER_freezeDisassociatedParams --X-rtd MINIMIZER_multiMin_hideConstants --X-rtd MINIMIZER_multiMin_maskConstraints --X-rtd MINIMIZER_multiMin_maskChannels=2 --freezeParameters MH" > /dev/null

    python3 RunBiasStudy.py \
        --split 1000 \
        --datacard Datacard/"$TPRIMEPROC"_"$YEAR"_Leptonic/Datacard_"$TPRIMEPROC"_"$YEAR"_woSyst_Leptonic.root \
        --fits \
        --nToys $NTOYS \
        --seed $SEED \
        --expectSignal $mu \
        --subDir $YEAR/$TPRIMEPROC/Leptonic_mu"$mu" \
        --combineOptions "--cminDefaultMinimizerStrategy 0 --X-rtd MINIMIZER_freezeDisassociatedParams --X-rtd MINIMIZER_multiMin_hideConstants --X-rtd MINIMIZER_multiMin_maskConstraints --X-rtd MINIMIZER_multiMin_maskChannels=2 --freezeParameters MH" > /dev/null

    echo -e "\n==> Running bias study (plots)..."
    python3 RunBiasStudy.py \
        --split 1000 \
        --datacard Datacard/"$TPRIMEPROC"_"$YEAR"_Hadronic/Datacard_"$TPRIMEPROC"_"$YEAR"_woSyst_Hadronic.root \
        --plots \
        --nToys $NTOYS \
        --gaussianFit \
        --expectSignal $mu \
        --subDir $YEAR/$TPRIMEPROC/Hadronic_mu"$mu" \
        2>&1 > BiasPlots/$YEAR/$TPRIMEPROC/output_Hadronic_mu"$mu".log

    python3 RunBiasStudy.py \
        --split 1000 \
        --datacard Datacard/"$TPRIMEPROC"_"$YEAR"_Leptonic/Datacard_"$TPRIMEPROC"_"$YEAR"_woSyst_Leptonic.root \
        --plots \
        --nToys $NTOYS \
        --gaussianFit \
        --expectSignal $mu \
        --subDir $YEAR/$TPRIMEPROC/Leptonic_mu"$mu" \
        2>&1 > BiasPlots/$YEAR/$TPRIMEPROC/output_Leptonic_mu"$mu".log
done

python3 plotBias.py --dir BiasPlots/$YEAR/$TPRIMEPROC/ --channel Hadronic
python3 plotBias.py --dir BiasPlots/$YEAR/$TPRIMEPROC/ --channel Leptonic

echo -e "\n==> Copying results back to $OUTDIR..."
mkdir -pv "$OUTDIR"
cp -rv BiasPlots/$YEAR/$TPRIMEPROC/. "$OUTDIR"/
