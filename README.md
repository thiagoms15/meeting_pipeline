# Meeting Transcript & Summary Pipeline

Automates: OBS video → extract audio → Whisper transcription → Ollama summary.
Supports English/Portuguese (auto-detect).

___

## Prerequisites

**System tools** (not Python packages):
```bash
# Fedora/RHEL
sudo dnf install ffmpeg

# Ubuntu/Debian  
sudo apt install ffmpeg

# Arch
sudo pacman -S ffmpeg
```

**Ollama** (download models ahead):

```bash
ollama pull llama3.1:8b    # or your preferred model
ollama serve               # keep running in background
```

## Setup (Python Virtual Environment)
- Create venv:

```bash
python3 -m venv .venv
```

- Activate venv:

```bash
source .venv/bin/activate   # Linux/macOS
```

- Upgrade pip & install deps:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

- Deactivate when done:

```bash
deactivate
```
___

## Usage
- Basic example:

```bash
# With venv activated
python meeting_pipeline.py ./2026-02-20-daily.mkv \
  --work-dir ./meeting_outputs \
  --summary-lang auto
```

- Full options:

```bash
python meeting_pipeline.py INPUT.mkv [OPTIONS]

--work-dir DIR        Output folder for WAV/transcript/summary (default: ./meeting_pipeline_output)
--whisper-model SIZE  tiny|base|small|medium|large (default: small)
--ollama-model NAME   Ollama model (default: llama3.1:8b)
--summary-lang LANG   auto|en|pt (default: auto)
--keep-audio          Keep extracted WAV file (default: deletes after use)
```

- What it produces
In --work-dir (e.g. `./meeting_outputs`):

```text
meeting_outputs/
├── 2026-02-20-daily.wav              ← extracted audio (deleted if --keep-audio false)
├── 2026-02-20-daily_transcript.txt   ← raw text transcript
├── 2026-02-20-daily_transcript.json  ← transcript + timestamps/segments
└── 2026-02-20-daily_summary.txt      ← structured summary (key points, actions, etc.)
```

## Workflow for daily use

- Record meeting with OBS (audio-only setup).

- Activate venv: `source .venv/bin/activate`

- Run: `python meeting_pipeline.py meeting.mkv --summary-lang pt`

- Read `./meeting_outputs/meeting_summary.txt`

## Customization
- Faster Whisper: `--whisper-model base` (less accurate but 2x faster).

- Different model: `--ollama-model qwen2:7b` or `--ollama-model phi3:mini`.

- Force Portuguese summary: `--summary-lang pt`.

- Keep audio for debugging: `--keep-audio`.

## Troubleshooting
- "ffmpeg not found": Install ffmpeg via package manager.

- Ollama connection error: Ensure ollama serve is running.

- CUDA/GPU issues: Whisper auto-uses CUDA if available; Ollama uses GPU by default.

- Long transcript chunks: Ollama handles up to ~8k tokens well. Very long meetings auto-chunk internally.

