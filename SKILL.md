---
name: gf-ppt
description: 按参考视频的拆件拼装技法重做国风 PowerPoint 课件。适用于用户提出 gf ppt、封面元素同时汇合、目录往返、竖牌手风琴或场景跨页平滑接力，并需要可编辑中文课件的任务。
---

# gf ppt

让观众在翻页的过程中看到画面拼成。封面的人物、景物和标题同时起动、同时就位。正文使用清楚的简体中文，课文、注音、译文和题目保留为可编辑文字。

> **核心铁律（一课一风格，严禁跨课套皮）**：每篇课文必须根据题材、时代背景与意象**独立确立配色、开场动效、背景画卷、人物建筑拆件与前景装饰**。严禁直接沿用上一课的竹林、屋舍、宣纸、牌匾底图或烟雨视频去套皮新课文（如：做《西游记》必须重绘敦煌赤金/丹霞云海、灵山天宫、祥云金光动效，绝不复用《诫子书》的青绿竹林与蜀中民居）。

## 从原稿确定分镜

1. 先按原课件的页序建立内容清单。记录原文、问题、答案、图表和教师备注对应的新页。抽取工具给图片等对象打复查标记，图中的字、图解和字形演变须对照原页补录。若输入为 Word 或大纲，直接按段落建清单。
2. **确立本课专属视觉体系**：在动手画图前，先根据课文题材定下本课的专属色板（主底色、宣纸/绢帛底色、强调色、点睛色）、开场氛围视频类型（细雨 / 流金光尘 / 飞雪 / 云雾）与核心拆件清单（远景、建筑、人物、前景纹饰），确保整套素材 100% 契合本课主题、零跨课复用。
3. 有参考视频时，在关键转场的起点、中段和终点各取一帧。记录哪些物件沿用、哪些退出、哪些从画外进入，标题何时到位。视频可以确认运动效果，具体的 PowerPoint 对象结构要在制作时设计。
4. 给每件要移动的东西起一个稳定的名字。先画落稳后的布局，再往前一页推算起始位置。依课文结构选用目录、人物破框、手风琴或多层搭景；章节数、配色和开场氛围视频时长随题材调整。[六种转场分镜](references/choreography_patterns.md)

## 准备素材和文字

从本技能目录执行以下命令。Python 依赖为 `python-pptx`、`Pillow`、`numpy`、`opencv-python` 和 `lxml`。生成雨幕需要 `ffmpeg`；原生导出需要 Windows、支持平滑切换的桌面 PowerPoint 和 `pywin32`。

```powershell
python scripts/extract_source_pptx.py --input '原课件.pptx' --output 'work/source.json'
python scripts/font_audit.py --text '诫子书　目录　诵读　宁静致远' --output 'work/fonts.png'
```

把字体样张里的文字换成本课标题、难字和印章用字。用教室投影尺寸检查实际字形；特别留意“诫、书、录、读”等字，注音及印章也要看。优先用学生熟悉的宋体、楷体或微软雅黑，在目标电脑上检查替代字体。图章可用位图，正文优先放入原生文字框。

将人物、建筑、前景枝叶/祥云等按运动方向**为本课专门绘制或重做**为独立透明 PNG，保留统一的光向、画风和视角，不得直接照搬其他课文的成套底图与装饰件。若原课件已有贴合本课的高清插画，可抠图并统一调色融入本课画风。白底原图先抠图，再到深底上检查头发、浅色花瓣和衣袍。[拆件与提示词示例](references/art_prompt_guide.md)

```powershell
python scripts/mat_white_cutout.py --input 'work/raw_portrait.png' --output 'work/pieces/portrait.png' --trim
python scripts/mat_white_cutout.py --dir 'work/pieces' --qa-sheet 'work/cutouts.png'
python scripts/make_procedural_assets.py --out 'work/art' --theme emerald --ambient rain --ambient-seconds 1.5
```

