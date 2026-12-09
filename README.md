# gf-ppt

`gf-ppt` 用于把中文课件制作成可编辑的国风 PowerPoint。它侧重原生 Morph（平滑）转场，让人物、景物和标题从画外同时进入并在页面上拼合，也支持目录往返、人物破框、牌匾展开和场景跨页移动。

每份课件都根据自己的题材设计视觉风格、颜色、背景、氛围动效和插画素材。面向课堂时使用清楚易读的简体中文字体，正文和教学内容保留为 PowerPoint 可编辑对象。

## 效果预览

`gf-ppt` 会围绕每篇课文重新设计画面风格和素材。下面分别展示青绿山水风格的《诫子书》和敦煌赤金风格的《西游记》页面。

![《诫子书》青绿画卷课件页面](assets/jiezishu-slides.png)

![《西游记》敦煌赤金课件页面](assets/xiyouji-slides.png)

## 使用方式

在支持技能调用的 Codex 对话中输入 `$gf-ppt`，并附上课件或说明要制作的主题。例如：

```text
$gf-ppt 请按这份课件的内容重做，保留全部练习，封面元素同时拼合，并导出可编辑 PPT 和放映视频。
```

完整工作流程和分镜 JSON 格式见 [SKILL.md](SKILL.md)。

## 制作流程

1. 提取原课件文本、页面结构和备注，建立内容清单，并检查嵌入图片中的文字和图示。
2. 根据本课主题确定色板、开场氛围、景物和人物素材。可使用本课原稿里的插画，也可专门绘制、生成或加工新素材。避免把另一篇课文的整套美术素材直接套用过来。
3. 检查中文字体效果和素材抠图，在深色背景上复查透明图片的边缘。
4. 用有稳定名称的图片与文字对象编排各页。相邻页共享对象名称时，PowerPoint 可对其位置和大小应用原生 Morph 转场。
5. 用桌面 PowerPoint 导出可编辑 PPTX、逐页 PNG 和放映 MP4，再检查内容、文字溢出和转场画面。

## 配套文件

### 脚本

| 文件 | 用途 |
| --- | --- |
| `scripts/extract_source_pptx.py` | 提取 PPTX 的文本、表格、对象名称、页序与备注，标记需要人工查看的图片对象。 |
| `scripts/font_audit.py` | 将本课标题、难字和印章文字渲染成字体样张，供人工检查。 |
| `scripts/mat_white_cutout.py` | 移除白底图的外部白色背景，并生成透明 PNG 或抠图总览。 |
| `scripts/make_procedural_assets.py` | 生成主题纸纹、深色舞台、墨窗、花窗牌匾、印章和可选开场氛围视频。 |
| `scripts/morph_kit.py` | 根据分镜 JSON 构建带原生 Morph 转场的 PPTX 草稿。 |
| `scripts/com_finalize_export.py` | 通过 Windows PowerPoint 导出最终 PPTX、逐页 PNG 和 720p/30fps MP4，可选加入配套动画。 |

### 参考资料

- [转场编排范式](references/choreography_patterns.md) 收录封面同步汇合、目录枢纽、人物破框、牌匾展开、场景搭建和收官页的布局参考。
- [插画拆件提示词指南](references/art_prompt_guide.md) 说明如何按人物、建筑、前景和景物等独立准备素材。
- [放映验收清单](references/qa_checklist.md) 用于复查动画、简体中文、抠图边缘、版面和原稿内容。

## 命令行示例

从 `gf-ppt` 目录运行脚本。示例中的 `work` 是自行准备的工作目录。

```powershell
python scripts/extract_source_pptx.py --input '原课件.pptx' --output 'work/source.json'
python scripts/font_audit.py --text '本课标题　难字　印章文字' --output 'work/fonts.png'
python scripts/make_procedural_assets.py --out 'work/art' --theme dunhuang --ambient embers --ambient-seconds 1.5
python scripts/morph_kit.py 'work/story.json' 'work/draft.pptx'
python scripts/com_finalize_export.py --input 'work/draft.pptx' --output-pptx 'work/成品.pptx' --output-mp4 'work/放映.mp4' --qa-dir 'work/pages'
```

可选主题为 `emerald`、`dunhuang`、`ink`、`vermilion` 和 `indigo`。氛围视频支持 `rain`、`embers`、`snow` 和 `mist`。配色与氛围需根据具体课题调整。

## 运行环境

需要 Python 3.10 或更新版本，以及以下 Python 套件：

```powershell
python -m pip install python-pptx Pillow numpy opencv-python lxml pywin32
```

生成氛围视频还需要 `ffmpeg`。最终的 PowerPoint 原生导出需要 Windows、已安装 Microsoft PowerPoint 和 `pywin32`。脚本生成的字体样张和抠图总览需要人工检查，不能单独判断字体是否容易辨认或抠图是否正确。

## 动态预览

《西游记》片段展示了页面元素通过 Morph 转场组合成画面的效果。

![《西游记》Morph 转场动态预览](assets/xiyouji-morph-preview.gif)
