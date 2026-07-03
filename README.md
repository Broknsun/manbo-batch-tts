# Manbo Batch TTS / 曼波批量配音

> 把 txt 文案批量转成曼波语音 MP3。丢进去一个文本，吐出来一排命名好的音频。
> Batch text-to-speech: drop a `.txt` file, get numbered `.mp3` files — one per line.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

基于 [Manbo TTS](https://github.com/xmimu/manbo-tts) 的 MiloraAPI 接口，适合视频配音、有声内容批量制作。
Powered by [Manbo TTS](https://github.com/xmimu/manbo-tts) MiloraAPI. Perfect for video voiceovers and audio content creation.

---

## 快速开始 / Quick Start

```bash
# 安装依赖 / Install
pip install -r requirements.txt

# 运行 / Run
python batch_tts.py 文案.txt

# Windows 用户直接双击 run.bat（自动装依赖）
# Windows: double-click run.bat (auto-installs deps)
```

## 用法 / Usage

```
python batch_tts.py <文案.txt> [参数]
```

| 参数 | 说明 | 默认值 |
|---|---|---|
| `-o, --output-dir` | 输出目录 | `./output` |
| `-s, --speed` | 语速：-50（慢）~ +50（快） | `0` |
| `-d, --delay` | 每条间隔秒数，防限流 | `1.5` |
| `--start N` | 从第 N 行续跑，断点续传 | `1` |
| `-k, --api-key` | 付费 Key，超免费额度用 | 无 |
| `-f, --format` | 输出格式 `mp3` / `wav` | `mp3` |
| `--retry N` | 失败重试次数 | `3` |

## 示例 / Examples

```bash
# 基础 / Basic
python batch_tts.py 脚本.txt

# 调语速 + 指定输出目录 / Custom speed & output dir
python batch_tts.py 脚本.txt -s 10 -o ./配音文件

# 断点续传（已有文件自动跳过）/ Resume from line 50
python batch_tts.py 脚本.txt --start 50

# 超免费额度用 Key / With API key
python batch_tts.py 脚本.txt -k 你的KEY
```

## 输入格式 / Input Format

纯文本，一行 = 一段配音。空行自动跳过。
Plain text, one line = one clip. Empty lines ignored.

```
欢迎来到曼波语音生成器
今天天气真不错呀
这是第三条测试文案
曼波曼波我是小曼波
```

## 输出 / Output

```
output/
├── 0001_欢迎来到曼波语音生成器.mp3
├── 0002_今天天气真不错呀.mp3
├── 0003_这是第三条测试文案.mp3
├── 0004_曼波曼波我是小曼波.mp3
└── batch_report.json          ← 运行报告
```

## 额度说明 / Rate Limits

| 类型 | 限制 | 获取方式 |
|---|---|---|
| 免费 | 50 次/天/IP | 开箱即用 |
| 付费 | 无限制 | [api.milorapart.top](https://api.milorapart.top/) 获取 Key |

## 许可证 / License

MIT — 随便用，注明出处即可。
