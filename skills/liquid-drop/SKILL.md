---
name: liquid-drop
description: 生成可拖动、折射文字和图片的液态玻璃水滴动效。支持离线 HTML、竖屏或横屏 MP4、在现有网页局部添加跟手水滴，以及生成 React 和 Vue 3 组件。适用于水滴交互、网站特效和社交平台演示视频。
---

# Liquid Drop

按用户需要交付可用文件。只想展示效果时默认生成独立 HTML，明确要求视频时直接导出 MP4。给现有网站加效果时沿用项目技术栈，在用户指定区域接入，不为此迁移框架。

从本文件定位 [scripts/create.py](scripts/create.py)。下方命令以 Skill 目录为基准，实际调用时传入脚本绝对路径，输出到用户指定位置或当前项目内未占用的文件名。生成器根据输出后缀选择功能，不覆盖已有文件。除视频外，生成文件只需 Python 3 标准库。

## 独立 HTML 和视频

```sh
python3 scripts/create.py --output demo.html
python3 scripts/create.py --title '灵感\n流动' --theme sunset --mode film --output portrait.html
python3 scripts/create.py --title 'Liquid Drop' --cycle --output demo.mp4
python3 scripts/create.py --image ./photo.jpg --title '' --mode clean --size 1920x1080 --output photo.mp4
```

- 标题默认为 Liquid Drop。竖屏英文按空格自动分行，中文可用字面量 `\n` 分行。传 `--title ''` 隐藏标题。
- 内置配色有深海蓝 `ocean`、落日橙 `sunset`、极光绿 `aurora`。指定 `--image` 会用本地 PNG、JPEG 或 WebP 覆盖内置背景。图片居中裁切，HTML 会嵌入原图，交付时说明这一点。
- HTML 默认 `interactive`。拖动后右上角按钮或空格恢复自动播放。地址末尾加 `#film` 或 `#clean` 重新打开可预览录屏布局。`film` 保留 Skill 署名，`clean` 隐藏控件和署名。两者保留标题，拖动打断播放时松手 1.2 秒后续播。系统开启减少动态效果时默认静止。
- MP4 默认 `film`、1080×1920、12 秒、30 fps、无声 H.264。可传 `--size 宽x高`（偶数像素）、`--seconds 整秒数`、`--fps 24|30|60`。内置背景可选 `--cycle` 每 4 秒渐变换色，完整循环为 12 秒。导出器只渲染内置场景，不能自动录制任意网站或用户手势。
- [MP4 渲染器](scripts/export_mp4.py) 需要 Python Playwright、可用 WebGL 的 Chromium 或本机 Chrome、带 libx264 的 FFmpeg。优先使用现有环境。若 Python 缺 Playwright 且有 uv，可以用 `uv run --no-project --with playwright python` 替代命令中的 `python3`，首次可能下载依赖。若只缺浏览器，可在对应环境中运行 `python -m playwright install chromium`。避免改动目标项目依赖。检查视频实际时长、分辨率和前中后帧，确认水滴有移动。
- 定制独立画面时，在生成副本的 `paint()` 内绘制需要折射的内容。没有 Python 时可复制 [assets/index.html](assets/index.html) 手动配置副本的 `settings`，以安全的 JSON 字面量写入并转义小于号。WebGL 不可用时 HTML 使用简化 2D 放大镜，缺少平滑融合和色散。

## 接入现有网站

先定位实际目标元素与挂载位置，优先使用有明确尺寸和背景的局部区域。生成脚本后，在已有页面加载它并挂载。下例选择器和路径需按项目替换。

```sh
python3 scripts/create.py --output liquid-drop.js
```

```html
<script src="./liquid-drop.js"></script>
<script>
  const removeDrop = mountLiquidDrop(document.querySelector('#hero'), { radius: 90, autoplay: true });
</script>
```

脚本放在目标节点之后，页面销毁时调用 `removeDrop()`。模块项目也可直接复制 [ES 模块](assets/liquid-drop.js)，使用具名导入 `mountLiquidDrop`。生成的普通脚本适合经典 script 标签。

网页接入使用 SVG 滤镜实时折射已有内容，呈现单颗跟手水滴，保留宿主点击和触屏滚动。半径单位为 CSS 像素。`autoplay: false` 关闭自动轨迹。滤镜可能改变层叠关系并裁切溢出内容，避开全站根节点、固定导航、带独立变换或动态滤镜的容器。只折射目标内部内容，无法折射透过透明容器看到的外部背景。严格 CSP 需允许滤镜使用的数据图片，勿自行放宽站点策略。

## React 和 Vue 3

只生成项目需要的组件。每个输出都内置同一份网页脚本，使用现有框架即可。

```sh
python3 scripts/create.py --output LiquidDrop.jsx
python3 scripts/create.py --output LiquidDrop.vue
```

React 使用默认导入 `import LiquidDrop from './LiquidDrop.jsx'`，示例为 `<LiquidDrop radius={90} autoplay={false}><h1>Hello</h1></LiquidDrop>`。Vue 3 在 script setup 内导入 `LiquidDrop.vue`，示例为 `<LiquidDrop :radius="90" :autoplay="false"><h1>Hello</h1></LiquidDrop>`。组件渲染一个 div 并在卸载时清理。如果加包裹层会改变布局，优先在已有节点的 ref 上直接挂载 ES 模块。

接入后检查标题是否随指针折射、按钮和滚动能否正常使用、组件重复挂载或更新参数是否残留滤镜。未提供目标项目时可交付脚本和调用示例，说明实际测试范围。
