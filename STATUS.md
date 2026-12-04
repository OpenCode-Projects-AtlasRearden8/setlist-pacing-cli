# Status

## What was built

`setlist-pacing-cli` is a finished local-first Python CLI for gigging musicians and cover bands who plan setlists in notes apps.

It provides:

- `analyze`: estimates total set length from song durations plus a configurable transition gap, and prints pacing warnings.
- `export`: writes a printable Markdown setlist or a structured JSON setlist.
- `suggest`: optionally asks an OpenAI-compatible chat endpoint for transition ideas, with Ollama as the default local endpoint and no bundled API key.
- Setlist JSON input with duration strings such as `3:20` or `1:02:03`, key names such as `F#m` or `Bb`, and energy ratings from 1 to 5.
- Pacing checks for awkward key jumps (minor second or tritone) and runs of two or more back-to-back ballads (energy 1 or 2).
- Markdown and JSON exports that include timing totals, song details, and warnings.
- An example wedding-reception setlist in `examples/wedding-set.json`.
- Clear validation errors for malformed JSON, unknown fields, non-UTF-8 files, bad keys, bad durations, and bad energy values.

The package has no runtime dependencies beyond the Python standard library. The optional suggestion feature uses `urllib` and only contacts the endpoint configured by the user. Packaging metadata uses the modern SPDX MIT license expression and includes the LICENSE file in built distributions.

## How to run it

From this folder:

```bash
python3 -m pip install -e .
setlist-pacing analyze examples/wedding-set.json
setlist-pacing export examples/wedding-set.json --format markdown --output setlist.md
setlist-pacing export examples/wedding-set.json --format json --output setlist.json
setlist-pacing suggest examples/wedding-set.json --print-prompt
```

Without installing:

```bash
PYTHONPATH=src python3 -m setlist_pacing analyze examples/wedding-set.json
```

For local AI suggestions:

```bash
ollama serve
ollama pull llama3.2
setlist-pacing suggest examples/wedding-set.json
```

Run the checks:

```bash
python3 -m pytest
python3 -m ruff check .
python3 -m mypy src/setlist_pacing
python3 -m build
```

## Verification results

- `python3 -m pytest`: 112 tests passed, no failures. The suite is offline and does not call a live model endpoint.
- `python3 -m ruff check .`: all checks passed.
- `python3 -m mypy src/setlist_pacing`: no issues found in 8 source files.
- `python3 -m build`: built both `setlist_pacing_cli-0.1.0.tar.gz` and `setlist_pacing_cli-0.1.0-py3-none-any.whl` without the previous deprecated-license warnings.
- Installed the wheel into a clean virtual environment: the `setlist-pacing` console script runs and reports version `0.1.0`.
- CLI smoke tests passed for `analyze`, Markdown export, JSON export, and `suggest --print-prompt` against `examples/wedding-set.json`.
- Example analysis result: 12 songs, 47:35 of music, 3:40 of transitions, estimated set length 51:15, with four pacing warnings.
- JSON export round-trips through `json.load`: 12 songs, `51:15` estimated length, 4 warnings.
- No network requests are made by the test suite, `analyze`, `export`, or `suggest --print-prompt`.
- No API keys, personal data, or secrets are stored in the repository. `OPENAI_API_KEY` is only read from the environment at runtime if the user sets it.
- Repository was initialized locally for this delivery. No remote repository was created, and nothing was pushed or published.

## Known gaps

- Key-jump detection is intentionally simple: it flags a minor second (1 semitone) and a tritone (6 semitones) between adjacent tonics. It does not model voice leading, capo choices, or modulation.
- Key parsing tracks major/minor mode for display, but the pacing heuristic compares tonics only.
- Energy is entered by the user. The tool does not infer energy from audio.
- The transition gap is one value for the whole set. It does not vary by song pairing or include time-of-night scheduling.
- The suggestion command has been tested with a fake transport and prompt output, but not against a live Ollama or third-party endpoint in this environment.
- The project is a local CLI and Python package. It is not published to PyPI, and no remote repository or release was created.
