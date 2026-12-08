import json
import math
import os
import random
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

INPUT_IMAGE = r"C:/Users/Vishwa.V/.gemini/antigravity/brain/8b6cb4fd-b398-4a8a-addb-be5add69b3b5/.user_uploaded/media_1796747838762_b22b26f6.jpg"
OUT_DIR = r"C:/Users/Vishwa.V/.gemini/antigravity/scratch/drone-show-illusion"
ARTIFACT_DIR = r"C:/Users/Vishwa.V/.gemini/antigravity/brain/8b6cb4fd-b398-4a8a-addb-be5add69b3b5"

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(ARTIFACT_DIR, exist_ok=True)


def sample_drones(img_path: str, cols: int = 115):
    """Sample high-clarity LED drone points with sharpening and crisp contrast."""
    img = Image.open(img_path).convert("RGB")
    w, h = img.size

    # Sharpen and enhance local clarity before sampling
    img = img.filter(ImageFilter.UnsharpMask(radius=2.2, percent=170, threshold=2))
    img = ImageEnhance.Sharpness(img).enhance(1.6)
    img = ImageEnhance.Contrast(img).enhance(1.32)
    img = ImageEnhance.Color(img).enhance(1.25)
    img = ImageEnhance.Brightness(img).enhance(1.06)

    rows = int(cols * (h / w) * 0.94)
    small = img.resize((cols, rows), Image.Resampling.LANCZOS)
    edges = small.convert("L").filter(ImageFilter.FIND_EDGES)
    pixels = small.load()
    epixels = edges.load()

    drones = []
    for y in range(rows):
        for x in range(cols):
            r, g, b = pixels[x, y]
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            edge = epixels[x, y] / 255.0

            # Gentle elliptical vignette centered higher (cy=0.40) so face & hair stay 100% bright
            dx = (x / cols - 0.50) / 0.52
            dy = (y / rows - 0.40) / 0.62
            dist = math.sqrt(dx * dx + dy * dy)
            vignette = max(0.0, min(1.0, 1.32 - dist * 0.72))

            if vignette < 0.20:
                continue

            effective_lum = max(lum, edge * 0.8) * vignette
            if effective_lum < 0.08:
                continue

            # Preserve crisp tonal detail on dark hair/pants using subtle cool-blue/silver edge drones
            if lum < 0.11 and edge > 0.12:
                nr, ng, nb = 110, 155, 235
            else:
                # Preserve natural dynamic range so facial features, stripes, and pockets stay distinct
                nr = min(255, int(r * (0.65 + 0.48 * vignette)))
                ng = min(255, int(g * (0.65 + 0.48 * vignette)))
                nb = min(255, int(b * (0.65 + 0.48 * vignette)))

            # Slight stagger on odd rows for a clean hexagonal drone grid
            ox = 0.25 if (y % 2 == 1) else -0.25
            drones.append({
                "nx": (x + 0.5 + ox) / cols,
                "ny": (y + 0.5) / rows,
                "r": nr,
                "g": ng,
                "b": nb,
                "lum": round(lum, 3),
            })
    return drones, w, h


