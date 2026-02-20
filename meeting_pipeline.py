#!/usr/bin/env python3
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import whisper
import ollama


def run_ffmpeg_to_wav(input_video: Path, output_audio: Path) -> None:
    """
    Extracts audio as 16 kHz mono WAV from a video file using ffmpeg.
    """
    cmd = [
        "ffmpeg",
        "-y",                   # overwrite
        "-i", str(input_video),
        "-vn",                  # no video
        "-acodec", "pcm_s16le", # WAV
        "-ar", "16000",         # 16 kHz (good for Whisper)
        "-ac", "1",             # mono
        str(output_audio),
    ]
    print("Running ffmpeg:", " ".join(cmd))
    subprocess.run(cmd, check=True)


def transcribe_with_whisper(
    audio_path: Path,
    model_name: str = "small",
) -> dict:
    """
    Uses local Whisper to transcribe the audio.
    Language is auto-detected; you can optionally bias to EN/PT via `language` param.
    """
    print(f"Loading Whisper model: {model_name}")
    model = whisper.load_model(model_name)  # tiny, base, small, medium, large

    print(f"Transcribing audio: {audio_path}")
    result = model.transcribe(
        str(audio_path),
        language=None,
        verbose=False,
        task="transcribe",
    )

    return result


def summarize_with_ollama(
    transcript_text: str,
    model: str = "gpt-oss:20b",
    language: str = "auto",
) -> str:
    """
    Sends the transcript to Ollama and returns a structured summary.
    language: "auto", "en", or "pt".
    """
    if language not in ("auto", "en", "pt"):
        raise ValueError("language must be 'auto', 'en', or 'pt'")

    if language == "en":
        summary_lang_instruction = "Write the summary in English."
    elif language == "pt":
        summary_lang_instruction = "Escreve o resumo em Português."
    else:
        summary_lang_instruction = (
            "If most of the transcript is in Portuguese, answer in Portuguese, "
            "otherwise answer in English."
        )

    system_prompt = (
        "You are an assistant that summarizes business meetings.\n"
        "You receive a raw transcript (possibly from automatic speech recognition), "
        "with some transcription errors.\n"
        "Your goals:\n"
        "1. Extract the main topics discussed.\n"
        "2. List key decisions made.\n"
        "3. List action items with owners and (if mentioned) deadlines.\n"
        "4. Highlight open questions or risks.\n"
        "5. Do not invent information that is not clearly implied by the transcript.\n"
        f"{summary_lang_instruction}\n"
    )

    user_prompt = (
        "Here is the full meeting transcript:\n\n"
        f"{transcript_text}\n\n"
        "Now provide a concise, structured summary following the goals above. "
        "Use bullet points where appropriate."
    )

    print(f"Calling Ollama model: {model}")
    resp = ollama.chat(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )

    return resp["message"]["content"]


def main():
    parser = argparse.ArgumentParser(
        description="Pipeline: video -> ffmpeg -> Whisper -> Ollama summary "
                    "(supports EN/PT)."
    )
    parser.add_argument("input_video", type=Path, help="Path to OBS recording (e.g., .mkv, .mp4)")
    parser.add_argument(
        "--work-dir",
        type=Path,
        default=Path("./meeting_pipeline_output"),
        help="Directory to write intermediate files and results.",
    )
    parser.add_argument(
        "--whisper-model",
        default="small",
        choices=["tiny", "base", "small", "medium", "large"],
        help="Whisper model size (trade-off speed vs accuracy).",
    )
    parser.add_argument(
        "--ollama-model",
        default="gpt-oss:20b",
        help="Ollama model name/tag to use for summarization.",
    )
    parser.add_argument(
        "--summary-lang",
        default="auto",
        choices=["auto", "en", "pt"],
        help="Language for the summary: auto-detect, English, or Portuguese.",
    )
    parser.add_argument(
        "--keep-audio",
        action="store_true",
        help="Keep extracted WAV file (default is to keep).",
    )

    args = parser.parse_args()

    args.work_dir.mkdir(parents=True, exist_ok=True)

    # 1) Extract WAV from video
    audio_path = args.work_dir / (args.input_video.stem + ".wav")
    run_ffmpeg_to_wav(args.input_video, audio_path)

    # 2) Transcribe with Whisper
    transcript_result = transcribe_with_whisper(audio_path, model_name=args.whisper_model)

    # Save raw transcript (text + segments)
    transcript_txt_path = args.work_dir / (args.input_video.stem + "_transcript.txt")
    transcript_json_path = args.work_dir / (args.input_video.stem + "_transcript.json")

    transcript_txt_path.write_text(transcript_result["text"], encoding="utf-8")
    transcript_json_path.write_text(json.dumps(transcript_result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Transcript text saved to: {transcript_txt_path}")
    print(f"Transcript JSON (with segments) saved to: {transcript_json_path}")

    # 3) Summarize with Ollama
    summary = summarize_with_ollama(
        transcript_text=transcript_result["text"],
        model=args.ollama_model,
        language=args.summary_lang,
    )

    summary_path = args.work_dir / (args.input_video.stem + "_summary.txt")
    summary_path.write_text(summary, encoding="utf-8")
    print(f"Summary saved to: {summary_path}")

    # Optionally delete audio (comment out if you always want to keep)
    if not args.keep_audio:
        try:
            audio_path.unlink()
        except OSError:
            pass

    print("\n=== SUMMARY ===\n")
    print(summary)


if __name__ == "__main__":
    if not shutil.which("ffmpeg"):
        print("ffmpeg not found on PATH. Please install it first.", file=sys.stderr)
        sys.exit(1)
    main()

