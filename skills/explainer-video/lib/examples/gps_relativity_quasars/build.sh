#!/bin/bash
# Build this example: bash build.sh [--voice free|elevenlabs] [--qa] [--heavy DIR]   (all options: tools/build.sh)
exec bash "$(dirname "$0")/../../tools/build.sh" "$(dirname "$0")" "$@"
