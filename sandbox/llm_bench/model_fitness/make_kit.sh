#!/usr/bin/env bash
# make_kit.sh - builds model_fitness_kit.zip: all a run needs, to hand to Claude Code on the Mac.
# Run it from this folder after any change:   bash make_kit.sh
# The zip is written next to this folder's parent (it is not committed: it only repeats these files).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)"
kit="$tmp/model_fitness_kit"
mkdir -p "$kit/samples"
python3 "$here/ollama_model_test.py" selftest
cp "$here"/RUN_PROMPT.md "$here"/README.md "$here"/TEST_PROMPTS.md "$here"/ollama_model_test.py "$here"/tests.json "$here"/mock_ollama.py "$kit/"
cp -r "$here/images" "$kit/"
cp "$here/samples/SAMPLE_report_workspace_model.md" "$kit/samples/"
out="${1:-$here/../model_fitness_kit.zip}"
rm -f "$out"
(cd "$tmp" && zip -q -r "$out" model_fitness_kit)
rm -rf "$tmp"
echo "Kit: $out"
