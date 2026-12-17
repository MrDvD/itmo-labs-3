#!/bin/bash
set -e

echo "Cleaning up previous Xvfb, VNC, and Wine processes..."
for pat in Xvfb x11vnc LTspice.exe openbox wine wineserver explorer.exe; do
    pkill -9 -f "$pat" 2>/dev/null || true
done
rm -f /tmp/.X99-lock /tmp/.X11-unix/X99 2>/dev/null || true

Xvfb :99 -screen 0 1280x720x24 &
sleep 1
export DISPLAY=:99

x11vnc -display :99 -forever -nopw >/dev/null 2>&1 &

LTSPICE_WINDOW_NAME="GenLtSp"
LTSPICE_EXE_PATH="/root/.wine/drive_c/Program Files/ADI/LTspice/LTspice.exe"

wine explorer /desktop=$LTSPICE_WINDOW_NAME,1280x720 "$LTSPICE_EXE_PATH" 2>/dev/null &

echo "Waiting for $LTSPICE_WINDOW_NAME window to appear..."
WID=""
for i in {1..15}; do
    WID=$(xdotool search --name "$LTSPICE_WINDOW_NAME" 2>/dev/null | head -n 1 || true)
    if [ -n "$WID" ]; then
        break
    fi
    sleep 0.5
done

wait_for() {
    local timeout=10
    local interval=0.2
    local start=$(date +%s.%N)
    while ! "$@"; do
        now=$(date +%s.%N)
        if (( $(echo "$now - $start > $timeout" | bc -l) )); then
            echo "Timeout waiting for: $*" >&2
            return 1
        fi
        sleep "$interval"
    done
}

exec_schema() {
    local item_x="$1"
    local item_y="$2"

    # open the "Open" dialog and select a schema file
    xdotool key ctrl+o
    echo "Waiting for existing files window..."
    wait_for xdotool search --onlyvisible --name '^Open an'
    echo "Done waiting!"
    xdotool mousemove --window "$WID" 371 258 click 1
    sleep 0.3
    xdotool mousemove --window "$WID" 505 447 click --repeat 2 --delay 50 1
    sleep 0.3
    # # select a schema to open from the list
    xdotool mousemove --window "$WID" "$item_x" "$item_y" click --repeat 2 --delay 50 1
    sleep 0.3

    xdotool mousemove --window "$WID" 231 66 click 1
    wait_for xdotool search --onlyvisible --name ".asc$"
    xdotool mousemove --window "$WID" 1245 131 click 1
    wait_for xdotool search --onlyvisible --name ".raw]$"
    sleep 0.5

    # exit oscillogram view
    xdotool key Ctrl+w
    # xdotool mousemove --window "$WID" 1272 34 click 1
    wait_for bash -c '! xdotool search --onlyvisible --name ".raw]$" >/dev/null 2>&1'

    # # exit schema view
    wait_for xdotool search --onlyvisible --name ".asc]$"
    xdotool key Ctrl+w
    # xdotool mousemove --window "$WID" 1272 34 click 1
    echo -e "\033[31mDone executing schema\033[0m"
}

capture_schema() {
    local img_name="$1"
    local item_x="$2"
    local item_y="$3"

    # open the "Open" dialog and select a schema file
    xdotool key ctrl+o
    echo "Waiting for existing files window..."
    wait_for xdotool search --onlyvisible --name '^Open an'
    echo "Done waiting!"
    xdotool mousemove --window "$WID" 371 258 click 1
    sleep 0.3
    xdotool mousemove --window "$WID" 505 447 click --repeat 2 --delay 50 1
    sleep 0.3
    # # select a schema to open from the list
    xdotool mousemove --window "$WID" "$item_x" "$item_y" click --repeat 2 --delay 50 1
    sleep 0.3
    scrot -a "8,90,1265,596" "$img_name"

    echo "$(pwd)/$img_name" >> /schemas/schemas.txt

    capture_oscillogram

    # # exit schema view
    wait_for xdotool search --onlyvisible --name ".asc]$"
    xdotool key Ctrl+w
    # xdotool mousemove --window "$WID" 1272 34 click 1
    echo -e "\033[31mDone capturing schema and oscillogram for $img_name\033[0m"
}

capture_oscillogram() {
    xdotool mousemove --window "$WID" 231 66 click 1
    wait_for xdotool search --onlyvisible --name ".asc$"
    xdotool mousemove --window "$WID" 1245 131 click 1
    wait_for xdotool search --onlyvisible --name ".raw]$"
    sleep 0.5
    xdotool key Ctrl+space
    sleep 0.5
    scrot -a "2,116,1274,574" "osc_$img_name"

    # exit oscillogram view
    xdotool key Ctrl+w
    # xdotool mousemove --window "$WID" 1272 34 click 1
    wait_for bash -c '! xdotool search --onlyvisible --name ".raw]$" >/dev/null 2>&1'
}

if [ -n "$WID" ]; then
    echo "Found window ID: $WID. Performing automation commands..."

    cd /schemas
    rm -f *.png *.txt

    echo "Waiting for LTspice window to appear..."
    LTWID=$(xdotool search --sync --onlyvisible --name '^LTspice' 2>/dev/null)
    echo "Found LTspice window ID: $LTWID"

    xdotool mousemove --window "$WID" 592 194 click --repeat 2 --delay 50 1

    for i in {1..20}; do
        eval "$(xdotool getwindowgeometry --shell "$LTWID")"
        [ "$WIDTH" -eq 1280 ] && [ "$HEIGHT" -eq 720 ] && break
        sleep 0.05
    done

    echo -e "\033[32mWindow is resized successfully.\033[0m"

    capture_schema "schema1.png" 513 193
    capture_schema "schema2.png" 513 212
    capture_schema "schema3.png" 513 231
    capture_schema "schema4.png" 513 250
    capture_schema "schema5.png" 513 269
    capture_schema "schema6.png" 513 285

    exec_schema 513 301
    exec_schema 513 317
else
    echo "Error: Could not locate window $LTSPICE_WINDOW_NAME."
fi

# sleep 10
# echo "Cleaning up previous Xvfb, VNC, and Wine processes..."
# for pat in Xvfb x11vnc LTspice.exe openbox wine wineserver explorer.exe; do
#     pkill -9 -f "$pat" 2>/dev/null || true
# done
# rm -f /tmp/.X99-lock /tmp/.X11-unix/X99 2>/dev/null || true

# while true; do xdotool getmouselocation; sleep 0.5; done
# xdotool search --all "" getwindowname %@
# export DISPLAY=:99