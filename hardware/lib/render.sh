#!/bin/bash
# usage: render.sh board.kicad_pcb out.png [layers]
S="${TMPDIR:-/tmp}/kicad-render"; mkdir -p "$S"
K="/c/Users/izosa/AppData/Local/Programs/KiCad/10.0/bin"
L=${3:-F.Cu,B.Cu,F.SilkS,Edge.Cuts}
"$K/kicad-cli.exe" pcb export svg -l $L --mode-single --fit-page-to-board --exclude-drawing-sheet -o "$S/_r.svg" "$1" >/dev/null 2>&1
echo "<html><body style='margin:0;background:#fff'><img src='_r.svg' style='width:1000px'></body></html>" > "$S/_r.html"
powershell.exe -NoProfile -Command "& 'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe' --headless=new --disable-gpu --hide-scrollbars --user-data-dir='$(cygpath -w "$S/edgeprof")' --window-size=1000,960 --screenshot='$(cygpath -w "$2")' 'file:///$(cygpath -m "$S/_r.html")'" >/dev/null 2>&1
sleep 1
