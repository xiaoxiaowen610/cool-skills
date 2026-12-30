#!/usr/bin/env python3
"""Generate a Liquid Drop page, site effect, component or MP4."""
import argparse
import base64
import html
import json
import sys
from pathlib import Path


def image_url(path):
    data = path.read_bytes()
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        kind = "png"
    elif data.startswith(b"\xff\xd8\xff"):
        kind = "jpeg"
    elif data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        kind = "webp"
    else:
        raise ValueError("背景图需要 PNG、JPEG 或 WebP 格式")
    return "data:image/" + kind + ";base64," + base64.b64encode(data).decode("ascii")


def main():
    parser = argparse.ArgumentParser(description="按输出后缀生成 HTML、MP4、网站脚本或 React / Vue 组件")
    parser.add_argument("--title", default="Liquid Drop", help=r"用 \n 换行，空字符串隐藏标题")
    parser.add_argument("--theme", choices=["ocean", "sunset", "aurora"], default="ocean")
    parser.add_argument("--image", type=Path, help="嵌入本地图片并替换内置背景")
    parser.add_argument("--mode", choices=["interactive", "film", "clean"], help="HTML 默认 interactive，视频默认 film")
    parser.add_argument("--size", default="1080x1920", help="视频宽x高，均为偶数")
    parser.add_argument("--seconds", type=int, default=12, help="视频时长（秒）")
    parser.add_argument("--fps", type=int, choices=[24, 30, 60], default=30)
    parser.add_argument("--cycle", action="store_true", help="视频循环渐变三套内置配色")
    parser.add_argument("--output", type=Path, default=Path("liquid-drop.html"))
    args = parser.parse_args()
    suffix = args.output.suffix.lower()
    if suffix not in (".html", ".mp4", ".js", ".jsx", ".vue"):
        parser.error("输出后缀需为 .html、.mp4、.js、.jsx 或 .vue")
    if args.output.exists() or args.output.is_symlink():
        parser.error("输出已存在，请指定新的 --output 文件名")
    if args.cycle and (args.image or suffix != ".mp4"):
        parser.error("--cycle 仅用于内置背景的 MP4")
    assets = Path(__file__).resolve().parents[1] / "assets"
    try:
        if suffix in (".js", ".jsx", ".vue"):
            if args.image or args.mode or args.title != "Liquid Drop" or args.theme != "ocean":
                parser.error("网站和组件直接使用现有内容，标题、配色、图片和模式请在宿主页面设置")
            code = (assets / "liquid-drop.js").read_text(encoding="utf-8")
            # Inline the shared ES module so each generated file stands alone.
            code = code.replace("export function mountLiquidDrop", "function mountLiquidDrop", 1)
            if suffix != ".js":
                wrapper = (assets / ("LiquidDrop" + suffix)).read_text(encoding="utf-8")
                code = wrapper.replace("import { mountLiquidDrop } from './liquid-drop.js';", code)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("x", encoding="utf-8") as output:
                output.write(code)
            print(args.output.resolve())
            return
        template = assets / "index.html"
        page = template.read_text(encoding="utf-8")
        config = {
            "title": args.title.replace(r"\n", "\n").strip(),
            "theme": args.theme,
            "image": image_url(args.image) if args.image else "",
            "mode": args.mode or ("film" if suffix == ".mp4" else "interactive"),
        }
        start = page.index("const settings = ") + len("const settings = ")
        end = page.index(";", start)
        literal = json.dumps(config, separators=(",", ":")).replace("<", r"\u003c")
        page = page[:start] + literal + page[end:]
        title = html.escape(config["title"] or "Liquid Drop")
        page = page.replace("<title>Liquid Drop</title>", f"<title>{title}</title>", 1)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        if suffix == ".mp4":
            sys.dont_write_bytecode = True
            from export_mp4 import render
            render(page, args)
        else:
            with args.output.open("x", encoding="utf-8") as output:
                output.write(page)
    except FileExistsError:
        parser.error("输出已存在，请指定新的 --output 文件名")
    except (ValueError, OSError, RuntimeError) as error:
        parser.error(str(error))
    print(args.output.resolve())


if __name__ == "__main__":
    main()
