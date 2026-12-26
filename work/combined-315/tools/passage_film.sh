# run.sh <project> <out> [switches]
p=$1; o=$2; shift 2; H=$(mktemp -d)
XDG_DATA_HOME=$H XDG_CONFIG_HOME=$H timeout 1500 xvfb-run -a /snap/bin/godot-4 --path $p --rendering-method gl_compatibility --audio-driver Dummy --resolution 844x390 --fixed-fps 60 -s $(dirname $(readlink -f $0))/passage_film.gd -- --tour --graphics=low --film=$o "$@" > $o.log 2>&1
