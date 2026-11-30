"""Đồ họa giao diện Cờ Caro phong cách làng quê cổ điển."""

from PIL import Image, ImageDraw, ImageFilter, ImageFont


SKY_TOP = (178, 214, 232)
SKY_BOTTOM = (232, 245, 250)
PAPER_BASE = (242, 248, 252)
GRID_LINE = (176, 212, 229)
BOARD_LINE = (118, 169, 198)
BOARD_BORDER = (74, 130, 164)
INK = "#243b4a"
MUTED = "#486578"
X_COLOR = "#1565c0"
O_COLOR = "#d84315"
GOLD = "#f5b62e"
PANEL_BG = "#d9ebf5"
PANEL_INNER = "#e7f2f8"

_FONT_CACHE = {}


def load_font(size, bold=False, serif=False):
    key = (size, bold, serif)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    if serif:
        candidates = (
            ("palab.ttf" if bold else "pala.ttf"),
            ("timesbd.ttf" if bold else "times.ttf"),
            ("segoeuib.ttf" if bold else "segoeui.ttf"),
        )
    else:
        candidates = (
            ("segoeuib.ttf" if bold else "segoeui.ttf"),
            ("tahomabd.ttf" if bold else "tahoma.ttf"),
            ("arialbd.ttf" if bold else "arial.ttf"),
        )
    font = None
    for name in candidates:
        try:
            font = ImageFont.truetype(name, size)
            break
        except OSError:
            continue
    if font is None:
        font = ImageFont.load_default()
    _FONT_CACHE[key] = font
    return font


def _vertical_gradient(width, height, top_rgb, bottom_rgb):
    image = Image.new("RGBA", (width, height))
    draw = ImageDraw.Draw(image)
    denom = max(1, height - 1)
    for y in range(height):
        t = y / denom
        r = int(top_rgb[0] + (bottom_rgb[0] - top_rgb[0]) * t)
        g = int(top_rgb[1] + (bottom_rgb[1] - top_rgb[1]) * t)
        b = int(top_rgb[2] + (bottom_rgb[2] - top_rgb[2]) * t)
        draw.line((0, y, width, y), fill=(r, g, b, 255))
    return image


def _draw_clouds(image, width, height):
    clouds = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(clouds)
    blobs = (
        (0.08, 0.16, 0.14, 0.05), (0.14, 0.14, 0.11, 0.06),
        (0.45, 0.10, 0.16, 0.05), (0.53, 0.12, 0.12, 0.05),
        (0.75, 0.18, 0.15, 0.06), (0.83, 0.15, 0.11, 0.05),
        (0.28, 0.42, 0.18, 0.06), (0.62, 0.38, 0.20, 0.06),
    )
    for cx, cy, rx, ry in blobs:
        x0, y0 = (cx - rx) * width, (cy - ry) * height
        x1, y1 = (cx + rx) * width, (cy + ry) * height
        draw.ellipse((x0, y0, x1, y1), fill=(255, 255, 255, 115))
    clouds = clouds.filter(ImageFilter.GaussianBlur(radius=16))
    return Image.alpha_composite(image, clouds)


def _draw_mountains(image, width, height):
    layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    horizon = height * 0.86

    # Dãy núi xa mờ phía chân trời.
    far = [
        (0, horizon), (width * 0.06, height * 0.62), (width * 0.18, height * 0.68),
        (width * 0.30, height * 0.54), (width * 0.44, height * 0.66),
        (width * 0.58, height * 0.56), (width * 0.72, height * 0.65),
        (width * 0.86, height * 0.44), (width * 0.96, height * 0.58), (width, horizon),
    ]
    draw.polygon(far, fill=(182, 206, 214, 210))

    # Ngọn núi cao bên phải sau cánh diều và ngôi nhà.
    peak_x, peak_y = width * 0.83, height * 0.40
    draw.polygon(
        [(width * 0.65, horizon), (peak_x, peak_y), (width * 0.85, horizon)],
        fill=(158, 185, 194, 235),
    )
    draw.polygon(
        [(peak_x, peak_y), (width * 1.02, horizon), (width * 0.84, horizon)],
        fill=(134, 163, 173, 235),
    )

    # Đồi thấp phía gần bên trái và giữa.
    near = [
        (0, horizon), (width * 0.08, height * 0.71), (width * 0.22, height * 0.74),
        (width * 0.36, height * 0.69), (width * 0.52, height * 0.76),
        (width * 0.68, height * 0.71), (width, height * 0.78), (width, horizon),
    ]
    draw.polygon(near, fill=(166, 193, 184, 230))
    layer = layer.filter(ImageFilter.GaussianBlur(radius=1.5))
    return Image.alpha_composite(image, layer)


