"""Render the standalone template on a fixed clock and stream JPEG frames to FFmpeg."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


# Run a full orbit before capture so the spring and trailing bead loop smoothly.
PREPARE = """async () => {
  if (settings.image) await picture.decode();
  await document.fonts.ready;
  if (!gl || gl.isContextLost()) throw Error('MP4 需要可用的 WebGL，请检查 Chromium 图形支持');
  setRunning(true);
  for (let i = 0; i < 1440; i++) step(1 / 120);
  const order = Object.keys(palettes);
  const start = order.indexOf(settings.theme);
  window.captureDrop = (ms, cycle) => {
    if (cycle) {
      const phase = ms / 4000;
      const index = Math.floor(phase);
      const fraction = phase - index;
      if (fraction >= .88) {
        const next = order[(start + index + 1) % order.length];
        if (settings.theme !== next) {
          const before = source.cloneNode();
          before.getContext('2d').drawImage(source, 0, 0);
          settings.theme = next;
          paint();
          const after = source.cloneNode();
          after.getContext('2d').drawImage(source, 0, 0);
          window.fade = {before, after};
        }
        ctx.drawImage(fade.before, 0, 0);
        ctx.globalAlpha = .5 - .5 * Math.cos(Math.PI * (fraction - .88) / .12);
        ctx.drawImage(fade.after, 0, 0);
        ctx.globalAlpha = 1;
        renderer.upload();
      } else if (window.fade) {
        ctx.drawImage(fade.after, 0, 0);
        renderer.upload();
        window.fade = null;
      }
    }
    frame(ms + 1);
    if (gl.isContextLost()) throw Error('WebGL 上下文已丢失');
  };
}"""


def render(html, args):
    try:
        width, height = map(int, args.size.lower().split("x"))
    except ValueError:
        raise ValueError("--size 示例 1080x1920") from None
    if min(width, height) < 2 or width % 2 or height % 2 or args.seconds <= 0:
        raise ValueError("MP4 宽高应为正偶数，时长应大于零")
    if args.mode == "interactive":
        raise ValueError("MP4 请选 film 或 clean 模式")
    if not shutil.which("ffmpeg"):
        raise RuntimeError("未找到 FFmpeg。请使用带 libx264 的 FFmpeg 并将它加入 PATH")
    try:
        from playwright.sync_api import sync_playwright, Error
    except ImportError:
        raise RuntimeError("MP4 需要 Python Playwright。请用含 playwright 的 Python 或 uv run --with playwright python 调用生成器") from None

    with tempfile.TemporaryDirectory(dir=args.output.parent) as directory, sync_playwright() as pw:
        folder = Path(directory).resolve()
        source = folder / "capture.html"
        source.write_text(html, encoding="utf-8")
        video = folder / "render.mp4"
        launch = {}
        if not Path(pw.chromium.executable_path).exists():
            launch["channel"] = "chrome"
        try:
            browser = pw.chromium.launch(**launch)
            scale = min(3, max(1, min(width, height) / 405))
            page = browser.new_page(
                viewport={"width": round(width / scale), "height": round(height / scale)},
                device_scale_factor=scale, offline=True, reduced_motion="no-preference",
            )
            page.add_init_script("window.requestAnimationFrame = () => 1")
            page.goto(source.as_uri())
            page.evaluate(PREPARE)
            command = [
                "ffmpeg", "-v", "error", "-nostdin", "-f", "image2pipe", "-framerate",
                str(args.fps), "-vcodec", "mjpeg", "-i", "pipe:0", "-an", "-vf",
                f"scale={width}:{height}:in_range=full:out_range=tv:out_color_matrix=bt709,setsar=1",
                "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-colorspace", "bt709",
                "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", str(video),
            ]
            with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
                for i in range(args.seconds * args.fps):
                    page.evaluate("([t, cycle]) => window.captureDrop(t, cycle)", [1000 * i / args.fps, args.cycle])
                    encoder.stdin.write(page.screenshot(type="jpeg", quality=96))
            if encoder.returncode or not video.is_file() or not video.stat().st_size:
                raise RuntimeError("FFmpeg 未生成视频，请检查上方编码错误")
            browser.close()
        except Error as exc:
            raise RuntimeError(f"浏览器渲染失败，请检查 Chromium 或 Chrome 和 WebGL 支持。{exc}") from exc
        # Publish the completed file without replacing any existing destination.
        os.link(video, args.output)
