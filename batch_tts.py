#!/usr/bin/env python3
"""
================================================================================
 Manbo Batch TTS Generator
================================================================================
 把 txt 文案批量转成曼波语音 MP3。

 输入：一个 txt 文件，一行 = 一段文案
 输出：按行号命名的 MP3 文件，例如 0001_你好.mp3, 0002_世界.mp3 ...

 依赖：
   - Python 3.8+
   - requests（pip install requests）

 用法：
   python batch_tts.py 文案.txt                     # 最简用法
   python batch_tts.py 文案.txt -s 10 -d 2          # 语速+10，间隔2秒
   python batch_tts.py 文案.txt --start 50           # 从第50行续跑
   python batch_tts.py 文案.txt -k YOUR_KEY          # 超免费额度用 API Key

 API 说明：
   - 免费：50 次/天/IP（无需 Key）
   - 付费：api.milorapart.top 获取 Key 后无限制
   - 接口：GET https://api.milorapart.top/apis/mbAIsc
   - 返回：{ code: 200, url: "音频下载地址" }

 作者：Broknsun
 许可证：MIT
================================================================================
"""

import argparse
import os
import re
import sys
import time
import json
import requests
from pathlib import Path


# ============================================================================
#  常量
# ============================================================================

# 免费接口（无需 Key，每天 50 次/IP）
API_URL = "https://api.milorapart.top/apis/mbAIsc"

# 付费接口（需要 Key，走 Bearer Token 认证）
API_URL_VIP = "https://api.milorapart.top/apis/mbAIscvip"

# txt 文件编码猜测顺序：
# utf-8-sig 必须在 utf-8 前面，否则 BOM 文件会被 utf-8 吞掉 BOM 字符
_ENCODINGS = ['utf-8-sig', 'utf-8', 'gbk', 'gb2312']

# Windows 文件名非法字符正则
_FILENAME_BLACKLIST = re.compile(r'[\\/:*?"<>|]')

# 空白字符压缩正则（多个空格/换行等 → 单个下划线）
_WHITESPACE_RE = re.compile(r'\s+')


# ============================================================================
#  工具函数
# ============================================================================

def sanitize_filename(text: str, max_len: int = 20) -> str:
    """
    把任意文本转成安全的文件名字段。

    处理逻辑：
      1. 去掉 Windows 非法字符（反斜杠 / : * ? " < > |）
      2. 连续空白 → 单个下划线（避免文件名里一堆空格）
      3. 截断到 max_len，防止路径过长
      4. 空文本兜底为 "audio"

    示例：
      "你好，世界！"   → "你好，世界！"
      "a/b:c?d"        → "abcd"
      "  hello  world  " → "hello_world"
    """
    safe = _FILENAME_BLACKLIST.sub('', text)
    safe = _WHITESPACE_RE.sub('_', safe).strip('_')
    if len(safe) > max_len:
        safe = safe[:max_len]
    return safe if safe else "audio"


def read_txt_lines(filepath: str) -> list[str]:
    """
    读取 txt 文件，返回去掉首尾空白后的非空行列表。

    自动尝试多种编码（UTF-8 → GBK → GB2312），
    适应不同来源的 txt 文件（记事本、WPS、导出等）。

    Raises:
        ValueError: 所有编码都失败时抛出
    """
    for enc in _ENCODINGS:
        try:
            with open(filepath, 'r', encoding=enc) as f:
                lines = [line.strip() for line in f if line.strip()]
            return lines
        except UnicodeDecodeError:
            continue

    raise ValueError(
        f"无法识别文件编码: {filepath}\n"
        f"请确保文件编码为 UTF-8 或 GBK"
    )


# ============================================================================
#  API 调用
# ============================================================================