def _draw_kite(draw, width, height):
    kx, ky = width * 0.945, height * 0.735
    pts = [(kx, ky - 14), (kx + 16, ky - 2), (kx + 3, ky + 13), (kx - 13, ky + 2)]
    draw.polygon(pts, fill=(247, 250, 252, 225), outline=(146, 178, 196, 225))
    draw.line((kx, ky - 14, kx + 3, ky + 13), fill=(160, 188, 204, 210), width=1)
    draw.line((kx - 13, ky + 2, kx + 16, ky - 2), fill=(160, 188, 204, 210), width=1)
    for dy in (-2, 3, 8):
        draw.line(
            (kx - 10, ky + dy, kx - 40, ky + dy + 6),
            fill=(245, 249, 252, 175),
            width=2,
        )


def _draw_meadow_and_house(image, width, height):
    draw = ImageDraw.Draw(image)
    grass_top = int(height * 0.885)

    # Bụi cây xa dọc chân đồi.
    bushes = (
        (0.14, 0.892, 42, 18), (0.21, 0.890, 34, 16),
        (0.37, 0.894, 48, 18), (0.45, 0.892, 36, 15),
        (0.68, 0.890, 44, 20), (0.74, 0.888, 38, 18),
    )
    for bx, by, rx, ry in bushes:
        cx, cy = bx * width, by * height
        draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(92, 146, 68, 255))

    # Đồng cỏ chuyển sắc ở cạnh dưới.
    for y in range(grass_top, height):
        t = (y - grass_top) / max(1, height - grass_top)
        r = int(152 - 52 * t)
        g = int(198 - 44 * t)
        b = int(104 - 38 * t)
        draw.line((0, y, width, y), fill=(r, g, b, 255))

    # Bụi cỏ xanh đậm tạo chiều sâu ở hai bên.
    for cx, cy, rx, ry in (
        (0.05, 0.95, 52, 22), (0.12, 0.97, 40, 18),
        (0.55, 0.97, 46, 16), (0.98, 0.95, 48, 24),
    ):
        x, y = cx * width, cy * height
        draw.ellipse((x - rx, y - ry, x + rx, y + ry), fill=(72, 128, 52, 255))

    # Ngôi nhà mái ngói cổ truyền ở góc dưới bên phải.
    hx = width * 0.79
    hy = height * 0.815
    hw = width * 0.165
    hh = height * 0.165

    # Bóng nền nhà trên sân.
    draw.polygon(
        [(hx - 14, hy + hh), (hx + hw + 18, hy + hh),
         (hx + hw + 10, hy + hh + 12), (hx - 20, hy + hh + 12)],
        fill=(84, 120, 62, 170),
    )

    # Thân tường vàng kem.
    front_x = hx + hw * 0.44
    draw.rectangle(
        (hx + 6, hy + hh * 0.42, front_x, hy + hh),
        fill=(238, 227, 198, 255),
        outline=(118, 90, 58, 255),
        width=2,
    )
    draw.rectangle(
        (front_x, hy + hh * 0.36, hx + hw - 6, hy + hh),
        fill=(247, 239, 214, 255),
        outline=(118, 90, 58, 255),
        width=2,
    )

    # Cửa gỗ và cửa sổ tròn ở đầu hồi.
    door_w = hw * 0.14
    door_x = hx + hw * 0.17
    draw.rectangle(
        (door_x, hy + hh * 0.56, door_x + door_w, hy + hh),
        fill=(110, 65, 34, 255),
        outline=(68, 38, 18, 255),
        width=2,
    )
    win_cx, win_cy = front_x + hw * 0.25, hy + hh * 0.67
    win_r = max(11, int(hw * 0.08))
    draw.ellipse(
        (win_cx - win_r, win_cy - win_r, win_cx + win_r, win_cy + win_r),
        fill=(158, 72, 42, 255),
        outline=(84, 44, 22, 255),
        width=2,
    )
    draw.ellipse(
        (win_cx - win_r + 4, win_cy - win_r + 4, win_cx + win_r - 4, win_cy + win_r - 4),
        fill=(232, 216, 178, 255),
        outline=(110, 64, 34, 255),
        width=1,
    )
    draw.line((win_cx - win_r + 4, win_cy, win_cx + win_r - 4, win_cy),
              fill=(110, 64, 34, 255), width=2)
    draw.line((win_cx, win_cy - win_r + 4, win_cx, win_cy + win_r - 4),
              fill=(110, 64, 34, 255), width=2)

    # Mái ngói nâu cam dốc 2 mái.
    apex_x, apex_y = front_x + hw * 0.25, hy + hh * 0.02
    roof_side = [
        (hx - 8, hy + hh * 0.44),
        (hx + hw * 0.22, hy + hh * 0.06),
        (apex_x, apex_y),
        (front_x - 4, hy + hh * 0.44),
    ]
    draw.polygon(roof_side, fill=(146, 77, 38, 255), outline=(78, 38, 18, 255))
    roof_gable = [
        (front_x - 4, hy + hh * 0.44),
        (apex_x, apex_y),
        (hx + hw + 10, hy + hh * 0.42),
    ]
    draw.polygon(roof_gable, fill=(172, 95, 48, 255), outline=(78, 38, 18, 255))
    draw.line((hx + hw * 0.22, hy + hh * 0.06, apex_x, apex_y),
              fill=(96, 48, 22, 255), width=4)

    # Cành tre xanh phía phải ngôi nhà.
    for offset in (0.955, 0.975):
        bx = width * offset
        draw.line((bx, height, bx - 10, height * 0.56), fill=(68, 118, 52, 230), width=4)
        for ly in (0.62, 0.70, 0.78):
            px = bx - 10 * (1 - ly) / 0.44
            py = height * ly
            draw.line((px, py, px - 22, py - 10), fill=(76, 134, 58, 220), width=2)
            draw.line((px, py + 4, px + 18, py - 8), fill=(76, 134, 58, 220), width=2)


