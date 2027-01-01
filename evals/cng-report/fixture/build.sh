#!/usr/bin/env bash
# Build the site into dist/.
set -euo pipefail
rm -rf dist
mkdir dist
cp -R src/. dist/
