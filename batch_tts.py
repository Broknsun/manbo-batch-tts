#!/usr/bin/env python3
"""
Manbo Batch TTS Generator
Reads a txt file line by line, generates MP3 for each line via Manbo API.
Output: numbered MP3 files with auto-naming.

Usage:
    python batch_tts.py input.txt
    python batch_tts.py input.txt --speed 10 --delay 2 --start 5
    python batch_tts.py input.txt --api-key YOUR_KEY --output-dir ./my_audio
"""

import argparse
import os
import re
import sys
import time
import json
import requests
from pathlib import Path

API_URL = "https://api.milorapart.top/apis/mbAIsc"
API_URL_VIP = "https://api.milorapart.top/apis/mbAIscvip"


def sanitize_filename(text, max_len=20):
    """Convert text to a safe filename fragment."""
    # Remove/replace unsafe chars
    safe = re.sub(r'[\\/:*?"<>|]', '', text)
    # Replace whitespace sequences with single underscore
    safe = re.sub(r'\s+', '_', safe)
    # Trim to max_len
    if len(safe) > max_len:
        safe = safe[:max_len]
    return safe or "audio"


def read_lines(filepath):
    """Read non-empty lines from a txt file."""
    encodings = ['utf-8', 'utf-8-sig', 'gbk', 'gb2312']
    for enc in encodings:
        try:
            with open(filepath, 'r', encoding=enc) as f:
                lines = [line.strip() for line in f if line.strip()]
            return lines
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Cannot decode file: {filepath}")


def call_tts_api(text, fmt="mp3", speed=0, api_key=""):
    """Call the Manbo TTS API and return the audio URL."""
    params = {
        "text": text,
        "format": fmt,
        "speed": str(speed),
    }
    if api_key:
        params["key"] = api_key

    url = API_URL_VIP if api_key else API_URL
    headers = {}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    resp = requests.get(url, params=params, headers=headers, timeout=60)
    data = resp.json()

    code = data.get("code", 0)
    if code != 200:
        msg = data.get("msg", "Unknown error")
        raise RuntimeError(f"API error (code={code}): {msg}")

    audio_url = data.get("url")
    if not audio_url:
        raise RuntimeError("Response missing audio URL")

    return audio_url


def download_audio(audio_url, save_path):
    """Download audio from URL to local path."""
    resp = requests.get(audio_url, timeout=120)
    resp.raise_for_status()
    with open(save_path, 'wb') as f:
        f.write(resp.content)


def main():
    parser = argparse.ArgumentParser(
        description="Manbo Batch TTS - txt to MP3 generator"
    )
    parser.add_argument("input", help="Input txt file (one line = one audio)")
    parser.add_argument("--output-dir", "-o", default="./output",
                        help="Output directory (default: ./output)")
    parser.add_argument("--speed", "-s", type=int, default=0,
                        help="Voice speed: -50 to +50 (default: 0)")
    parser.add_argument("--delay", "-d", type=float, default=1.5,
                        help="Delay between requests in seconds (default: 1.5)")
    parser.add_argument("--start", type=int, default=1,
                        help="Start from line N (1-based, for resume)")
    parser.add_argument("--api-key", "-k", default="",
                        help="API key for exceeding free limits")
    parser.add_argument("--format", "-f", choices=["mp3", "wav"], default="mp3",
                        help="Output audio format (default: mp3)")
    parser.add_argument("--prefix-len", type=int, default=20,
                        help="Max chars from text used in filename (default: 20)")
    parser.add_argument("--retry", type=int, default=3,
                        help="Retry count on failure (default: 3)")
    parser.add_argument("--use-vip", action="store_true",
                        help="Force use VIP API endpoint")

    args = parser.parse_args()

    # Read input
    print(f"[1/4] Reading: {args.input}")
    try:
        lines = read_lines(args.input)
    except Exception as e:
        print(f"ERROR: {e}")
        sys.exit(1)

    total = len(lines)
    print(f"       Found {total} non-empty lines")

    if args.start > total:
        print(f"ERROR: --start ({args.start}) > total lines ({total})")
        sys.exit(1)

    # Prepare output
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[2/4] Output dir: {out_dir.resolve()}")
    print(f"[3/4] Settings: speed={args.speed}, delay={args.delay}s, "
          f"retry={args.retry}, format={args.format}")

    # Batch process
    print(f"[4/4] Generating {total - args.start + 1} audio files...\n")

    success = 0
    failed = 0
    skipped = 0
    errors = []

    for i, text in enumerate(lines, start=1):
        if i < args.start:
            skipped += 1
            continue

        # Build filename: NNN_first_chars.mp3
        name_fragment = sanitize_filename(text, args.prefix_len)
        filename = f"{i:04d}_{name_fragment}.{args.format}"
        save_path = out_dir / filename

        # Skip if already exists
        if save_path.exists():
            print(f"  [{i:04d}/{total:04d}] SKIP (exists): {filename}")
            skipped += 1
            continue

        # Try with retries
        audio_url = None
        for attempt in range(1, args.retry + 1):
            try:
                audio_url = call_tts_api(
                    text, fmt=args.format, speed=args.speed,
                    api_key=args.api_key
                )
                break
            except Exception as e:
                if attempt < args.retry:
                    wait = attempt * 2
                    print(f"  [{i:04d}/{total:04d}] Retry {attempt}/{args.retry} "
                          f"in {wait}s: {e}")
                    time.sleep(wait)
                else:
                    errors.append((i, text[:30], str(e)))
                    failed += 1
                    print(f"  [{i:04d}/{total:04d}] FAIL: {e}")
                    audio_url = None

        if not audio_url:
            continue

        # Download
        try:
            download_audio(audio_url, str(save_path))
            file_size = save_path.stat().st_size
            preview = text[:40] + ("..." if len(text) > 40 else "")
            print(f"  [{i:04d}/{total:04d}] OK ({file_size}B): {preview}")
            success += 1
        except Exception as e:
            errors.append((i, text[:30], f"Download: {e}"))
            failed += 1
            print(f"  [{i:04d}/{total:04d}] DOWNLOAD FAIL: {e}")

        # Delay between requests (skip last)
        if i < total:
            time.sleep(args.delay)

    # Summary
    print(f"\n{'='*50}")
    print(f"SUMMARY")
    print(f"{'='*50}")
    print(f"  Total lines : {total}")
    print(f"  Success     : {success}")
    print(f"  Failed      : {failed}")
    print(f"  Skipped     : {skipped}")
    print(f"  Output dir  : {out_dir.resolve()}")

    if errors:
        print(f"\n  Failed items:")
        for idx, txt, err in errors:
            print(f"    Line {idx:04d}: {txt}... -> {err}")

    # Save report
    report = {
        "input": os.path.abspath(args.input),
        "output_dir": str(out_dir.resolve()),
        "total": total,
        "success": success,
        "failed": failed,
        "skipped": skipped,
        "errors": [{"line": idx, "text": txt, "error": err}
                    for idx, txt, err in errors],
    }
    report_path = out_dir / "batch_report.json"
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"\n  Report saved: {report_path}")


if __name__ == "__main__":
    main()