def render_landscape(width, height):
    """Tạo ảnh nền phong cảnh làng quê Việt Nam."""
    image = _vertical_gradient(width, height, SKY_TOP, SKY_BOTTOM)
    image = _draw_clouds(image, width, height)
    image = _draw_mountains(image, width, height)
    draw = ImageDraw.Draw(image)
    _draw_kite(draw, width, height)
    _draw_meadow_and_house(image, width, height)
    return image


def render_header_banner(width, height):
    """Vẽ thanh tiêu đề cuộn cong màu xanh xám và chữ CỜ CARO."""
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    bar_x0, bar_y0 = 20, 8
    bar_x1, bar_y1 = width - 20, height - 10
    s_draw.rounded_rectangle((bar_x0 + 2, bar_y0 + 4, bar_x1 + 2, bar_y1 + 4),
                             radius=16, fill=(28, 54, 76, 95))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=4))
    image = Image.alpha_composite(image, shadow)

    draw = ImageDraw.Draw(image)
    # Hai tai cuộn cong ở hai đầu thanh tiêu đề.
    for cx in (bar_x0, bar_x1):
        draw.ellipse((cx - 14, bar_y0 + 4, cx + 14, bar_y1 - 2),
                     fill=(92, 132, 162, 255), outline=(42, 74, 100, 255), width=2)
        draw.ellipse((cx - 7, bar_y0 + 11, cx + 7, bar_y1 - 9),
                     fill=(64, 98, 126, 255), outline=(42, 74, 100, 255), width=1)

    # Thân thanh ngang chuyển sắc xanh xám.
    draw.rounded_rectangle((bar_x0, bar_y0, bar_x1, bar_y1), radius=14,
                           fill=(96, 134, 164, 255), outline=(40, 72, 98, 255), width=2)
    draw.rounded_rectangle((bar_x0 + 3, bar_y0 + 3, bar_x1 - 3, bar_y0 + (bar_y1 - bar_y0) // 2),
                           radius=10, fill=(134, 169, 196, 180))
    draw.rounded_rectangle((bar_x0 + 6, bar_y0 + 5, bar_x1 - 6, bar_y1 - 5),
                           radius=11, outline=(196, 222, 240, 120), width=1)

    # Hai hạt nút vàng nhỏ trang trí dưới thanh.
    for dx in (bar_x0 + 18, bar_x1 - 18):
        draw.line((dx, bar_y1, dx, height - 2), fill=(54, 88, 114, 255), width=2)
        draw.ellipse((dx - 4, bar_y1 - 1, dx + 4, bar_y1 + 7),
                     fill=(242, 188, 66, 255), outline=(112, 76, 24, 255), width=1)

    # Chữ logo "CỜ CARO" màu vàng cam viền nâu xanh nổi bật.
    font = load_font(22, bold=True, serif=True)
    title = "CỜ CARO"
    tx, ty = bar_x0 + 16, bar_y0 + (bar_y1 - bar_y0) // 2
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1), (-1, 1), (1, -1)):
        draw.text((tx + ox, ty + oy), title, font=font, fill=(44, 68, 92, 255), anchor="lm")
    draw.text((tx, ty), title, font=font, fill=(255, 196, 48, 255), anchor="lm")
    return image


