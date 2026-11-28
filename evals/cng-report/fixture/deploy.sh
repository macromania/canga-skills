#!/usr/bin/env bash
# Publish the built site to the production bucket.
set -euo pipefail
./build.sh
upload --all dist/ "$PRODUCTION_BUCKET"
