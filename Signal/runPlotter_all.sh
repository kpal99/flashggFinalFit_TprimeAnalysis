#!/bin/bash

DRYRUN=false
TEST=false
# get the options passed to the script
while getopts "nhty:p:r:" opt;
do
case $opt in
    n) DRYRUN=true;;
    t) TEST=true;;
    y) YEAR=$OPTARG;;
    r) RUN=$OPTARG;;
    p) PLOTDIR=$OPTARG;;
    h) echo "Usage: $0 [-n] [-y YEAR] [-t] [-h] -p PLOTDIR -r Run2"
       echo "  -n: dry run, just print the commands to be run for any given flag"
       echo "  -y: year, can also take CSV i.e. '2016,2017,2018' "
       echo "  -t: test, run for single mass, decay width"
       echo "  -r: run on Run2 or 22plus23"
       echo "  -p: plot directory to sync plots to"
       echo "  -h: print this help message and exit"
       exit 0;;
    \?) exit ;;
esac
done

cd $(dirname $0)
for m in 700 1600 2600 #{7..12}00 {14,16,18,20,22,24,26}00
do
    for d in 5 30 #10 20 30
    do
        TPRIMEPROC=TprimeM"$m"Decay"$d"pct
        if $DRYRUN; then
            echo ./runPlotter_.sh -y $YEAR -p $PLOTDIR -r $RUN -s $TPRIMEPROC
            [ $TEST = true ] && break
            continue
        fi

        if ! $DRYRUN; then
            ./runPlotter_.sh -y $YEAR -p $PLOTDIR -r $RUN -s $TPRIMEPROC
        else
            ./runPlotter_.sh -y $YEAR -p $PLOTDIR -r $RUN -s $TPRIMEPROC -n
        fi
        [ $TEST = true ] && break
    done
    [ $TEST = true ] && break
    echo
done