def render_button_face(width, height, kind="blue", state="normal"):
    """Vẽ nút bo tròn 3D theo phong cách xanh lam hoặc cam đất."""
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    palettes = {
        "blue": ((124, 162, 190), (74, 112, 142), (40, 68, 94), (255, 255, 255)),
        "orange": ((222, 122, 64), (176, 76, 30), (112, 46, 16), (255, 248, 232)),
    }
    top_c, bot_c, border_c, _ = palettes[kind]
    if state == "hover":
        top_c = tuple(min(255, c + 18) for c in top_c)
        bot_c = tuple(min(255, c + 14) for c in bot_c)
    elif state == "disabled":
        top_c = (158, 174, 186)
        bot_c = (132, 148, 160)
        border_c = (98, 114, 128)

    draw.rounded_rectangle((1, 2, width - 2, height - 1), radius=10,
                           fill=(22, 42, 60, 75))
    draw.rounded_rectangle((1, 1, width - 2, height - 3), radius=10,
                           fill=(*bot_c, 255), outline=(*border_c, 255), width=2)
    draw.rounded_rectangle((3, 3, width - 4, height // 2 + 1), radius=8,
                           fill=(*top_c, 235))
    draw.rounded_rectangle((3, 2, width - 4, height - 5), radius=8,
                           outline=(255, 255, 255, 85), width=1)
    return image


def render_board_paper(board_size, cell, margin_left, margin_top, width, height):
    """Vẽ tập giấy vở kẻ ô ly xanh nhạt kèm bóng đổ và tọa độ A-I, 1-9."""
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    pad = 8
    sx0, sy0 = pad + 6, pad
    sx1, sy1 = width - pad, height - pad - 6

    # Bóng đổ mềm của tập vở.
    shadow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    s_draw.rectangle((sx0 - 4, sy0 + 6, sx1 + 4, sy1 + 8), fill=(36, 62, 82, 95))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=6))
    image = Image.alpha_composite(image, shadow)

    draw = ImageDraw.Draw(image)
    # Các trang vở xếp lớp ở mép trái và mép dưới.
    for offset in (6, 3):
        draw.rectangle(
            (sx0 - offset, sy0 + offset, sx1 - offset, sy1 + offset),
            fill=(226, 238, 245, 255),
            outline=(152, 180, 198, 255),
            width=1,
        )

    # Mặt giấy chính.
    draw.rectangle((sx0, sy0, sx1, sy1), fill=(*PAPER_BASE, 255),
                   outline=(132, 168, 190, 255), width=2)

    # Kẻ lưới ô ly toàn trang giấy ăn khớp với tọa độ bàn cờ 9x9.
    step = cell
    x = margin_left % step
    while x < sx1:
        if x > sx0:
            draw.line((x, sy0 + 2, x, sy1 - 2), fill=(*GRID_LINE, 180), width=1)
        x += step
    y = margin_top % step
    while y < sy1:
        if y > sy0:
            draw.line((sx0 + 2, y, sx1 - 2, y), fill=(*GRID_LINE, 180), width=1)
        y += step

    # Khung và lưới bàn cờ 9x9 rõ nét hơn.
    span = board_size * cell
    bx0, by0 = margin_left, margin_top
    bx1, by1 = bx0 + span, by0 + span
    for i in range(board_size + 1):
        px = bx0 + i * cell
        py = by0 + i * cell
        draw.line((bx0, py, bx1, py), fill=(*BOARD_LINE, 255), width=1)
        draw.line((px, by0, px, by1), fill=(*BOARD_LINE, 255), width=1)
    draw.rectangle((bx0, by0, bx1, by1), outline=(*BOARD_BORDER, 255), width=2)

    # Nhãn cột A-I và hàng 1-9 ở lề ô vở.
    coord_font = load_font(13, bold=True)
    for idx, ch in enumerate("ABCDEFGHI"):
        cx = bx0 + (idx + 0.5) * cell
        cy = by0 + (idx + 0.5) * cell
        draw.text((cx, by0 - 15), ch, font=coord_font, fill=(64, 108, 136, 255), anchor="mm")
        draw.text((bx0 - 16, cy), str(idx + 1), font=coord_font,
                  fill=(64, 108, 136, 255), anchor="mm")
    return image


