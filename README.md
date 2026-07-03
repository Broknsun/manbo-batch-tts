# Manbo Batch TTS

Batch text-to-speech generator using [Manbo TTS](https://github.com/xmimu/manbo-tts) API via MiloraAPI.

Drop a `.txt` file, get numbered `.mp3` files — one per line.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Generate audio from txt
python batch_tts.py input.txt

# Or double-click run.bat on Windows (auto-installs deps)
```

## Usage

```
python batch_tts.py <input.txt> [options]

Options:
  -o, --output-dir DIR    Output directory (default: ./output)
  -s, --speed N           Voice speed: -50 to +50 (default: 0)
  -d, --delay N           Delay between requests in seconds (default: 1.5)
  --start N               Resume from line N (1-based)
  -k, --api-key KEY       API key for exceeding free limits
  -f, --format {mp3,wav}  Output format (default: mp3)
  --retry N               Retry count on failure (default: 3)
```

## Examples

```bash
# Basic usage
python batch_tts.py script.txt

# With speed and custom output dir
python batch_tts.py script.txt -s 10 -o ./voice_lines

# Resume from line 50 (skip already-generated files)
python batch_tts.py script.txt --start 50

# With API key (beyond free 50/day limit)
python batch_tts.py script.txt -k YOUR_API_KEY
```

## Input Format

Plain text file, one line = one audio clip. Empty lines are ignored.

```
Hello, welcome to Manbo TTS
The weather is nice today
This is the third test line
```

## Output

```
output/
├── 0001_Hello_welcome_to_Ma.mp3
├── 0002_The_weather_is_nice.mp3
├── 0003_This_is_the_third_t.mp3
└── batch_report.json
```

## Rate Limits

Free tier: **50 calls/day per IP**. Get an API key from [api.milorapart.top](https://api.milorapart.top/) for unlimited usage.

## License

MIT
