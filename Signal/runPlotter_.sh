#!/bin/bash

DRYRUN=false
TEST=false
# get the options passed to the script
while getopts "nhty:p:r:s:" opt;
do
case $opt in
    n) DRYRUN=true;;
    y) YEAR=$OPTARG;;
    r) RUN=$OPTARG;;
    s) TPRIMEPROC=$OPTARG;;
    t) TEST=true;;
    p) PLOTDIR=$OPTARG;;
    h) echo "Usage: $0 [-n] [-y YEAR] [-h] [-t] [-p PLOTDIR] -r Run2 -s TPRIMEPROC"
       echo "  -n: dry run, just print the commands to be run for any given flag"
       echo "  -y: year, can also take CSV i.e. '2016,2017,2018' "
       echo "  -t: test, run for single mass, decay width"
       echo "  -r: run on Run2 or 22plus23"
       echo "  -s: signal process to use, TPRIMEPROC"
       echo "  -p: plot directory to sync plots to"
       echo "  -h: print this help message"
       exit 0;;
    \?) exit ;;
esac
done

cd $(dirname $0)

for cat in Leptonic Hadronic
do
    echo python3 RunPlotter.py --procs all --cats $cat --ext packaged_"$TPRIMEPROC"_$RUN --years $YEAR --mergeYears
    echo python3 RunPlotter.py --procs all --cats $cat --ext packaged_"$TPRIMEPROC"_$RUN --years $YEAR --mergeYears --tprime 0
    echo python3 RunPlotter.py --procs all --cats $cat --ext packaged_"$TPRIMEPROC"_$RUN --years $YEAR --mergeYears --tprime 1
    if ! $DRYRUN; then
        python3 RunPlotter.py --procs all --cats $cat --ext packaged_"$TPRIMEPROC"_$RUN --years $YEAR --mergeYears
        python3 RunPlotter.py --procs all --cats $cat --ext packaged_"$TPRIMEPROC"_$RUN --years $YEAR --mergeYears --tprime 0
        python3 RunPlotter.py --procs all --cats $cat --ext packaged_"$TPRIMEPROC"_$RUN --years $YEAR --mergeYears --tprime 1
        echo   # to add new line after output of above script
    fi
    [ $TEST = true ] && break
done

if [ "$PLOTDIR" ] && ! $DRYRUN ; then
    mkdir -pv $PLOTDIR/signalPlot/$TPRIMEPROC
    echo rsync -rtvh outdir_packaged_"$TPRIMEPROC"_$RUN/Plots/ $PLOTDIR/signalPlot/$TPRIMEPROC/
    rsync -rtvh outdir_packaged_"$TPRIMEPROC"_$RUN/Plots/ $PLOTDIR/signalPlot/$TPRIMEPROC/
fi
