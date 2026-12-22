// Original procedural illustration. Recreate with node tools/landscape.mjs.
import { chromium } from "@playwright/test";
import { writeFileSync, mkdirSync } from "node:fs";
const browser = await chromium.launch({
  channel: process.env.BROWSER_CHANNEL || "chrome",
});
const page = await browser.newPage();
mkdirSync("public", { recursive: true });
for (const night of [false, true]) {
  const encoded = await page.evaluate((night) => {
    const c = document.createElement("canvas");
    c.width = 3000;
    c.height = 1540;
    const g = c.getContext("2d", { willReadFrequently: true });
    g.scale(2, 2);
    let seed = 27;
    const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const pick = (a, b) => (night ? b : a);
    const gradient = (a, b, colors) => {
      const gr = g.createLinearGradient(0, a, 0, b);
      colors.forEach((color, i) =>
        gr.addColorStop(i / (colors.length - 1), color),
      );
      return gr;
    };
    g.fillStyle = gradient(
      0,
      570,
      pick(
        ["#edf6f3", "#f6f8ed", "#fff2d9", "#ffdfa6"],
        ["#0e2024", "#16313c", "#254958", "#567576"],
      ),
    );
    g.fillRect(0, 0, 1500, 780);
    const glow = g.createRadialGradient(1228, 328, 30, 1228, 328, 315);
    glow.addColorStop(0, pick("#ffdf977a", "#a7eded28"));
    glow.addColorStop(1, "#ffdf9700");
    g.fillStyle = glow;
    g.fillRect(0, 0, 1500, 760);
    g.fillStyle = pick("#ffce7b", "#f2f6db");
    g.beginPath();
    g.arc(1228, 327, 62, 0, Math.PI * 2);
    g.fill();
    if (night) {
      for (let i = 0; i < 165; i++) {
        g.globalAlpha = random() * 0.7;
        g.fillRect(random() * 1500, random() * 350, 1.4, 1.4);
      }
      g.globalAlpha = 1;
    }
    function pine(x, y, h) {
      const w = h * (0.13 + 0.07 * random());
      g.fillRect(x - h * 0.012, y - h, h * 0.022, h);
      for (let sign of [-1, 1]) {
        g.beginPath();
        g.moveTo(x, y - h);
        for (let i = 1; i <= 30; i++) {
          const p = i / 33,
            dx = sign * w * p;
          g.lineTo(x + dx * (0.55 + random() * 0.58), y - h + p * h);
          g.lineTo(
            x + dx * (0.13 + random() * 0.4),
            y - h + (p - random() * 0.076) * h,
          );
        }
        g.lineTo(x, y - h * 0.16);
        g.fill();
      }
    }
    function ridge(heights, color, end, rough, trees) {
      let line = [];
      function mid(x, a, z, b, r) {
        if (z - x <= 1) {
          line[x] = a;
          return;
        }
        const k = Math.floor((x + z) / 2),
          v = (a + b) / 2 + (random() - 0.5) * r;
        mid(x, a, k, v, r * 0.56);
        mid(k, v, z, b, r * 0.56);
      }
      heights
        .slice(1)
        .forEach((v, i) => mid(i * 100, heights[i], (i + 1) * 100, v, rough));
      g.fillStyle = gradient(Math.min(...heights), Math.max(...heights) + 80, [
        color,
        end,
      ]);
      g.beginPath();
      g.moveTo(0, 800);
      line.forEach((y, x) => g.lineTo(x, y));
      g.lineTo(1500, 800);
      g.fill();
      if (trees)
        for (let x = 0; x < 1500; x += 0.5 + (random() * trees) / 8) {
          const h = trees * (0.15 + random() ** 2);
          pine(x, line[Math.floor(x)] + h * 0.12, h);
        }
    }
    const cols = pick(
      [
        "#efd6a7",
        "#fff1ce",
        "#c6ccac",
        "#fff0c5",
        "#9ebca4",
        "#e7e3b5",
        "#77a996",
        "#c9d9aa",
        "#498e82",
        "#9fbfa0",
        "#236d67",
        "#579180",
        "#115552",
        "#277269",
        "#093f3f",
        "#124e4b",
      ],
      [
        "#647879",
        "#759194",
        "#506a71",
        "#78908c",
        "#3a606c",
        "#658380",
        "#315463",
        "#557274",
        "#214450",
        "#425d64",
        "#163440",
        "#304954",
        "#0c2630",
        "#223b45",
        "#081e25",
        "#102831",
      ],
    );
    const layer = (i, h, r, t) => ridge(h, cols[i * 2], cols[i * 2 + 1], r, t);
    layer(
      0,
      [
        293, 332, 312, 364, 363, 431, 465, 471, 464, 435, 402, 377, 357, 299,
        317, 269,
      ],
      42,
      0,
    );
    layer(
      1,
      [
        318, 354, 377, 346, 403, 410, 458, 471, 457, 464, 426, 405, 369, 362,
        314, 323,
      ],
      36,
      0,
    );
    layer(
      2,
      [
        323, 364, 387, 428, 414, 450, 482, 490, 481, 465, 468, 442, 397, 410,
        355, 324,
      ],
      31,
      4,
    );
    layer(
      3,
      [
        391, 421, 402, 453, 457, 489, 513, 517, 502, 520, 497, 471, 450, 397,
        398, 363,
      ],
      30,
      9,
    );
    layer(
      4,
      [
        425, 451, 485, 502, 489, 527, 551, 542, 567, 534, 511, 488, 476, 468,
        417, 419,
      ],
      22,
      15,
    );
    layer(
      5,
      [
        482, 511, 540, 578, 544, 621, 633, 652, 630, 587, 598, 535, 500, 501,
        497, 433,
      ],
      24,
      34,
    );
    layer(
      6,
      [
        547, 611, 661, 656, 683, 712, 699, 691, 710, 638, 673, 625, 584, 570,
        547, 529,
      ],
      25,
      72,
    );
    layer(
      7,
      [
        645, 688, 738, 755, 799, 801, 801, 801, 801, 801, 801, 772, 710, 668,
        634, 606,
      ],
      25,
      101,
    );
    [
      [23, 687, 215],
      [75, 688, 140],
      [1443, 670, 179],
      [1496, 652, 212],
    ].forEach((p) => pine(...p));
    for (let [x, y, size, d] of [
      [213, 248, 11, 0.18],
      [253, 225, 14, -0.14],
      [285, 259, 8, -0.2],
      [180, 273, 7, 0.2],
      [1125, 279, 8, -0.21],
      [1098, 299, 5, 0.12],
    ]) {
      g.save();
      g.translate(x, y);
      g.rotate(d);
      g.scale(size, size);
      g.fillStyle = pick("#3a665c", "#d5e5da");
      g.beginPath();
      g.moveTo(-1, -0.3);
      g.quadraticCurveTo(-0.44, -0.4, 0, 0.05);
      g.quadraticCurveTo(0.6, -0.5, 1, -0.27);
      g.quadraticCurveTo(0.5, -0.28, 0, 0.28);
      g.quadraticCurveTo(-0.53, -0.22, -1, -0.3);
      g.fill();
      g.restore();
    }
    const pixels = g.getImageData(0, 0, c.width, c.height);
    for (let k = 0; k < pixels.data.length; k += 4) {
      const n =
        (random() + random() - 1) * (k / pixels.data.length < 0.38 ? 5 : 18);
      for (let i = 0; i < 3; i++) pixels.data[k + i] += n;
    }
    g.putImageData(pixels, 0, 0);
    return c.toDataURL("image/webp", 0.84).split(",")[1];
  }, night);
  writeFileSync(
    night ? "public/dusk.webp" : "public/dawn.webp",
    Buffer.from(encoded, "base64"),
  );
}
await browser.close();
