"""生成 demo_photos/ 演示图片（一次性工具，输出提交进 Git）。

每张图是简单风景/人像构图：渐变天空 + 太阳/月亮 + 山形 + 水面，
按账号主题配色，横图 1200x800、竖图 800x1200，JPEG 输出。
在 backend/ 目录运行：python -m scripts.generate_demo_photos
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

REPO_ROOT = Path(__file__).resolve().parents[2]
OUTPUT = REPO_ROOT / "demo_photos"

# 账册清单：文件名与 seed.py 中 DEMO_ALBUMS 保持一致；h=横图 v=竖图。
PLAN = {
    "demo_a": {
        "coast_morning": {"palettes": ["dawn", "dawn", "sea", "sea", "mist"], "sizes": ["h", "h", "v", "h", "h"]},
        "weekend_notes": {"palettes": ["mist", "dawn", "sea"], "sizes": ["v", "h", "v"]},
    },
    "demo_c": {
        "mountain_hike": {"palettes": ["forest", "forest", "alpine", "autumn"], "sizes": ["h", "v", "h", "h"]},
        "film_drafts": {"palettes": ["autumn", "forest", "alpine"], "sizes": ["h", "h", "v"]},
    },
    "demo_d": {
        "street_portraits": {"palettes": ["dusk", "noir", "amber", "dusk"], "sizes": ["v", "v", "h", "v"]},
        "family_album": {"palettes": ["amber", "noir", "dusk"], "sizes": ["h", "v", "h"]},
    },
    "demo_e": {
        "city_nights": {"palettes": ["night", "neon", "night", "neon"], "sizes": ["h", "h", "v", "h"]},
        "sketches": {"palettes": ["neon", "night", "mist"], "sizes": ["v", "h", "h"]},
    },
}

PALETTES = {
    "dawn": ((252, 214, 175), (240, 138, 92), (94, 69, 84)),
    "sea": ((186, 219, 219), (94, 158, 160), (33, 71, 82)),
    "mist": ((228, 226, 221), (164, 172, 172), (98, 110, 113)),
    "forest": ((214, 231, 208), (110, 158, 118), (42, 79, 62)),
    "alpine": ((205, 222, 234), (120, 154, 178), (45, 71, 92)),
    "autumn": ((240, 221, 192), (198, 134, 84), (94, 60, 50)),
    "dusk": ((224, 188, 178), (150, 106, 122), (60, 49, 72)),
    "noir": ((206, 208, 210), (122, 130, 136), (44, 50, 56)),
    "amber": ((247, 224, 184), (212, 160, 94), (101, 76, 55)),
    "night": ((126, 140, 158), (52, 66, 88), (18, 26, 38)),
    "neon": ((164, 148, 190), (86, 78, 132), (30, 28, 52)),
}


def _lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _vertical_gradient(size, top, bottom):
    image = Image.new("RGB", size)
    for y in range(size[1]):
        image.putpixel((0, y), 0)
    data = []
    height = size[1]
    for y in range(height):
        color = _lerp(top, bottom, y / (height - 1))
        data.extend([color] * size[0])
    image = Image.new("RGB", size)
    image.putdata(data)
    return image


def _scene(palette_name: str, landscape: bool, seed: int) -> Image.Image:
    size = (1200, 800) if landscape else (800, 1200)
    sky_top, sky_mid, dark = PALETTES[palette_name]
    image = _vertical_gradient(size, sky_top, sky_mid)
    draw = ImageDraw.Draw(image)
    width, height = size

    # 天体：位置随序号错开，避免每张构图雷同。
    sun_r = width // 11
    sun_x = width * (0.22 + 0.16 * (seed % 4))
    sun_y = height * (0.18 + 0.06 * (seed % 3))
    sun_color = _lerp(sky_top, (255, 244, 224), 0.85)
    draw.ellipse(
        (sun_x - sun_r, sun_y - sun_r, sun_x + sun_r, sun_y + sun_r),
        fill=sun_color,
    )

    # 山形：两层三角剪影。
    horizon = int(height * 0.62)
    ridge_color = _lerp(sky_mid, dark, 0.55)
    far_color = _lerp(sky_mid, dark, 0.3)
    peak = width // 3
    draw.polygon(
        [(0, horizon), (peak, int(height * (0.38 + 0.05 * (seed % 3)))), (width, horizon)],
        fill=far_color,
    )
    draw.polygon(
        [(int(width * 0.25), horizon + 6), (int(width * 0.62), int(height * (0.45 + 0.04 * (seed % 2)))), (width + 30, horizon + 6)],
        fill=ridge_color,
    )

    # 水面：横向色带 + 天体倒影。
    water = _vertical_gradient((width, height - horizon), sky_mid, dark)
    image.paste(water, (0, horizon))
    draw = ImageDraw.Draw(image)
    reflection_center = (int(sun_x), horizon + (height - horizon) // 3)
    for i in range(5):
        w = sun_r * (1.5 - i * 0.22)
        draw.ellipse(
            (reflection_center[0] - w, reflection_center[1] - 8 + i * 16,
             reflection_center[0] + w, reflection_center[1] + 8 + i * 16),
            fill=_lerp(sun_color, sky_mid, 0.35 + i * 0.1),
        )
    for i in range(4):
        y = horizon + 24 + i * (height - horizon) // 5
        draw.line([(0, y), (width, y)], fill=_lerp(sky_mid, dark, 0.5), width=2)

    return image.filter(ImageFilter.GaussianBlur(0.6))


def main() -> None:
    OUTPUT.mkdir(exist_ok=True)
    index = 0
    for username, albums in PLAN.items():
        for album, spec in albums.items():
            for i, (palette, size_code) in enumerate(zip(spec["palettes"], spec["sizes"]), start=1):
                index += 1
                image = _scene(palette, landscape=size_code == "h", seed=index)
                target = OUTPUT / f"{username}_{album}_{i:02d}.jpg"
                image.save(target, format="JPEG", quality=82, optimize=True)
                print(f"{target.name}  {image.size[0]}x{image.size[1]}")
    print(f"共生成 {index} 张演示图片 -> {OUTPUT}")


if __name__ == "__main__":
    main()