def render_static_png(drones, src_w, src_h, out_path):
    """Render a razor-sharp, high-clarity night-sky drone show PNG."""
    W, H = 1800, 2400
    random.seed(42)

    # 1. Night sky gradient
    bg = Image.new("RGB", (W, H), (4, 8, 20))
    draw = ImageDraw.Draw(bg)
    for y in range(H):
        t = y / H
        if t < 0.78:
            # Sky: deep space blue to horizon navy-purple
            k = t / 0.78
            r = int(4 + 14 * (k ** 1.6))
            g = int(7 + 20 * (k ** 1.5))
            b = int(20 + 38 * (k ** 1.3))
        else:
            # Water below horizon
            k = (t - 0.78) / 0.22
            r = int(12 - 7 * k)
            g = int(18 - 10 * k)
            b = int(40 - 20 * k)
        draw.line([(0, y), (W, y)], fill=(r, g, b))

    # 2. Stars in the sky
    for _ in range(220):
        sx = random.randint(0, W - 1)
        sy = random.randint(0, int(H * 0.72))
        sb = random.randint(90, 210)
        sr = 1 if random.random() < 0.85 else 2
        draw.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(sb, sb, min(255, sb + 25)))

    # 3. Compute drone formation bounding box in the upper sky
    form_h = int(H * 0.66)
    form_w = int(form_h * (src_w / src_h))
    if form_w > W * 0.84:
        form_w = int(W * 0.84)
        form_h = int(form_w * (src_h / src_w))
    ox = (W - form_w) // 2
    oy = int(H * 0.06)

    # 4. Glow layers (soft bloom + crisp LED core)
    glow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow_layer)

    core_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cdraw = ImageDraw.Draw(core_layer)

    for d in drones:
        # Very minimal jitter so facial features & details stay razor-sharp
        px = ox + d["nx"] * form_w + random.uniform(-0.4, 0.4)
        py = oy + d["ny"] * form_h + random.uniform(-0.4, 0.4)
        r, g, b = d["r"], d["g"], d["b"]

        # Tight, controlled outer halo (no muddy washout)
        hr = 3.2
        gdraw.ellipse([px - hr, py - hr, px + hr, py + hr], fill=(r, g, b, 75))

        # Crisp LED dot
        cr = 2.0
        cdraw.ellipse([px - cr, py - cr, px + cr, py + cr], fill=(r, g, b, 255))
        # Subtle bright center
        wr = 0.75
        cdraw.ellipse(
            [px - wr, py - wr, px + wr, py + wr],
            fill=(min(255, r + 45), min(255, g + 45), min(255, b + 45), 255),
        )

    glow_blurred = glow_layer.filter(ImageFilter.GaussianBlur(radius=2.6))
    glow_tight = core_layer.filter(ImageFilter.GaussianBlur(radius=0.8))

    # 5. Water reflection (flipped & faded below horizon y=0.78*H)
    horizon_y = int(H * 0.78)
    refl_src = Image.alpha_composite(glow_blurred, core_layer).crop((0, oy, W, horizon_y))
    refl_flipped = refl_src.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    refl_h = H - horizon_y
    refl_resized = refl_flipped.resize((W, refl_h), Image.Resampling.BILINEAR)
    refl_resized = refl_resized.filter(ImageFilter.GaussianBlur(radius=4.0))
    # Fade reflection alpha
    r_ch, g_ch, b_ch, a_ch = refl_resized.split()
    a_ch = a_ch.point(lambda p: int(p * 0.28))
    refl_resized = Image.merge("RGBA", (r_ch, g_ch, b_ch, a_ch))

    # Composite everything
    canvas = bg.convert("RGBA")
    canvas = Image.alpha_composite(canvas, glow_blurred)
    canvas = Image.alpha_composite(canvas, glow_tight)
    canvas = Image.alpha_composite(canvas, core_layer)
    canvas.paste(refl_resized, (0, horizon_y), refl_resized)

    # 6. Distant city skyline & festival crowd silhouette along horizon
    sdraw = ImageDraw.Draw(canvas)
    x = 0
    while x < W:
        bw = random.randint(18, 52)
        bh = random.randint(12, 46)
        sdraw.rectangle([x, horizon_y - bh, x + bw, horizon_y + 2], fill=(6, 9, 18, 255))
        # Tiny lit building windows
        if bh > 22 and random.random() < 0.6:
            for wy in range(horizon_y - bh + 5, horizon_y - 4, 7):
                for wx in range(x + 4, x + bw - 4, 6):
                    if random.random() < 0.25:
                        sdraw.point((wx, wy), fill=(255, 220, 140, 180))
        x += bw - 2

    # Horizon shore line
    sdraw.line([(0, horizon_y), (W, horizon_y)], fill=(15, 22, 42, 220), width=2)

    canvas.convert("RGB").save(out_path, quality=95)


def write_interactive_html(drones, src_w, src_h, out_path):
    """Create a standalone animated HTML5 Canvas drone show illusion."""
    drones_json = json.dumps(drones, separators=(",", ":"))
    aspect = round(src_w / src_h, 4)
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Look Up</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      background: #030612;
      color: #e8eefc;
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      overflow: hidden;
      height: 100vh;
      display: flex;
      flex-direction: column;
    }}
    canvas {{
      display: block;
      width: 100%;
      height: 100%;
    }}
    .hud {{
      position: fixed;
      bottom: 20px;
      left: 50%;
      transform: translateX(-50%);
      display: flex;
      gap: 10px;
      align-items: center;
      padding: 10px 16px;
      background: rgba(8, 13, 30, 0.72);
      backdrop-filter: blur(12px);
      border: 1px solid rgba(130, 170, 255, 0.22);
      border-radius: 999px;
      z-index: 10;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5);
    }}
    button, label.btn {{
      background: rgba(66, 133, 244, 0.22);
      color: #e8eefc;
      border: 1px solid rgba(130, 170, 255, 0.35);
      padding: 7px 14px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 500;
      cursor: pointer;
      transition: background 0.18s, transform 0.12s;
      white-space: nowrap;
    }}
    button:hover, label.btn:hover {{
      background: rgba(66, 133, 244, 0.42);
      transform: translateY(-1px);
    }}
    input[type="file"] {{ display: none; }}
    .badge {{
      font-size: 12px;
      color: #9cb3e6;
      padding: 0 6px;
      white-space: nowrap;
    }}
  </style>
