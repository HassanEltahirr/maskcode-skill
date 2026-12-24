#!/bin/sh
# Packages the skill as a zip with one top-level folder.
set -e
cd "$(dirname "$0")"
mkdir -p dist
rm -f dist/maskcode-files.zip
zip -rqX dist/maskcode-files.zip maskcode-files -x "*.DS_Store" "*__pycache__*"
unzip -l dist/maskcode-files.zip
