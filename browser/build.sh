#!/usr/bin/env bash
# Run from the repository root. Serve Angular and the Python engine from the same origin.
set -euo pipefail
(cd frontend && npm run build -- --configuration production,pages --output-path dist/pages)
mkdir -p _site
cp -R frontend/dist/pages/browser/. _site/
archive=$(mktemp)
trap 'rm -f "$archive"' EXIT
curl -fsSL --retry 3 https://registry.npmjs.org/pyodide/-/pyodide-0.27.7.tgz -o "$archive"
echo "89d5d952675eb08e11286e52c7238f1248ce71726e896db9703e73bef23dc343  $archive" | sha256sum -c -
tar -xzf "$archive" --strip-components=1 -C _site package/{pyodide.js,pyodide.asm.js,pyodide.asm.wasm,python_stdlib.zip,pyodide-lock.json}
cp game.py board.py heuristic.py minimax.py tree_node.py tree_printer.py browser/{session.py,worker.js} _site/