抠图默认保留封闭的白色区域。若椅背、桌腿之间残留白底，用 `--hole X Y` 指定原图中空隙内的一点，每个空隙可各指定一次。`--pine-clean` 用于细小的枝叶空隙。程序化素材会按本课 `--theme` 重新生成专属绢帛/宣纸底纹、深色舞台底、墨窗、花窗竖牌，以及对应题材的开场氛围视频（`--ambient rain|embers|snow|mist`）。可用 `--landscape` 把本课景图嵌入墨窗，用 `--font` 和 `--seals` 生成本课专属四字印章。青绿（`emerald`）、敦煌赤金（`dunhuang`）、水墨（`ink`）、朱红（`vermilion`）和靛青（`indigo`）五种配色见脚本 `--help`。

## 编排相邻页

把每页落定后的对象写成 JSON，数组顺序从后景到前景。`morph_kit.py` 会在相邻页补上画外的同名对象，并给目标页写入原生 Morph。相同 `id` 表示同一物件；同一页内须唯一。图片的 `box` 用英寸表示左、上、宽、高，宽高比应与素材一致。文本卡把底色与文字放在同一个可编辑形状中。复杂卡片用 PowerPoint 组合，或将同卡各部件按同一位移量布置在上页画外，再在下页整体就位。

以下是可直接运行的两页分镜，保存为 `work/story.json`。第一状态在画外预置两个部件，第二状态让它们同步进入。正式封面可增加人物、远山、屋舍与枝叶对象，图片路径相对于分镜文件。第三页继续使用同一 `id` 并调整 `box`，即可让已出现的物件滑到新位置。

```json
{"scenes":[
  {"hold_ms":600,"objects":[]},
  {"duration_ms":1000,"objects":[
    {"id":"title","text":"诫子书","font":"楷体","pt":58,"box":[1,2,5,1.4],"enter":"left"},
    {"id":"quote","text":"静以修身，俭以养德。","fill":"365849","box":[6,2,6,1.4],"enter":"right"}
  ]}
]}
```

```powershell
python scripts/morph_kit.py 'work/story.json' 'work/draft.pptx'
```

`enter` 和 `exit` 接受 `left/right/top/bottom`；默认从左进、向右出。`vertical: true` 使用东亚竖排。`duration_ms` 是进入该页的转场时长，`hold_ms` 控制自动翻页；课堂讲解页可省略 `hold_ms`，由教师点击推进。章节聚焦页复用相同目录对象，手风琴的每次展开只改变牌匾与详情卡的位置。把带图文的牌匾做成一个可编辑单元可保持平移时的相对位置。

## 放映验收

```powershell
python scripts/com_finalize_export.py --input 'work/draft.pptx' --output-pptx 'work/课件.pptx' --output-mp4 'work/放映.mp4' --qa-dir 'work/预览'
```

用新的输出文件名和空的预览目录。可选 `--rain-video work/art/ambient_rain.mp4 --rain-slide 1` 把静音雨幕嵌在首个状态的最底层；该页的其他可见背景用原生底色。需要脉络生长时，按 `anim_pin_line_0`、`anim_pin_dot_0`、`anim_pin_box_0`、`anim_pin_txt_0` 命名引线、圆点、底框、正文，按节点递增编号，再传入 `--grow-pins-slide 页码 --grow-pins-count 节点数`。可选动画只应用在第一次封装的草稿上。

原生导出会产生可编辑 PPTX、逐页 1080 高度的 PNG 与 720p/30fps 的放映视频。首先按“零跨课套皮”红线核查整套风格、色板、开场动效与景物拆件是否完全贴合本课主题；再检查封面中段能否同时看见多件物体向目标移动，标题是否同期到位，正文是否随底框移动，最后核对原稿到成品的内容清单。没有桌面 PowerPoint 时可检查对象与 XML，并明确标注原生放映待验。[放映验收清单](references/qa_checklist.md)
