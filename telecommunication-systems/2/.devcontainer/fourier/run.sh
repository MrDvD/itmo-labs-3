set -e

if [ "${1:-}" = "build" ]; then
    echo "Building the container image..."
    podman build -t fourier-image -f Containerfile .
fi

echo "Starting the fourier container..."
podman run --rm -it \
    -p 5900:5900 \
    -e DISPLAY="${DISPLAY}" \
    --device /dev/dri:/dev/dri \
    -v "../../:/app" \
    -v "/tmp/.X11-unix:/tmp/.X11-unix" \
    fourier-image 