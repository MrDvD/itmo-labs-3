set -e

cd .devcontainer/quartus

if [ "${1:-}" = "build" ]; then
    echo "Building Quartus container..."
    podman build -f Containerfile -t quartus .
fi

podman run --rm -it \
    --net=host \
    --env="DISPLAY=$DISPLAY" \
    --volume="/tmp/.X11-unix:/tmp/.X11-unix" \
    --volume="../../build:/build" \
    --device=/dev/dri \
    --device=/dev/bus/usb \
    --userns=keep-id:uid=1000,gid=1000 \
    --group-add keep-groups \
    quartus

    # --device=/dev/bus/usb:/dev/bus/usb \
    # --group-add keep-groups \
    # --userns=keep-id \