// Original landscape art. Run from apps/web only when regenerating the assets.
// Sharp is supplied by this Next.js installation. There is no runtime generator.
const sharp = require("sharp");
async function paint(dark) {
  let seed = 941236;
  const rand = () =>
    (seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296;
  const W = 2400,
    H = 1400,
    col = (a, b) => (dark ? b : a);
  let svg =
    '<svg viewBox="0 0 1600 930" xmlns="http://www.w3.org/2000/svg" width="2400" height="1400" preserveAspectRatio="none">';
  let gradient = (id, colors) => {
    svg +=
      '<defs><linearGradient id="' +
      id +
      '" x2="0%" y2="100%">' +
      colors
        .map(([o, c]) => '<stop offset="' + o + '" stop-color="' + c + '"/>')
        .join("") +
      "</linearGradient></defs>";
  };
  const path = (d, f, extra = "") =>
    (svg += '<path fill="' + f + '" d="' + d + '" ' + extra + "/>");
  gradient("sky", [
    [0, col("#f6f2ea", "#0f0e0c")],
    [0.23, col("#fcf3e4", "#181515")],
    [0.48, col("#ffdfbc", "#462925")],
    [0.67, col("#ffc590", "#a24b2d")],
    [1, col("#d66e49", "#302021")],
  ]);
  gradient("sun", [
    [0, col("#ef6732", "#ffe4ad")],
    [1, col("#ffb255", "#ff8341")],
  ]);
  svg += '<rect width="1600" height="930" fill="url(#sky)"/>';
  svg +=
    '<defs><radialGradient id="halo"><stop stop-color="#ffb146" stop-opacity=".55"/><stop offset="1" stop-color="#ffb057" stop-opacity="0"/></radialGradient></defs><circle cx="1240" cy="507" r="335" fill="url(#halo)"/><circle cx="1240" cy="507" r="92" fill="url(#sun)"/>';
  const n = (x) =>
    Math.sin(x * 0.031) +
    0.8 * Math.sin(x * 0.0594 + 5) +
    0.36 * Math.sin(x * 0.12) +
    0.14 * Math.sin(x * 0.31) +
    0.09 * Math.sin(x * 0.8);
  for (let i = 0; i < 42; i++) {
    let x = rand() * 1840 - 100,
      y = 210 + rand() * 330,
      w = 40 + rand() * 284,
      h = rand() * 9;
    if (x > 300 && x < 920 && y < 445) continue;
    let d = "M" + x + " " + y;
    for (let j = 0; j <= 60; j++)
      d +=
        "L" +
        (x + (w * j) / 60) +
        " " +
        (y - Math.sin((j * Math.PI) / 60) * (1 + n(x + j * 2) * 0.38) * h);
    path(d + "Z", "#fffaea", 'opacity="' + col(0.45, 0.052) + '"');
  }
  for (let [x, y, k] of [
    [230, 315, 1.06],
    [277, 298, 0.7],
    [293, 330, 0.52],
    [1390, 321, 0.79],
    [1414, 305, 0.45],
    [1440, 318, 0.61],
  ]) {
    path(
      "M-16 -6 Q-4 -6 0 0 Q6 -6 17 -3 Q6 -4 0 4 Q-5 -3 -16 -6",
      col("#815136", "#ecd1a0"),
      'transform="translate(' +
        x +
        " " +
        y +
        ") rotate(" +
        (-12 + rand() * 24) +
        ") scale(" +
        k +
        ')"',
    );
  }
  let ridges = [
    [
      [390, 427, 477, 463, 504, 538, 556, 525, 562, 541, 514, 460, 431],
      12,
      "#f4b882",
      "#995441",
    ],
    [
      [472, 490, 453, 517, 541, 555, 575, 554, 574, 551, 536, 491, 453],
      8,
      "#ec9962",
      "#753e36",
    ],
    [
      [462, 428, 488, 547, 551, 589, 602, 588, 574, 578, 553, 515, 499],
      5,
      "#da7748",
      "#5d312e",
    ],
    [
      [493, 521, 560, 568, 605, 616, 632, 608, 615, 603, 579, 582, 550],
      6,
      "#b95935",
      "#422429",
    ],
    [
      [551, 584, 603, 642, 656, 687, 690, 704, 664, 635, 602, 590, 616],
      3,
      "#93452b",
      "#301e20",
    ],
    [
      [671, 649, 672, 712, 726, 754, 755, 734, 708, 678, 659, 634, 602],
      2,
      "#693526",
      "#25191b",
    ],
    [
      [728, 760, 795, 784, 810, 831, 817, 785, 814, 810, 796, 744, 712],
      3,
      "#422823",
      "#161317",
    ],
  ];
  ridges.forEach(([a, z, c, night], idx) => {
    const y = (x) => {
      const p = Math.max(0, Math.min(11.999, (x * 12) / 1600)),
        j = Math.floor(p),
        u = p - j;
      return (
        a[j] +
        (a[j + 1] - a[j]) * u +
        z * (n(x * 0.47 + idx * 86) + n(x * 1.32) * 0.25) +
        n(x * 3) * 1.3
      );
    };
    let d = "M0 930";
    for (let x = 0; x <= 1600; x += 1) d += "L" + x + " " + y(x).toFixed(1);
    path(d + "V930Z", col(c, night));
    if (idx > 1) {
      let tree = (x, h, f) => {
        let cy = y(x) + 5,
          w = h * (0.08 + rand() * 0.1),
          d = "M" + x + " " + (cy - h);
        for (let j = 1; j <= 24; j++)
          d +=
            "L" +
            (x + ((rand() + 1) * w * j) / 43).toFixed(2) +
            " " +
            (cy - h + (j * h) / 24);
        for (let j = 24; j >= 1; j--)
          d +=
            "L" +
            (x - ((rand() + 1) * w * j) / 43).toFixed(2) +
            " " +
            (cy - h + (j * h) / 24);
        path(d + "Z", f);
      };
      for (let j = 0; j < 480; j++) {
        let x = rand() * 1600;
        tree(x, 4 + rand() * (idx - 1) * 7 * (1 + 0.38 * n(x)), col(c, night));
      }
      if (idx === 5)
        for (let x of [
          35, 71, 94, 155, 163, 223, 1380, 1460, 1510, 1534, 1593,
        ]) {
          let cy = y(x) + 14,
            h = 40 + rand() * 119;
          path(
            "M" + (x - 2) + " " + cy + "l2 -" + h + "l3 " + h + "Z",
            col(c, night),
          );
          for (let b = 1; b < 46; b++) {
            let w = h * (b / 190) * (0.36 + rand() * 0.48),
              yy = cy - h + (h * b) / 52;
            path(
              "M" +
                x +
                " " +
                (yy - h * 0.11) +
                "l" +
                w +
                " " +
                h * 0.15 +
                "l-" +
                2 * w +
                " -1Z",
              col(c, night),
            );
          }
        }
    }
  });
  svg += "</svg>";
  const data = await sharp(Buffer.from(svg)).removeAlpha().raw().toBuffer();
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      let grain =
        (rand() + rand() - 1) * (dark ? 10 : 19) * Math.min(1, y / 350);
      for (let c = 0; c < 3; c++) {
        let i = (y * W + x) * 3 + c;
        data[i] = Math.min(255, Math.max(0, data[i] + grain));
      }
    }
  await sharp(data, { raw: { width: W, height: H, channels: 3 } })
    .webp({ quality: 85 })
    .toFile("public/" + (dark ? "evening" : "first-light") + ".webp");
}
paint(false).then(() => paint(true));