def synthesize(text: str, fmt: str = "mp3", speed: int = 0,
               api_key: str = "") -> str:
    """
    调用曼波 TTS API，返回音频文件的临时下载 URL。

    参数：
      text    : 要合成的文本（300字以内效果最佳）
      fmt     : "mp3" 或 "wav"
      speed   : -50（最慢）到 +50（最快），0=正常
      api_key : 付费 Key，传空字符串走免费接口

    返回：
      音频文件的 URL 字符串

    工作流程：
      1. 拼 GET 请求参数（text / format / speed）
      2. 有 Key → 走 VIP 接口 + Bearer 认证
      3. 无 Key → 走免费接口，不带认证头
      4. 解析 JSON → 检查 code == 200 → 提取 url 字段

    Raises:
        RuntimeError: API 返回 code != 200 或缺少 url 字段
        requests.RequestException: 网络层面失败
    """
    # ---- 拼请求参数 ----
    params = {
        "text": text,
        "format": fmt,
        "speed": str(speed),
    }

    # ---- 判断走免费还是付费 ----
    if api_key:
        params["key"] = api_key
        url = API_URL_VIP
        headers = {"Authorization": f"Bearer {api_key}"}
    else:
        url = API_URL
        headers = {}

    # ---- 发请求 ----
    resp = requests.get(url, params=params, headers=headers, timeout=60)
    data = resp.json()

    # ---- 检查业务状态码 ----
    code = data.get("code", 0)
    if code != 200:
        msg = data.get("msg", "未知错误")
        raise RuntimeError(f"API 返回错误 (code={code}): {msg}")

    # ---- 提取音频 URL ----
    audio_url = data.get("url")
    if not audio_url:
        raise RuntimeError("API 响应中缺少 url 字段，可能接口格式有变")

    return audio_url


def download_file(url: str, save_path: str) -> None:
    """
    把 URL 指向的音频文件下载到本地。

    参数：
      url       : 音频文件的直链地址
      save_path : 本地保存路径（含文件名和扩展名）

    Raises:
        requests.RequestException: 下载失败
    """
    # timeout=120：音频文件可能较大，给足下载时间
    resp = requests.get(url, timeout=120)
    resp.raise_for_status()

    with open(save_path, 'wb') as f:
        f.write(resp.content)


# ============================================================================
#  主流程
# ============================================================================