</head>
<body>
  <canvas id="sky"></canvas>
  <div class="hud">
    <span class="badge" id="countBadge">{len(drones)} Drones</span>
    <button id="replayBtn">Replay Launch</button>
    <button id="scatterBtn">Scatter / Reform</button>
    <label class="btn" for="photoInput">Try Another Photo</label>
    <input id="photoInput" type="file" accept="image/*" />
    <button id="saveBtn">Save PNG</button>
  </div>

  <script>
    const RAW_DRONES = {drones_json};
    let aspect = {aspect};

    const canvas = document.getElementById("sky");
    const ctx = canvas.getContext("2d");
    const countBadge = document.getElementById("countBadge");

    let W = 0, H = 0, dpr = Math.min(window.devicePixelRatio || 1, 2);
    let stars = [];
    let skyline = [];
    let drones = [];
    let textDrones = [];
    let mode = "forming"; // forming | scattered
    let startTime = performance.now();
    let scatterTimer = null;

    function sampleTextDrones() {{
      const tw = 760;
      const th = 72;
      const off = document.createElement("canvas");
      off.width = tw;
      off.height = th;
      const octx = off.getContext("2d");
      octx.font = "600 34px system-ui, -apple-system, Segoe UI, sans-serif";
      if ("letterSpacing" in octx) octx.letterSpacing = "2.5px";
      octx.textBaseline = "middle";

      const textPart = "If you like my creator, pls DM me ";
      const heartPart = "♥";
      const totalW = octx.measureText(textPart + heartPart).width;
      const textW = octx.measureText(textPart).width;
      const startX = (tw - totalW) / 2;

      octx.textAlign = "left";
      octx.fillStyle = "#e8f2ff";
      octx.fillText(textPart, startX, th / 2);

      octx.fillStyle = "#ff4d79";
      octx.fillText(heartPart, startX + textW, th / 2);

      const data = octx.getImageData(0, 0, tw, th).data;
      const pts = [];
      for (let y = 0; y < th; y += 3) {{
        for (let x = 0; x < tw; x += 3) {{
          const idx = (y * tw + x) * 4;
          const a = data[idx + 3];
          if (a < 145) continue;
          pts.push({{
            nx: x / tw,
            ny: y / th,
            r: data[idx],
            g: data[idx + 1],
            b: data[idx + 2],
            isText: true
          }});
        }}
      }}
      return pts;
    }}

    function resize() {{
      W = window.innerWidth;
      H = window.innerHeight;
      canvas.width = W * dpr;
      canvas.height = H * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      initEnvironment();
      updateTargets();
    }}

    function initEnvironment() {{
      stars = Array.from({{ length: 180 }}, () => ({{
        x: Math.random() * W,
        y: Math.random() * H * 0.74,
        r: Math.random() < 0.85 ? 1 : 1.7,
        phase: Math.random() * Math.PI * 2,
        speed: 0.5 + Math.random() * 1.5
      }}));

      skyline = [];
      let x = 0;
      while (x < W) {{
        const bw = 16 + Math.random() * 38;
        const bh = 10 + Math.random() * 36;
        skyline.push({{ x, bw, bh }});
        x += bw - 2;
      }}
    }}

    function buildDrones(rawList) {{
      const horizonY = H * 0.8;
      const textPts = sampleTextDrones();
      textDrones = textPts.map((d) => ({{
        nx: d.nx,
        ny: d.ny,
        r: d.r,
        g: d.g,
        b: d.b,
        isText: true,
        x: W * (0.2 + Math.random() * 0.6),
        y: horizonY + 10 + Math.random() * 30,
        vx: 0,
        vy: 0,
        tx: 0,
        ty: 0,
        phase: Math.random() * Math.PI * 2,
        delay: 0.25 + Math.random() * 0.35,
        twinkle: 0.8 + Math.random() * 0.5
      }}));

      drones = rawList.map((d) => ({{
        nx: d.nx,
        ny: d.ny,
        r: d.r,
        g: d.g,
        b: d.b,
        isText: false,
        x: W * (0.2 + Math.random() * 0.6),
        y: horizonY + 10 + Math.random() * 30,
        vx: 0,
        vy: 0,
        tx: 0,
        ty: 0,
        phase: Math.random() * Math.PI * 2,
        delay: (1 - d.ny) * 1.2 + Math.random() * 0.6,
        twinkle: 0.7 + Math.random() * 0.6
      }}));
      countBadge.textContent = `${{drones.length + textDrones.length}} Drones`;
      updateTargets();
    }}

    function updateTargets() {{
      const maxH = H * 0.61;
      const maxW = W * 0.84;
      let fh = maxH;
      let fw = fh * aspect;
      if (fw > maxW) {{
        fw = maxW;
        fh = fw / aspect;
      }}
      const ox = (W - fw) / 2;
      const oy = H * 0.05;

      for (const d of drones) {{
        d.tx = ox + d.nx * fw;
        d.ty = oy + d.ny * fh;
      }}

      const textW = Math.min(W * 0.92, 620);
      const textH = textW * (72 / 760);
      const tox = (W - textW) / 2;
      const toy = oy + fh + Math.max(12, (H * 0.78 - (oy + fh) - textH) * 0.45);
      for (const d of textDrones) {{
        d.tx = tox + d.nx * textW;
        d.ty = toy + d.ny * textH;
      }}
    }}

    function launch() {{
      if (scatterTimer) {{ clearTimeout(scatterTimer); scatterTimer = null; }}
      mode = "forming";
      startTime = performance.now();
      const horizonY = H * 0.8;
      for (const d of [...drones, ...textDrones]) {{
        d.x = W * (0.15 + Math.random() * 0.7);
        d.y = horizonY + Math.random() * 25;
        d.vx = (Math.random() - 0.5) * 2;
        d.vy = -Math.random() * 2;
      }}
    }}

    function toggleScatter() {{
      if (scatterTimer) {{ clearTimeout(scatterTimer); scatterTimer = null; }}
      if (mode === "forming") {{
        mode = "scattered";
        for (const d of [...drones, ...textDrones]) {{
          d.tx = W * (0.08 + Math.random() * 0.84);
          d.ty = H * (0.06 + Math.random() * 0.65);
        }}
        scatterTimer = setTimeout(() => {{
          if (mode === "scattered") {{
            mode = "forming";
            updateTargets();
          }}
          scatterTimer = null;
        }}, 2000);
      }} else {{
        mode = "forming";
        updateTargets();
      }}
    }}

    function drawFrame(now) {{
      const elapsed = (now - startTime) / 1000;
      const horizonY = H * 0.8;

      // Sky & water gradient
      const grad = ctx.createLinearGradient(0, 0, 0, H);
      grad.addColorStop(0, "#030612");
      grad.addColorStop(0.76, "#0d1633");
      grad.addColorStop(0.8, "#101a38");
      grad.addColorStop(1, "#040814");
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, W, H);

      // Stars
      for (const s of stars) {{
        const a = 0.35 + 0.45 * Math.sin(elapsed * s.speed + s.phase);
        ctx.fillStyle = `rgba(210, 225, 255, ${{a.toFixed(2)}})`;
        ctx.fillRect(s.x, s.y, s.r, s.r);
      }}

      // Draw drones with crisp, non-blown-out LEDs
      for (const d of [...drones, ...textDrones]) {{
        if (elapsed < d.delay && mode === "forming") continue;

        // Subtle synchronized breeze wave so facial features never scramble
        const hoverX = Math.sin(elapsed * 1.1 + d.ny * 5.0) * 0.35;
        const hoverY = Math.cos(elapsed * 1.3 + d.nx * 5.0) * 0.35;
        const dx = d.tx + hoverX - d.x;
        const dy = d.ty + hoverY - d.y;

        const spring = d.isText ? 0.12 : 0.06;
        const damp = d.isText ? 0.74 : 0.80;
        d.vx = (d.vx + dx * spring) * damp;
        d.vy = (d.vy + dy * spring) * damp;
        d.x += d.vx;
        d.y += d.vy;

        const pulse = 0.90 + 0.10 * Math.sin(elapsed * 2.5 * d.twinkle + d.phase);
        const col = `rgba(${{d.r}}, ${{d.g}}, ${{d.b}},`;

        // Subtle tight halo (no additive whiteout)
        ctx.fillStyle = `${{col}} ${{(0.12 * pulse).toFixed(3)}})`;
        ctx.beginPath();
        ctx.arc(d.x, d.y, 2.2, 0, Math.PI * 2);
        ctx.fill();

        // Crisp core LED
        ctx.fillStyle = `${{col}} ${{(0.96 * pulse).toFixed(3)}})`;
        ctx.beginPath();
        ctx.arc(d.x, d.y, 1.15, 0, Math.PI * 2);
        ctx.fill();

        // Faint water reflection
        if (d.y < horizonY) {{
          const ry = horizonY + (horizonY - d.y) * 0.25;
          if (ry < H) {{
            ctx.fillStyle = `${{col}} ${{(0.06 * pulse).toFixed(3)}})`;
            ctx.fillRect(d.x - 1, ry, 2, 1.5);
          }}
        }}
      }}

      // City skyline silhouette
      ctx.fillStyle = "#050812";
      for (const b of skyline) {{
        ctx.fillRect(b.x, horizonY - b.bh, b.bw, b.bh + 2);
      }}
      ctx.fillStyle = "rgba(18, 28, 56, 0.7)";
      ctx.fillRect(0, horizonY, W, 2);

      requestAnimationFrame(drawFrame);
    }}

    // Allow user to upload any photo right in the browser
    document.getElementById("photoInput").addEventListener("change", (e) => {{
      const file = e.target.files?.[0];
      if (!file) return;
      const img = new Image();
      img.onload = () => {{
        aspect = img.width / img.height;
        const cols = 58;
        const rows = Math.round(cols * (img.height / img.width) * 0.92);
        const off = document.createElement("canvas");
        off.width = cols;
        off.height = rows;
        const octx = off.getContext("2d");
        octx.filter = "contrast(125%) saturate(135%) brightness(108%)";
        octx.drawImage(img, 0, 0, cols, rows);
        const data = octx.getImageData(0, 0, cols, rows).data;
        const next = [];
        for (let y = 0; y < rows; y++) {{
          for (let x = 0; x < cols; x++) {{
            const idx = (y * cols + x) * 4;
            const r = data[idx], g = data[idx + 1], b = data[idx + 2];
            const lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
            if (lum < 0.08) continue;
            const maxC = Math.max(r, g, b, 1);
            const boost = Math.min(255 / maxC, 1.45);
            const ox = y % 2 === 1 ? 0.28 : -0.28;
            next.push({{
              nx: (x + 0.5 + ox) / cols,
              ny: (y + 0.5) / rows,
              r: Math.min(255, Math.round(r * boost)),
              g: Math.min(255, Math.round(g * boost)),
              b: Math.min(255, Math.round(b * boost)),
            }});
          }}
        }}
        buildDrones(next);
        launch();
      }};
      img.src = URL.createObjectURL(file);
    }});

    document.getElementById("replayBtn").addEventListener("click", launch);
    document.getElementById("scatterBtn").addEventListener("click", toggleScatter);
    document.getElementById("saveBtn").addEventListener("click", () => {{
      const a = document.createElement("a");
      a.download = "drone-show-illusion.png";
      a.href = canvas.toDataURL("image/png");
      a.click();
    }});

    window.addEventListener("resize", resize);
    resize();
    buildDrones(RAW_DRONES);
    requestAnimationFrame(drawFrame);
  </script>
</body>
</html>
"""
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)


def main():
    drones_hd, src_w, src_h = sample_drones(INPUT_IMAGE, cols=115)
    drones_web, _, _ = sample_drones(INPUT_IMAGE, cols=110)
    png_out = os.path.join(OUT_DIR, "drone_show_illusion.png")
    artifact_png = os.path.join(ARTIFACT_DIR, "drone_show_illusion.png")
    html_out = os.path.join(OUT_DIR, "drone_show.html")
    index_out = os.path.join(OUT_DIR, "index.html")

    render_static_png(drones_hd, src_w, src_h, png_out)
    render_static_png(drones_hd, src_w, src_h, artifact_png)
    write_interactive_html(drones_web, src_w, src_h, html_out)
    write_interactive_html(drones_web, src_w, src_h, index_out)
    print(f"Generated {len(drones_hd)} HD drones -> {png_out} and {len(drones_web)} web drones -> {index_out}")


if __name__ == "__main__":
    main()
