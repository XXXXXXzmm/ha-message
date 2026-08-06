"""生成 assets/icons 图标资源：python gen_icons.py

修改 icon_render.py 中的图形或配色后，重新运行本脚本刷新资源。
"""
import os

from icon_render import COLOR_VARIANTS, KINDS, draw_icon

OUT_DIR = os.path.join("assets", "icons")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for kind in KINDS:
        for variant, hex_color in COLOR_VARIANTS.items():
            image = draw_icon(kind, hex_color, final=False)
            path = os.path.join(OUT_DIR, f"{kind}_{variant}.png")
            image.save(path)
            print("saved", path)


if __name__ == "__main__":
    main()