def render_bamboo_counter(width, height, move_count):
    """Vẽ ống tre đựng nước đi và hũ mực tròn hiển thị số nước đã đánh."""
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    cx = width // 2

    # Thân ống tre đứng.
    draw.rounded_rectangle((cx - 11, 14, cx + 11, height - 48), radius=6,
                           fill=(114, 158, 72, 255), outline=(66, 98, 40, 255), width=2)
    draw.rectangle((cx - 5, 22, cx + 5, height - 58), fill=(198, 226, 236, 255),
                   outline=(72, 110, 126, 255), width=1)
    # Hai đốt tre và lá tre nhỏ ở đỉnh.
    draw.line((cx - 12, 18, cx + 12, 18), fill=(66, 98, 40, 255), width=3)
    draw.line((cx - 12, height - 52, cx + 12, height - 52), fill=(66, 98, 40, 255), width=3)
    draw.polygon([(cx - 10, 20), (cx - 24, 10), (cx - 16, 24)], fill=(96, 154, 58, 255))
    draw.polygon([(cx - 10, 26), (cx - 22, 32), (cx - 12, 34)], fill=(86, 140, 50, 255))

    # Hũ mực tròn ở đáy hiển thị số nước đi.
    pot_y = height - 26
    draw.ellipse((cx - 20, pot_y - 20, cx + 20, pot_y + 20),
                 fill=(136, 92, 56, 255), outline=(76, 48, 26, 255), width=2)
    draw.ellipse((cx - 15, pot_y - 16, cx + 15, pot_y + 14),
                 fill=(164, 114, 72, 255))
    font = load_font(16, bold=True, serif=True)
    draw.text((cx, pot_y), str(move_count), font=font,
              fill=(255, 232, 178, 255), anchor="mm")
    return image


