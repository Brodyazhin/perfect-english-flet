# generate_icon.py
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 4                 # суперсэмплинг 4x для гладких краёв
BASE = 512            # итоговый размер
W = BASE * S


def s(v):
    return int(round(v * S))


def rounded_mask(size, radius):
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return m


def vertical_gradient(size, top_color, bottom_color):
    img = Image.new("RGBA", (1, size))
    px = img.load()
    for y in range(size):
        t = y / max(1, size - 1)
        r = int(top_color[0] + (bottom_color[0] - top_color[0]) * t)
        g = int(top_color[1] + (bottom_color[1] - top_color[1]) * t)
        b = int(top_color[2] + (bottom_color[2] - top_color[2]) * t)
        a = int(top_color[3] + (bottom_color[3] - top_color[3]) * t)
        px[0, y] = (r, g, b, a)
    return img.resize((size, size), Image.Resampling.BILINEAR)


def load_font(size):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "arialbd.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return None


def draw_apple(canvas, cx, cy, r):
    """Стилизованное светящееся яблоко."""
    glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([cx - r * 1.25, cy - r * 1.25, cx + r * 1.25, cy + r * 1.25],
               fill=(255, 80, 90, 140))
    glow = glow.filter(ImageFilter.GaussianBlur(s(18)))
    canvas.alpha_composite(glow)

    d = ImageDraw.Draw(canvas)
    # Тело яблока (две пересекающиеся окружности + основа)
    d.ellipse([cx - r, cy - r * 0.85, cx + r * 0.15, cy + r * 0.95], fill=(239, 68, 68, 255))
    d.ellipse([cx - r * 0.15, cy - r * 0.85, cx + r, cy + r * 0.95], fill=(220, 38, 38, 255))
    d.ellipse([cx - r * 0.85, cy - r * 0.35, cx + r * 0.85, cy + r], fill=(239, 68, 68, 255))

    # Блик
    d.ellipse([cx - r * 0.65, cy - r * 0.55, cx - r * 0.15, cy - r * 0.05],
              fill=(255, 170, 170, 180))

    # Черешок
    d.line([cx, cy - r * 0.85, cx + r * 0.12, cy - r * 1.35], fill=(180, 120, 70, 255), width=s(5))

    # Листик
    d.ellipse([cx + r * 0.08, cy - r * 1.38, cx + r * 0.72, cy - r * 0.95],
              fill=(52, 211, 153, 255))


def main():
    # Фон: тёмный градиент
    bg = vertical_gradient(W, (12, 18, 34, 255), (7, 11, 22, 255))

    # Мягкое внутреннее свечение по центру
    halo = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse([s(90), s(70), s(422), s(420)], fill=(56, 189, 248, 55))
    halo = halo.filter(ImageFilter.GaussianBlur(s(70)))
    bg.alpha_composite(halo)

    # --- Неоновая рамка (внешнее свечение) ---
    glow_cy = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_cy)
    gd.rounded_rectangle([s(28), s(28), s(484), s(484)], radius=s(108),
                         outline=(56, 189, 248, 220), width=s(14))
    glow_cy = glow_cy.filter(ImageFilter.GaussianBlur(s(20)))
    bg.alpha_composite(glow_cy)

    glow_pu = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    pd = ImageDraw.Draw(glow_pu)
    pd.rounded_rectangle([s(36), s(36), s(476), s(476)], radius=s(100),
                         outline=(139, 92, 246, 140), width=s(10))
    glow_pu = glow_pu.filter(ImageFilter.GaussianBlur(s(26)))
    bg.alpha_composite(glow_pu)

    d = ImageDraw.Draw(bg)
    # Чёткая неоновая рамка
    d.rounded_rectangle([s(28), s(28), s(484), s(484)], radius=s(108),
                        outline=(125, 211, 252, 255), width=s(7))

    # --- Речевое облако (bubble) ---
    bx1, by1, bx2, by2 = s(110), s(112), s(402), s(352)
    # Свечение облака
    b_glow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    bgd = ImageDraw.Draw(b_glow)
    bgd.rounded_rectangle([bx1, by1, bx2, by2], radius=s(44),
                          fill=(56, 189, 248, 70))
    # Хвостик облака для свечения
    bgd.polygon([(s(168), by2 - s(10)), (s(148), s(406)), (s(228), by2 - s(4))],
                fill=(56, 189, 248, 70))
    b_glow = b_glow.filter(ImageFilter.GaussianBlur(s(22)))
    bg.alpha_composite(b_glow)

    # Заливка облака
    d.rounded_rectangle([bx1, by1, bx2, by2], radius=s(44),
                        fill=(17, 28, 52, 255),
                        outline=(56, 189, 248, 255), width=s(7))
    # Хвостик
    d.polygon([(s(164), by2 - s(4)), (s(142), s(404)), (s(224), by2 - s(2))],
              fill=(17, 28, 52, 255), outline=(56, 189, 248, 255))
    # Перекрываем шов между облаком и хвостиком
    d.line([(s(170), by2 - s(2)), (s(218), by2 - s(2))],
           fill=(17, 28, 52, 255), width=s(6))

    # --- Буква "A" внутри облака ---
    cx, cy = s(256), s(232)
    font_size = s(154)
    font = load_font(font_size)
    letter_glow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ld = ImageDraw.Draw(letter_glow)
    if font:
        bbox = ld.textbbox((0, 0), "A", font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        tx = cx - tw // 2 - bbox[0]
        ty = cy - th // 2 - bbox[1]
        ld.text((tx, ty), "A", font=font, fill=(56, 189, 248, 200))
        letter_glow = letter_glow.filter(ImageFilter.GaussianBlur(s(14)))
        bg.alpha_composite(letter_glow)

        d = ImageDraw.Draw(bg)
        d.text((tx, ty), "A", font=font, fill=(248, 250, 252, 255))
        # Тонкая бирюзовая обводка-тень снизу
        d.text((tx, ty + s(3)), "A", font=font, fill=(56, 189, 248, 90))
        d.text((tx, ty), "A", font=font, fill=(248, 250, 252, 255))
    else:
        # Геометрическая "A" (fallback, если шрифтов нет)
        top = (cx, cy - s(76))
        left = (cx - s(72), cy + s(74))
        right = (cx + s(72), cy + s(74))
        bar_l = (cx - s(38), cy + s(28))
        bar_r = (cx + s(38), cy + s(28))
        pts = [top, right, (cx + s(46), cy + s(74)), (cx + s(18), cy + s(74)),
               bar_r, bar_l, (cx - s(18), cy + s(74)), (cx - s(46), cy + s(74)),
               left, top]
        d.line([top, left], fill=(248, 250, 252, 255), width=s(22), joint="curve")
        d.line([top, right], fill=(248, 250, 252, 255), width=s(22), joint="curve")
        d.line([bar_l, bar_r], fill=(248, 250, 252, 255), width=s(18))

    # --- Яблоко-акцент снизу справа ---
    draw_apple(bg, s(388), s(388), s(42))

    # --- Маска squircle и финальный ресайз ---
    mask = rounded_mask(W, s(108))
    out = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    out.paste(bg, (0, 0), mask)

    out = out.resize((BASE, BASE), Image.Resampling.LANCZOS)

    os.makedirs("assets", exist_ok=True)
    out.save("assets/icon.png", "PNG", optimize=True)
    print("✅ Иконка сохранена: assets/icon.png (512x512)")


if __name__ == "__main__":
    main()
