# Setlist Pacing CLI

A local-first Python CLI for gigging musicians and cover bands who plan setlists in notes apps. It estimates set length, flags awkward key jumps and back-to-back ballads, and exports Markdown or JSON setlists. An optional OpenAI-compatible endpoint (Ollama by default) can suggest transitions.

Built by [Asdale Dynamics, LLC](https://dylanasdale.github.io).

## Why it exists

A wedding band can have 45 songs in a Notes app and still not know whether the list fills three hours. The singer calls audibles mid-gig, two ballads land back-to-back, and the dance floor empties. This tool keeps the plan in one small JSON file and turns it into a timed, shareable setlist before load-in.

It is deliberately small: one JSON file in, a timing estimate and a printable setlist out. No account, no cloud sync, no bundled API key, and no runtime dependencies beyond the Python standard library.

## Features

- **Set-length estimate:** total song durations plus one transition gap between each pair of songs.
- **Pacing checks:** flags adjacent songs whose tonics are a minor second or tritone apart, and runs of two or more low-energy ballads.
- **Markdown export:** a printable table with timing, keys, energy, notes, and warnings.
- **JSON export:** structured totals and per-song data for scripts or other tools.
- **Optional transition ideas:** send the setlist to any OpenAI-compatible chat endpoint, with Ollama as the default local option.
- **Safe defaults:** `--print-prompt` shows the exact payload without making a network request.
- **Strict input validation:** malformed JSON, unknown fields, bad keys, and bad durations fail with a clear message instead of being silently ignored.

## Requirements

- Python 3.9 or newer.
- No third-party runtime packages.

## Install

From a checkout of this folder:

```bash
python3 -m pip install -e .
```

That installs the `setlist-pacing` command. If you would rather not install anything:

```bash
PYTHONPATH=src python3 -m setlist_pacing --help
```

## Quick start

Analyze the included example:

```bash
setlist-pacing analyze examples/wedding-set.json
```

```text
Setlist: Riverside Wedding Reception
Songs: 12
Music: 47:35
Transitions: 3:40 (20s between songs)
Estimated set length: 51:15

Pacing warnings (4):
- Back-to-back ballads: 'At Last', 'Make You Feel My Love', 'Perfect' (energy 2, 1, 2). Insert an upbeat song or trim one.
- Awkward key jump: 'Perfect' (Ab) to 'Shut Up and Dance' (D) is a tritone (6 semitones).
- Awkward key jump: 'Shut Up and Dance' (D) to 'Mr. Brightside' (Db) is a minor second (1 semitone).
- Awkward key jump: 'Sweet Caroline' (B) to 'Piano Man' (C) is a minor second (1 semitone).
```

Export a printable Markdown setlist:

```bash
setlist-pacing export examples/wedding-set.json --format markdown --output setlist.md
```

Export machine-readable JSON:

```bash
setlist-pacing export examples/wedding-set.json --format json --output setlist.json
```

Print the prompt that would be sent to the suggestion model, without making a network call:

```bash
setlist-pacing suggest examples/wedding-set.json --print-prompt
```

## Commands

### `analyze <setlist.json>`

Prints the song count, music time, transition time, estimated set length, and any pacing warnings.

### `export <setlist.json> [--format markdown|json] [--output PATH]`

Writes the setlist to stdout, or to `PATH` when `--output` / `-o` is given. Markdown is the default format. Parent directories must already exist; the command reports an error rather than creating them.

### `suggest <setlist.json> [options]`

Sends the setlist and its warnings to an OpenAI-compatible chat endpoint and prints a short list of transition or resequencing ideas.

| Option | Default | Purpose |
| --- | --- | --- |
| `--base-url URL` | `http://localhost:11434/v1` | OpenAI-compatible API base URL. |
| `--model NAME` | `llama3.2` | Model name sent to the endpoint. |
| `--timeout SECONDS` | `60` | Request timeout. |
| `--print-prompt` | off | Print the prompt and exit without a network call. |

Ask a local Ollama model:

```bash
ollama serve
ollama pull llama3.2
setlist-pacing suggest examples/wedding-set.json
```

Point it at another OpenAI-compatible endpoint:

```bash
setlist-pacing suggest examples/wedding-set.json \
  --base-url https://your-endpoint.example/v1 \
  --model your-model
```

If that endpoint needs a bearer token, load it into `OPENAI_API_KEY` in your shell for that command only. The tool reads the variable when present and never writes it to disk:

```bash
read -rs OPENAI_API_KEY
export OPENAI_API_KEY
setlist-pacing suggest examples/wedding-set.json
```

You can also pass the token through a process manager or secret store of your choice. No key is required for the default local Ollama endpoint.

## Setlist file format

A setlist is one JSON object. `transition_seconds` is the gap between songs and defaults to 20. Unknown fields are rejected so typos do not pass silently.

```json
{
  "name": "Riverside Wedding Reception",
  "transition_seconds": 20,
  "songs": [
    {
      "title": "Signed, Sealed, Delivered",
      "duration": "3:20",
      "key": "F",
      "energy": 4,
      "notes": "Opener"
    },
    {
      "title": "Valerie",
      "duration": "3:55",
      "key": "Eb",
      "energy": 5
    }
  ]
}
```

### Fields

| Field | Required | Notes |
| --- | --- | --- |
| `name` | yes | Non-empty setlist name. |
| `songs` | yes | Non-empty ordered list of song objects. |
| `transition_seconds` | no | Gap between songs; defaults to `20`. Use `0` for a straight-through set. |
| `title` | yes | Non-empty song title. |
| `duration` | yes | Whole seconds (`200`), `m:ss` (`3:20`), or `h:mm:ss` (`1:02:03`). Must be greater than zero. |
| `key` | yes | Key name such as `C`, `F#m`, `Bb`, `A minor`, or `D MIN`. |
| `energy` | yes | Whole number from `1` (ballad) through `5` (peak). |
| `notes` | no | Free text, shown in exports and in the suggestion prompt. |

Both `#` and `b` accidentals are accepted. Only one accidental is allowed, so use `F#` or `Gb` rather than `F##`. Major and minor are tracked for display and parsing, while the pacing check compares tonics.

## What it checks

- **Estimated set length:** total song durations plus one transition gap between each pair of songs. The gap is not counted after the final song.
- **Awkward key jumps:** adjacent songs whose tonics are a minor second (1 semitone) or a tritone (6 semitones) apart. Same key, whole steps, thirds, fourths, and fifths are treated as smooth.
- **Back-to-back ballads:** any run of two or more adjacent songs with energy 1 or 2.

These are pacing heuristics, not a substitute for the band's ears. The point is to catch obvious problems before the gig, not to automate taste.

## Output files

Markdown exports include a title, a timing summary, a song table, and a warnings section. JSON exports include the same information in a stable structure:

```json
{
  "name": "Riverside Wedding Reception",
  "song_count": 12,
  "music_seconds": 2855,
  "transition_seconds_between_songs": 20,
  "transition_total_seconds": 220,
  "total_seconds": 3075,
  "estimated_length": "51:15",
  "songs": [
    {
      "position": 1,
      "title": "Signed, Sealed, Delivered",
      "key": "F",
      "energy": 4,
      "duration_seconds": 200,
      "duration": "3:20",
      "notes": "Opener"
    }
  ],
  "warnings": []
}
```

The real export lists every song and warning; the example above is abbreviated for readability.

## Exit codes

- `0`: success.
- `1`: invalid setlist, unreadable output path, or failed suggestion request.
- `130`: interrupted with Ctrl+C.

Errors are printed to stderr, so scripts can separate normal output from failures.

## Privacy

Everything runs locally. There is no account, telemetry, or bundled key. The `suggest` command is the only network feature, and it contacts only the endpoint you configure. Use `--print-prompt` to inspect the exact payload first. The test suite, `analyze`, `export`, and `suggest --print-prompt` make no network requests.

## Development

Install the project with development tools:

```bash
python3 -m pip install -e ".[dev]"
```

Run the full check suite:

```bash
python3 -m pytest
python3 -m ruff check .
python3 -m mypy src/setlist_pacing
python3 -m build
```

The test suite runs offline and uses a fake transport for suggestion tests. It does not call a live Ollama or third-party endpoint.

## Project layout

```text
src/setlist_pacing/
  analysis.py   timing totals and pacing warnings
  cli.py        argument parsing and command handlers
  export.py     Markdown and JSON output
  models.py     setlist data models, validation, JSON loading
  music.py      key parsing and interval checks
  suggest.py    optional OpenAI-compatible suggestions
tests/          offline pytest suite
examples/       example setlist JSON
```

## Limitations

- Key-jump detection is intentionally simple: it compares tonics, not voice leading, capo choices, or modulation.
- Energy is entered by the user. The tool does not infer energy from audio.
- The transition gap is one value for the whole set. It does not vary by song pairing or include time-of-night scheduling.
- Suggestions depend entirely on the endpoint and model you choose. Review them before the gig.
- This is a local CLI and Python package. It is not published to PyPI, and no remote repository or release is maintained here.

## License

MIT. See [LICENSE](LICENSE).

Copyright (c) 2026 Asdale Dynamics, LLC.