def render_score_banner(width, height):
    """Vẽ lá cờ Tỷ số treo thanh trúc phong cách xanh dương - vàng - cam."""
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    s_draw.rounded_rectangle((22, 22, width - 16, height - 10), radius=12, fill=(24, 48, 72, 85))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=5))
    image = Image.alpha_composite(image, shadow)

    draw = ImageDraw.Draw(image)
    # Thanh trúc ngang trên cùng.
    draw.rounded_rectangle((8, 10, width - 8, 22), radius=5,
                           fill=(116, 162, 66, 255), outline=(62, 96, 32, 255), width=2)
    for node_x in (width * 0.25, width * 0.55, width * 0.82):
        draw.line((node_x, 9, node_x, 23), fill=(62, 96, 32, 255), width=2)

    # Thân cờ xanh dương viền lượn sóng.
    fx0, fy0, fx1, fy1 = 22, 22, width - 22, height - 14
    poly = [(fx0, fy0), (fx1, fy0)]
    steps = 7
    for i in range(steps):
        y_mid = fy0 + (i + 0.5) * (fy1 - fy0) / steps
        y_end = fy0 + (i + 1) * (fy1 - fy0) / steps
        poly.append((fx1 + (7 if i % 2 == 0 else -2), y_mid))
        poly.append((fx1, y_end))
    poly.append((fx0, fy1))
    for i in range(steps - 1, -1, -1):
        y_mid = fy0 + (i + 0.5) * (fy1 - fy0) / steps
        y_top = fy0 + i * (fy1 - fy0) / steps
        poly.append((fx0 - (7 if i % 2 == 0 else -2), y_mid))
        poly.append((fx0, y_top))
    draw.polygon(poly, fill=(24, 114, 198, 255), outline=(16, 76, 138, 255))

    # Khung giấy trắng viền vàng bên trong lá cờ.
    ix0, iy0, ix1, iy1 = fx0 + 14, fy0 + 10, fx1 - 14, fy1 - 12
    draw.rounded_rectangle((ix0, iy0, ix1, iy1), radius=6,
                           fill=(252, 250, 244, 255), outline=(230, 168, 42, 255), width=3)

    # Tiêu đề "Tỷ số" ở trên giữa khung.
    title_font = load_font(18, bold=True, serif=True)
    draw.text(((ix0 + ix1) // 2, iy0 + 17), "Tỷ số", font=title_font,
              fill=(54, 34, 16, 255), anchor="mm")

    # Dây treo từ thanh trúc xuống khung cờ.
    for sx in (fx0 + 28, fx1 - 28):
        draw.line((sx, 14, sx, fy0 + 6), fill=(198, 152, 62, 255), width=3)
    return image


def render_panel_bubble(width, height):
    """Vẽ khung hộp thoại kính mờ bán trong suốt viền xanh lam."""
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    bx0, by0, bx1, by1 = 8, 12, width - 8, height - 8
    draw.rounded_rectangle((bx0, by0, bx1, by1), radius=14,
                           fill=(212, 232, 244, 224), outline=(78, 126, 162, 245), width=2)
    draw.rounded_rectangle((bx0 + 3, by0 + 3, bx1 - 3, by1 - 3), radius=12,
                           outline=(255, 255, 255, 135), width=1)
    # Đuôi hộp thoại nhỏ chỉ lên phía lá cờ.
    draw.polygon([(bx0 + 36, by0 + 1), (bx0 + 48, 2), (bx0 + 62, by0 + 1)],
                 fill=(212, 232, 244, 224))
    draw.line((bx0 + 36, by0, bx0 + 48, 2), fill=(78, 126, 162, 245), width=2)
    draw.line((bx0 + 48, 2, bx0 + 62, by0), fill=(78, 126, 162, 245), width=2)
    return image


def render_scroll_banner(width, height, title, subtitle=""):
    """Vẽ cuộn giấy cổ hai đầu trục tre hiển thị kết quả ván cờ."""
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    s_draw.rounded_rectangle((18, 10, width - 14, height - 6), radius=8, fill=(32, 48, 56, 95))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=4))
    image = Image.alpha_composite(image, shadow)

    draw = ImageDraw.Draw(image)
    px0, py0, px1, py1 = 22, 8, width - 22, height - 10
    draw.rectangle((px0, py0, px1, py1), fill=(246, 224, 174, 248),
                   outline=(134, 92, 42, 255), width=2)
    draw.rectangle((px0 + 6, py0 + 5, px1 - 6, py1 - 5),
                   outline=(206, 168, 104, 200), width=1)

    # Hai trục tre cuộn giấy ở hai đầu.
    for rx in (px0 - 6, px1 - 4):
        draw.rounded_rectangle((rx, py0 - 4, rx + 10, py1 + 4), radius=4,
                               fill=(176, 152, 74, 255), outline=(88, 66, 26, 255), width=2)
        draw.ellipse((rx + 1, py0 - 6, rx + 9, py0 + 2), fill=(88, 128, 54, 255))
        draw.ellipse((rx + 1, py1 - 2, rx + 9, py1 + 6), fill=(88, 128, 54, 255))

    title_font = load_font(22, bold=True, serif=True)
    cx = (px0 + px1) // 2
    if subtitle:
        sub_font = load_font(12, bold=True)
        draw.text((cx, py0 + (py1 - py0) * 0.36), title, font=title_font,
                  fill=(206, 64, 26, 255), anchor="mm")
        draw.text((cx, py0 + (py1 - py0) * 0.72), subtitle, font=sub_font,
                  fill=(74, 52, 28, 255), anchor="mm")
    else:
        draw.text((cx, (py0 + py1) // 2), title, font=title_font,
                  fill=(206, 64, 26, 255), anchor="mm")
    return image
