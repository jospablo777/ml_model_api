#!/bin/sh
# Start an image and ask it what our clients will ask. The tests use the code of the repo, so they
# can't see a file that the Dockerfile forgot to copy
#
#   scripts/smoke_test.sh ml-model-api
set -eu

container=$(docker run --detach --publish 127.0.0.1::80 "$1")
trap 'docker rm --force "$container" > /dev/null' EXIT

fail() {
    echo "FAILED: $1"
    docker logs "$container"
    exit 1
}

seconds=0
until [ "$(docker inspect --format '{{.State.Health.Status}}' "$container")" = healthy ]; do
    [ "$seconds" -lt 60 ] || fail "the container isn't healthy after 60 seconds"
    seconds=$((seconds + 1))
    sleep 1
done

url="http://$(docker port "$container" 80)"
# Docker can open the port of the computer a second after the container is healthy
curl --silent --output /dev/null --retry 10 --retry-delay 1 --retry-connrefused "$url/health" ||
    fail "$url doesn't answer"

request='{"season": "Summer", "mnth": "June", "hr": 14, "holiday": "No", "weekday": "Monday",
    "workingday": "Yes", "weathersit": 1, "temp": 0.78, "atemp": 0.697, "hum": 0.43,
    "windspeed": 0.2537}'

# The registry of the image decides the number, so we only look for a prediction above zero
answer=$(curl --silent --show-error --json "[$request]" "$url/predict")
echo "$answer" | grep -Eq '"predictions":\[[1-9]' || fail "a good request got $answer"

status=$(curl --silent --output /dev/null --write-out '%{http_code}' --json '[{}]' "$url/predict")
[ "$status" = 422 ] || fail "a bad request got the status $status"

[ "$(docker exec "$container" id -u)" != 0 ] || fail "the API runs as root"

echo "$1 works: $answer"
