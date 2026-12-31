# 文字点选与语义图片素材

## 语义图库

首版十二张图片由内置 imagegen 生成，经逐张检查，分别标注为四张小汽车、四张船只和四张水果。每图只包含一个主要类别，题目与类别关系定义在 `server/verification/selections.py`，没有使用未经确认的自动标签。

最终素材位于 `server/assets/semantic/`。`manifest.json` 保存场景提示词、共同生成约束、生成输出编号、类别、尺寸、字节数和 SHA-256。每张 `768 × 768` JPEG，质量 82，约 64–133 KB。原始生成 PNG 留在生成输出归档，服务端只读取项目中的压缩图。

生成采用写实照片风格，主体在 100 像素缩略图下可辨认，画面不包含文字、品牌、人物或其他题库类别。车辆包含轿车、两厢车、SUV 与双门车，船只包含帆船、机动艇、皮艇和木划艇，水果包含苹果、香蕉、橙子和葡萄。实际输入场景及共同约束整理在清单中。

运行时裁为 `192 × 192` JPEG，质量 84，当前每张约 7–12 KB，九张图片和题面 JSON 约 117–124 KB。下发图片使用 data URL，格子只有临时随机标识。公开响应不包含清单标签、来源文件名或正确集合。

当前自定义上传后台管理旋转和滑块的通用素材。语义图库使用独立清单，增加类别需要同时补齐图片、审核标签和明确题目；后台标注编辑与自定义语义题库尚待实现。

## 字体与题面

每次生成字符、数字、算术、GIF 字母或文字点选时，服务端随机选用斜线排线、网点印刷、霓虹描边、双色套印、波纹填充和立体浮雕中的一种。GIF 的固定字母和干扰字母共用字体与表现方式。运算符保持接近水平。浏览器只接收合并后的图像。

文字点选从 99 个汉字中抽取 8 个，随机混排黑体、印刷体和手写体。背景叠加笔画局部、弧线和曲线纹理。生成器先排满 8 个位置，再逐个尝试移位。移动后点击区域和字形外框各自保持分离。服务端仍按 27 像素半径校验 3 次有序点击。静态试玩的四张 300 × 180 索引 PNG 约 23–26 KB。

字体位于 `server/assets/fonts/`，各自附有 SIL Open Font License 1.1 许可。来源和使用范围如下。

| 字体来源 | 本地文件 | 用途 |
| --- | --- | --- |
| [Noto Sans SC](https://github.com/google/fonts/tree/main/ofl/notosanssc) | `NotoSansSC.ttf`、`OFL.txt` | 可变字体，中文使用 600 和 700，其他字符使用 800 和 900 |
| [Ma Shan Zheng](https://github.com/google/fonts/tree/main/ofl/mashanzheng) | `Brush.ttf`、`Brush-OFL.txt` | 手写体 |
| [ZCOOL XiaoWei](https://github.com/google/fonts/tree/main/ofl/zcoolxiaowei) | `Print.ttf`、`Print-OFL.txt` | 印刷体和背景笔画 |
| [Bungee](https://github.com/google/fonts/tree/main/ofl/bungee) | `Block.ttf`、`Block-OFL.txt` | 粗体填充与霓虹描边 |
| [Lora](https://github.com/google/fonts/tree/main/ofl/lora) | `Serif.ttf`、`Serif-OFL.txt` | 衬线字，固定字重 700 |

新增的四个文件是使用 FontTools 4.69.1 离线裁剪并改名的子集。中文子集覆盖 `selections.py` 的 `CLICK_CHARACTERS`，西文子集覆盖大写 A–Z、0–9 和 `+-=?`。扩充字符集时同步扩充对应子集并运行 `test_lettering.py`。运行服务无需安装 FontTools 或访问外部字体站。

## 网页图像

`scripts/optimize-web-assets.py` 从现有品牌原图生成网页 WebP，保留原图。官网与 demo 使用约 36 KB 的主图，图库展示使用约 51–77 KB 的品牌图。

```bash
.venv/bin/python scripts/optimize-web-assets.py
```

图片扩容、压缩和随机排布的效果以功能及传输体积为验收内容。对抗识别与真人完成率需要另行评估。
