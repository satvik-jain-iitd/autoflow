#!/bin/sh
# Builds examples_pilot_kit.zip: everything Claude Code needs on the Mac and on the box. Run from this folder.
set -e
cd "$(dirname "$0")"
python3 examples_check.py selftest
rm -rf /tmp/examples_pilot_kit examples_pilot_kit.zip
mkdir -p /tmp/examples_pilot_kit/data
cp RUN_PROMPT.md README.md examples_check.py /tmp/examples_pilot_kit/
cp data/exam.json data/dev.json data/packs.json data/cues.json data/LOCK.json /tmp/examples_pilot_kit/data/
(cd /tmp && zip -q -r examples_pilot_kit.zip examples_pilot_kit)
mv /tmp/examples_pilot_kit.zip .
rm -rf /tmp/examples_pilot_kit
ls -la examples_pilot_kit.zip