def main():
    # ---- 强制 stdout/stderr 用 UTF-8，避免 GBK 控制台打印中文崩 ----
    try:
        if sys.stdout.encoding != 'utf-8':
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        if sys.stderr.encoding != 'utf-8':
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass  # 极老的 Python 版本没有 reconfigure，忽略

    # ======================== 1. 参数解析 ========================
    parser = argparse.ArgumentParser(
        description="曼波批量配音——把 txt 每行文案转成 MP3",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  python batch_tts.py 脚本.txt
  python batch_tts.py 脚本.txt -s 5 -o ./配音
  python batch_tts.py 脚本.txt --start 100 -d 2
        """
    )
    parser.add_argument(
        "input",
        help="输入的 txt 文件路径（每行一段文案）"
    )
    parser.add_argument(
        "--output-dir", "-o",
        default="./output",
        help="输出目录，默认 ./output"
    )
    parser.add_argument(
        "--speed", "-s",
        type=int, default=0,
        help="语速：-50（最慢） ~ +50（最快），默认 0"
    )
    parser.add_argument(
        "--delay", "-d",
        type=float, default=1.5,
        help="每条之间的间隔秒数，默认 1.5（太快可能触发限流）"
    )
    parser.add_argument(
        "--start",
        type=int, default=1,
        help="从第 N 行开始（1-based），跳过前 N-1 行。用于断点续传"
    )
    parser.add_argument(
        "--api-key", "-k",
        default="",
        help="付费 API Key，超过每天 50 次免费额度时使用"
    )
    parser.add_argument(
        "--format", "-f",
        choices=["mp3", "wav"], default="mp3",
        help="输出格式，默认 mp3"
    )
    parser.add_argument(
        "--prefix-len",
        type=int, default=20,
        help="文件名中取自原文的字符数上限，默认 20"
    )
    parser.add_argument(
        "--retry",
        type=int, default=3,
        help="失败重试次数，默认 3"
    )
    args = parser.parse_args()

    # ======================== 2. 读文件 ========================
    print(f"[1/4] 读取文件: {args.input}")
    try:
        lines = read_txt_lines(args.input)
    except Exception as e:
        print(f"错误: {e}")
        sys.exit(1)

    total = len(lines)
    print(f"      共 {total} 行有效文案")

    if total == 0:
        print("错误: 文件中没有有效内容（全是空行？）")
        sys.exit(1)

    if args.start > total:
        print(f"错误: --start={args.start} 超过了总行数 {total}")
        sys.exit(1)

    # ======================== 3. 准备输出目录 ========================
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[2/4] 输出目录: {out_dir.resolve()}")

    # 显示当前配置
    api_type = "VIP（付费）" if args.api_key else "免费（50次/天）"
    print(f"[3/4] 语速={args.speed}, 间隔={args.delay}s, "
          f"重试={args.retry}次, 格式={args.format}, 接口={api_type}")

    # ======================== 4. 逐行生成 ========================
    pending = total - args.start + 1  # 待处理行数
    print(f"[4/4] 开始生成 {pending} 条语音...\n")

    # 统计计数器
    success = 0   # 成功生成+下载
    failed = 0    # API调用失败 或 下载失败（重试耗尽）
    skipped = 0   # 跳过的行（start之前 + 文件已存在）
    errors = []   # 失败详情: [(行号, 文本预览, 错误信息), ...]

    for i, text in enumerate(lines, start=1):
        # ---- 跳过 start 之前的行 ----
        if i < args.start:
            skipped += 1
            continue

        # ---- 构造文件名：0001_前N字.mp3 ----
        fragment = sanitize_filename(text, args.prefix_len)
        filename = f"{i:04d}_{fragment}.{args.format}"
        filepath = out_dir / filename

        # ---- 已存在则跳过（支持断点续传）----
        if filepath.exists():
            print(f"  [{i:04d}/{total:04d}] 跳过（已存在）: {filename}")
            skipped += 1
            continue

        # ---- 调用 API，带重试 ----
        audio_url = None
        for attempt in range(1, args.retry + 1):
            try:
                audio_url = synthesize(
                    text,
                    fmt=args.format,
                    speed=args.speed,
                    api_key=args.api_key,
                )
                break  # 成功，跳出重试循环
            except Exception as e:
                if attempt < args.retry:
                    # 指数退避：第1次等2s，第2次等4s，第3次等6s
                    wait = attempt * 2
                    print(f"  [{i:04d}/{total:04d}] "
                          f"第{attempt}/{args.retry}次失败，{wait}s后重试: {e}")
                    time.sleep(wait)
                else:
                    # 重试耗尽，记录失败
                    errors.append((i, text[:30], str(e)))
                    failed += 1
                    print(f"  [{i:04d}/{total:04d}] 失败: {e}")

        if not audio_url:
            continue  # 本条失败，跳到下一行

        # ---- 下载音频 ----
        try:
            download_file(audio_url, str(filepath))
            size = filepath.stat().st_size  # 字节数
            preview = text[:40] + ("..." if len(text) > 40 else "")
            print(f"  [{i:04d}/{total:04d}] 完成 "
                  f"({size}B): {preview}")
            success += 1
        except Exception as e:
            errors.append((i, text[:30], f"下载失败: {e}"))
            failed += 1
            print(f"  [{i:04d}/{total:04d}] 下载失败: {e}")

        # ---- 请求间隔（最后一条不等待）----
        # 不加间隔容易被 API 限流，太短也会给服务器压力
        if i < total:
            time.sleep(args.delay)

    # ======================== 5. 汇总 ========================
    print(f"\n{'=' * 50}")
    print("运行汇总")
    print(f"{'=' * 50}")
    print(f"  总行数     : {total}")
    print(f"  成功       : {success}")
    print(f"  失败       : {failed}")
    print(f"  跳过       : {skipped}")
    print(f"  输出目录   : {out_dir.resolve()}")

    if errors:
        print(f"\n  失败详情:")
        for idx, txt, err in errors:
            print(f"    第 {idx:04d} 行: {txt}...")
            print(f"              原因: {err}")

    # ---- 输出 JSON 报告，方便程序化处理 ----
    report = {
        "input_file": os.path.abspath(args.input),
        "output_dir": str(out_dir.resolve()),
        "total_lines": total,
        "success": success,
        "failed": failed,
        "skipped": skipped,
        "errors": [
            {"line": idx, "text": txt, "error": err}
            for idx, txt, err in errors
        ],
    }
    report_path = out_dir / "batch_report.json"
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"\n  详细报告: {report_path}")


# ============================================================================
#  入口
# ============================================================================

if __name__ == "__main__":
    main()
