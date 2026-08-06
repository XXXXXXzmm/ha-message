"""线性图标渲染模块。

统一笔画粗细与圆头圆角（Lucide/Feather 风格），4 倍超采样抗锯齿。
既供设置窗口运行时兜底渲染，也供 gen_icons.py 生成 assets/icons 资源。
"""
from PIL import Image, ImageDraw

STROKE = 1.7
SUPERSAMPLE = 4
KINDS = ("status", "mqtt", "system", "link", "power", "terminal", "save")
# 与 settings_gui.COLORS 中 primary/muted/white 保持一致
COLOR_VARIANTS = {"primary": "#2563EB", "muted": "#6B7280", "white": "#FFFFFF"}


def draw_icon(kind, color, size=20, final=True):
    """绘制图标并返回 PIL 图像。

    final=True 返回 size×size 的抗锯齿成品；final=False 返回超采样大图，
    用于保存高质量资源文件。
    """
    scale = SUPERSAMPLE
    image = Image.new("RGBA", (size * scale, size * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    stroke_w = round(STROKE * scale)

    def P(x, y):
        return (x * scale, y * scale)

    def dot(x, y, r=0.85):
        draw.ellipse([*P(x - r, y - r), *P(x + r, y + r)], fill=color)

    def path(points):
        draw.line([P(*p) for p in points], fill=color, width=stroke_w, joint="curve")
        for x, y in points:
            dot(x, y)

    def ring(x, y, r):
        draw.ellipse([*P(x - r, y - r), *P(x + r, y + r)], outline=color, width=stroke_w)

    if kind == "status":
        # 活动脉冲线
        path([(2.5, 10), (6, 10), (8.5, 4.5), (11.5, 15.5), (14, 10), (17.5, 10)])
    elif kind == "mqtt":
        # 网络拓扑：一个 broker 两个 client
        path([(8.6, 7.7), (6.4, 12.0)])
        path([(11.4, 7.7), (13.6, 12.0)])
        ring(10, 4.9, 2.4)
        ring(5, 14.8, 2.4)
        ring(15, 14.8, 2.4)
    elif kind == "system":
        # 三行滑杆
        path([(3, 5), (9.9, 5)])
        path([(15.1, 5), (17, 5)])
        dot(12.5, 5, 2.1)
        path([(3, 10), (4.9, 10)])
        path([(10.1, 10), (17, 10)])
        dot(7.5, 10, 2.1)
        path([(3, 15), (10.4, 15)])
        path([(15.6, 15), (17, 15)])
        dot(13, 15, 2.1)
    elif kind == "link":
        # 地球：URL/网络配置
        ring(10, 10, 7)
        draw.ellipse([*P(7, 3), *P(13, 17)], outline=color, width=stroke_w)
        path([(3, 10), (17, 10)])
    elif kind == "power":
        draw.arc([*P(3, 3.5), *P(17, 17.5)], 310, 230, fill=color, width=stroke_w)
        dot(14.5, 5.14)
        dot(5.5, 5.14)
        path([(10, 2.5), (10, 9.5)])
    elif kind == "terminal":
        path([(4.25, 5.75), (8.25, 9.75), (4.25, 13.75)])
        path([(10.75, 14.25), (15.75, 14.25)])
    elif kind == "save":
        draw.rounded_rectangle([*P(3, 3), *P(17, 17)], radius=2 * scale, outline=color, width=stroke_w)
        path([(7, 3.2), (7, 7.5), (13, 7.5), (13, 3.2)])
        path([(6, 17), (6, 12.5), (14, 12.5), (14, 17)])

    if final:
        image = image.resize((size, size), Image.Resampling.LANCZOS)
    return image
