const $ = (id) => document.getElementById(id);
const titles = [
  "Neutral",
  "12° bend",
  "30° bend",
  "55° bend",
  "30° · crop",
  "30° · noise",
  "30° · offset",
];
const notes = [
  "Both segments undergo the same rigid motion.",
  "A small rotation separates the two segments.",
  "Shank rotation relative to femur.",
  "Large initial displacement challenges local matching.",
  "20% of distal shank samples removed from the fitting target.",
  "Source noise increases to 2.5 mm per coordinate.",
  "Fibula rotates an extra 4° to stress the shared-motion assumption.",
];
const names = ["Femur", "Tibia", "Fibula", "Patella"];
const colors = [
  "#ffc86a",
  "#ff8994",
  "#74cbff",
  "#d494fa",
  "#5be5b9",
  "#829ffb",
  "#ff974e",
  "#f4e68b",
];
const parts = D.parts,
  pts = [],
  pred = [],
  world = [],
  visible = parts.map(() => true);
let method = "Refit",
  sel = 15,
  source = false,
  placing = false,
  key,
  score,
  focus,
  yaw = -0.17,
  pitch = 0.03,
  zoom = 1,
  center = [0, -74, 440],
  drag,
  projection = [],
  buffer,
  ids,
  factor,
  basis;
const norm = (p) => Math.hypot(...p);
const sub = (a, b) => a.map((v, i) => v - b[i]);
const apply = (m, p) =>
  [0, 4, 8].map(
    (i) => m[i] * p[0] + m[i + 1] * p[1] + m[i + 2] * p[2] + m[i + 3],
  );
const inverse = (m, p) =>
  [0, 1, 2].map(
    (i) =>
      m[i] * (p[0] - m[3]) +
      m[i + 4] * (p[1] - m[7]) +
      m[i + 8] * (p[2] - m[11]),
  );
const label = (i) => (i < 4 ? "R " : "L ") + names[i % 4];
D.cases.forEach((v, i) => $("scenario").add(new Option(titles[i], v)));
D.seeds.forEach((v) => $("seed").add(new Option(v, v)));
$("scenario").value = "bend30";
function append(i, p, name) {
  pts.push({ i, p, name });
  $("pick").add(new Option(label(i) + "  ·  " + name, pts.length - 1));
}
parts.forEach((b, i) => {
  b.p.forEach((p, j) => append(i, p, String(j + 1).padStart(2, "0")));
  const btn = document.createElement("button");
  btn.innerHTML = '<i style="background:' + colors[i] + '"></i>' + label(i);
  btn.onclick = () => {
    visible[i] = !visible[i];
    btn.classList.toggle("off", !visible[i]);
    draw();
  };
  $("layers").append(btn);
});
function change() {
  for (const el of document.querySelectorAll(".tools select")) {
    if (!el.nextElementSibling) el.after(document.createElement("span"));
    el.nextElementSibling.textContent = el.selectedOptions[0].textContent;
  }
  key = $("scenario").value + "/" + $("seed").value;
  world.length = 0;
  parts.forEach((b, i) => {
    const v = new Float64Array(b.v.length);
    for (let j = 0; j < v.length; j += 3)
      v.set(
        source
          ? apply(D.src[key][i], b.v.slice(j, j + 3))
          : b.v.slice(j, j + 3),
        j,
      );
    world.push(v);
  });
  const methods = $("methods");
  methods.replaceChildren();
  const rows = D.methods.map((m) => {
    const q = pts.map(({ p, i }) =>
      apply(D.tf[key + "/" + m][parts[i].name], p),
    );
    const dist = q.map((v, j) => norm(sub(v, pts[j].p)));
    const rmse = Math.sqrt(
      dist.slice(0, 80).reduce((a, v) => a + v * v, 0) / 80,
    );
    if (m === method) {
      pred.splice(0, pred.length, ...q);
      score = dist;
      $("metric").innerHTML =
        rmse.toFixed(2) + " <span>mm &nbsp;·&nbsp; RMSE</span>";
    }
    return [m, rmse];
  });
  const max = Math.max(...rows.map((r) => r[1]));
  for (const [m, v] of rows) {
    const btn = document.createElement("button");
    btn.className = m === method ? "on" : "";
    btn.innerHTML =
      "<span>" +
      m +
      '</span><i style="width:' +
      Math.max(3, (105 * v) / max) +
      'px"></i><b>' +
      v.toFixed(2) +
      "</b>";
    btn.onclick = () => {
      method = m;
      change();
    };
    methods.append(btn);
  }
  $("src").classList.toggle("on", source);
  $("ref").classList.toggle("on", !source);
  $("pose").textContent = source
    ? "Moved surfaces · input"
    : "Reference · returned points";
  $("info").textContent = notes[$("scenario").selectedIndex];
  if (review) updatePair();
  else select(sel);
}
function pos(j) {
  const { p, i } = pts[j];
  return source ? apply(D.src[key][i], p) : p;
}
function select(j) {
  sel = j;
  focus = pos(j);
  $("pick").value = j;
  const fmt = (p) => p.map((x) => x.toFixed(1).padStart(6)).join(" ");
  $("coords").textContent =
    "Target " +
    fmt(pts[j].p) +
    "\nResult " +
    fmt(pred[j]) +
    "\nError  " +
    score[j].toFixed(2) +
    " mm   ·   XYZ";
  $("undo").disabled = pts.length === 80;
  $("hud").textContent =
    label(pts[j].i) +
    "  /  " +
    pts[j].name +
    "   ·   " +
    score[j].toFixed(2) +
    " mm";
  $("hint").textContent = placing
    ? "Pick a visible surface to place a point."
    : "Drag to rotate. Select a dot to inspect its sections.";
  draw();
}
function setup(id) {
  const c = $(id),
    d = Math.min(1.7, window.devicePixelRatio || 1);
  c.width = Math.round(c.clientWidth * d);
  c.height = Math.round(c.clientHeight * d);
  return [c.getContext("2d"), c.width, c.height, d];
}
function disk(ctx, x, y, r, color, fill) {
  ctx.beginPath();
  ctx.arc(x, y, r, 0, Math.PI * 2);
  if (fill) {
    ctx.fillStyle = color;
    ctx.fill();
  } else {
    ctx.strokeStyle = color;
    ctx.stroke();
  }
}
function line(ctx, p, q, color) {
  ctx.beginPath();
  ctx.moveTo(...p);
  ctx.lineTo(...q);
  ctx.strokeStyle = color;
  ctx.stroke();
}
function model() {
  const [ctx, w, h, d] = setup("model"),
    img = ctx.createImageData(w, h),
    pixels = img.data;
  const ca = Math.cos(yaw),
    sa = Math.sin(yaw),
    cb = Math.cos(pitch),
    sb = Math.sin(pitch);
  basis = [ca, -sa, 0, sa * sb, ca * sb, -cb, -sa * cb, -ca * cb, -sb];
  factor = Math.min((h - 104 * d) / 830, w / (source ? 730 : 390)) * zoom;
  function project(x, y, z) {
    x -= center[0];
    y -= center[1];
    z -= center[2];
    return [
      w / 2 + factor * (ca * x - sa * y),
      h / 2 + factor * (sb * (sa * x + ca * y) - cb * z),
      -cb * (sa * x + ca * y) - sb * z,
    ];
  }
  buffer = new Float32Array(w * h).fill(-Infinity);
  ids = new Int8Array(w * h).fill(-1);
  parts.forEach((b, i) => {
    if (!visible[i]) return;
    const v = world[i],
      t = b.t,
      n = v.length / 3,
      px = new Float32Array(n),
      py = new Float32Array(n),
      pz = new Float32Array(n);
    const nx = new Float32Array(n),
      ny = new Float32Array(n),
      nz = new Float32Array(n),
      l = new Float32Array(n);
    const rgb = colors[i]
      .slice(1)
      .match(/../g)
      .map((s) => parseInt(s, 16));
    for (let j = 0; j < n; j++) {
      let k = j * 3;
      [px[j], py[j], pz[j]] = project(v[k], v[k + 1], v[k + 2]);
    }
    for (let k = 0; k < t.length; k += 3) {
      let a = t[k],
        b = t[k + 1],
        c = t[k + 2],
        x = px[b] - px[a],
        y = py[b] - py[a],
        z = (pz[b] - pz[a]) * factor,
        X = px[c] - px[a],
        Y = py[c] - py[a],
        Z = (pz[c] - pz[a]) * factor;
      let u = y * Z - z * Y,
        v = z * X - x * Z,
        f = x * Y - y * X;
      for (let j = k; j < k + 3; j++) {
        nx[t[j]] += u;
        ny[t[j]] += v;
        nz[t[j]] += f;
      }
    }
    for (let j = 0; j < n; j++) {
      let inv = (nz[j] < 0 ? -1 : 1) / (Math.hypot(nx[j], ny[j], nz[j]) || 1),
        s = nx[j] * inv,
        r = ny[j] * inv,
        k = nz[j] * inv;
      l[j] =
        0.4 +
        0.68 * Math.max(0, -0.36 * s - 0.42 * r + 0.81 * k) +
        0.2 * (1 - k) ** 3 +
        0.25 * Math.max(0, -0.16 * s - 0.2 * r + 0.966 * k) ** 30;
    }
    for (let k = 0; k < t.length; k += 3) {
      const a = t[k],
        b = t[k + 1],
        c = t[k + 2],
        x = px[a],
        y = py[a],
        A = px[b] - x,
        B = py[b] - y,
        C = px[c] - x,
        E = py[c] - y,
        det = A * E - C * B;
      if (Math.abs(det) < 0.001) continue;
      const xmax = Math.min(w - 1, Math.floor(Math.max(x, px[b], px[c]))),
        ymax = Math.min(h - 1, Math.floor(Math.max(y, py[b], py[c]))),
        xmin = Math.max(0, Math.ceil(Math.min(x, px[b], px[c])));
      for (
        let j = Math.max(0, Math.ceil(Math.min(y, py[b], py[c])));
        j <= ymax;
        j++
      ) {
        for (let u = xmin; u <= xmax; u++) {
          const m = ((u - x) * E - (j - y) * C) / det,
            o = ((j - y) * A - (u - x) * B) / det,
            f = 1 - m - o;
          if (m < 0 || o < 0 || f < 0) continue;
          const index = j * w + u,
            dep = pz[a] * f + pz[b] * m + pz[c] * o;
          if (dep <= buffer[index]) continue;
          buffer[index] = dep;
          ids[index] = i;
          let power = l[a] * f + l[b] * m + l[c] * o;
          for (let q = 0; q < 3; q++)
            pixels[index * 4 + q] =
              rgb[q] * power + Math.max(0, power - 1) * 95;
          pixels[index * 4 + 3] = 255;
        }
      }
    }
  });
  ctx.putImageData(img, 0, 0);
  ctx.lineWidth = d;
  projection = pts.map((p, j) => project(...pos(j)));
  if (review) {
    drawPair(ctx, project, d);
    return;
  }
  for (let j of [...pts.keys(), sel]) {
    if (!visible[pts[j].i] || (!$("marks").checked && j !== sel)) continue;
    const [x, y] = projection[j],
      selected = j === sel;
    if (!source && $("errors").checked) {
      const [a, b] = project(...pred[j]);
      line(ctx, [x, y], [a, b], "#ff8355cc");
      disk(ctx, a, b, 4 * d, "#ff8154", false);
    }
    disk(ctx, x, y, d * 3, "#081921", true);
    disk(ctx, x, y, 2 * d, selected ? "#ffff62" : "white", true);
    if (selected) {
      disk(ctx, x, y, 8 * d, "#fff37c", false);
      disk(ctx, x, y, 2 * d, "#fff37c", true);
    }
  }
}
const planes = { a: [0, 1, 2], c: [0, 2, 1], s: [1, 2, 0] };
function section(id) {
  const [x, y, z] = planes[id],
    [ctx, w, h, d] = setup(id);
  const c = focus[z],
    f = Math.min(
      (h - 41 * d) / (id === "a" ? 122 : 172),
      w / (id === "s" ? 156 : 321),
    );
  const cx = id === "s" ? focus[1] : Math.abs(focus[0]) > 145 ? focus[0] : 0,
    cy = id === "a" ? focus[1] : focus[2],
    sy = id === "a" ? 1 : -1;
  const X = (a) => w / 2 + f * (a - cx),
    Y = (b) => h / 2 + 12 * d + sy * f * (b - cy);
  $("z" + id).textContent = "XYZ"[z] + " " + c.toFixed(1) + " mm";
  ctx.fillStyle = "#192e38";
  for (let i = 0; i < w; i += 16 * d)
    for (let j = 0; j < h; j += 16 * d) ctx.fillRect(i, j, d, d);
  parts.forEach(({ t }, i) => {
    if (!visible[i]) return;
    const v = world[i],
      lines = [],
      rows = {};
    for (let j = 0; j < t.length; j += 3) {
      let pts = [];
      for (let b = 0; b < 3; b++) {
        const u = t[j + b] * 3,
          o = t[j + ((b + 1) % 3)] * 3;
        if (v[u + z] < c === v[o + z] < c) continue;
        const a = (c - v[u + z]) / (v[o + z] - v[u + z]);
        pts.push([
          X(v[u + x] + a * (v[o + x] - v[u + x])),
          Y(v[u + y] + a * (v[o + y] - v[u + y])),
        ]);
      }
      if (pts.length !== 2) continue;
      lines.push(pts);
      let [[a, b], [r, s]] = pts;
      for (
        let row = Math.max(0, Math.ceil(Math.min(b, s)));
        row < Math.min(h, Math.max(b, s));
        row++
      ) {
        (rows[row] ??= []).push(a + ((r - a) * (row - b)) / (s - b));
      }
    }
    ctx.fillStyle = colors[i] + "49";
    for (const [row, arr] of Object.entries(rows)) {
      arr.sort((a, b) => a - b);
      for (let n = 0; n + 1 < arr.length; n += 2)
        ctx.fillRect(arr[n], Number(row), arr[n + 1] - arr[n], 1);
    }
    ctx.beginPath();
    for (const [a, b] of lines) {
      ctx.moveTo(...a);
      ctx.lineTo(...b);
    }
    ctx.lineWidth = 1.5 * d;
    ctx.strokeStyle = colors[i];
    ctx.stroke();
  });
  const a = X(focus[x]),
    b = Y(focus[y]);
  ctx.lineWidth = d * 0.8;
  line(ctx, [0, b], [w, b], "#fe958480");
  line(ctx, [a, 0], [a, h], "#6ffcdc85");
  if (!review && $("marks").checked)
    pts.forEach((p, j) => {
      const u = pos(j);
      if (visible[p.i] && Math.abs(u[z] - c) < 3)
        disk(ctx, X(u[x]), Y(u[y]), 2 * d, "white", true);
    });
  disk(ctx, a, b, 5 * d, "#fff37c", false);
  $(id).onclick = (e) => {
    focus = focus.slice();
    focus[x] = cx + (e.offsetX * d - w / 2) / f;
    focus[y] = cy + (e.offsetY * d - h / 2 - 12 * d) / f / sy;
    sections();
  };
}
function sections() {
  Object.keys(planes).forEach(section);
}
function draw() {
  model();
  sections();
}
function placement(mode) {
  placing = mode;
  $("add").classList.toggle("on", mode);
  $("add").textContent = mode ? "Cancel" : "＋ Place point";
  $("model").style.cursor = mode ? "crosshair" : "grab";
}
const mv = $("model");
mv.onpointerdown = (e) => {
  drag = [e.clientX, e.clientY, false];
  mv.setPointerCapture(e.pointerId);
};
mv.onpointermove = (e) => {
  if (!drag) return;
  const dx = e.clientX - drag[0],
    dy = e.clientY - drag[1];
  if (!drag[2] && Math.hypot(dx, dy) < 3) return;
  yaw += dx * 0.011;
  pitch = Math.max(-1.5, Math.min(1.5, pitch + dy * 0.01));
  drag = [e.clientX, e.clientY, true];
  model();
};
mv.onpointercancel = () => (drag = null);
mv.onpointerup = (e) => {
  const clicked = drag && !drag[2];
  drag = null;
  if (!clicked) return;
  const x = Math.round((e.offsetX * mv.width) / mv.clientWidth),
    y = Math.round((e.offsetY * mv.height) / mv.clientHeight);
  if (placing || (review && !source && review.stage === "mark")) {
    if (x < 0 || y < 0 || x >= mv.width || y >= mv.height) return;
    const k = y * mv.width + x,
      i = ids[k];
    if (i === undefined || i < 0) {
      $("hud").textContent = "Select a colored surface";
      return;
    }
    const p = center.map(
      (a, j) =>
        a +
        (basis[j] * (x - mv.width / 2)) / factor +
        (basis[3 + j] * (y - mv.height / 2)) / factor +
        basis[6 + j] * buffer[k],
    );
    if (review) {
      markAnchor(i, p);
      return;
    }
    append(
      i,
      source ? inverse(D.src[key][i], p) : p,
      "New " + (pts.length - 79),
    );
    placement(false);
    sel = pts.length - 1;
    change();
  } else {
    if (review) return;
    let best = (16 * mv.width) / mv.clientWidth,
      idx = -1;
    projection.forEach(([a, b], j) => {
      const d = Math.hypot(a - x, b - y);
      if (d < best && visible[pts[j].i] && ($("marks").checked || j === sel)) {
        best = d;
        idx = j;
      }
    });
    if (idx >= 0) select(idx);
  }
};
$("focus").onclick = () => {
  center = review ? focus : pos(sel);
  zoom = 3.5;
  model();
};
function scale(v) {
  zoom = Math.max(0.56, Math.min(5, zoom * v));
  model();
}
mv.onwheel = (e) => {
  e.preventDefault();
  scale(Math.exp(-e.deltaY * 0.001));
};
$("plus").onclick = () => scale(1.2);
$("minus").onclick = () => scale(1 / 1.2);
$("knee").onclick = () => {
  center = [0, -74, 411];
  yaw = 0;
  pitch = 0;
  zoom = Math.min(3, mv.clientWidth / ((factor / zoom) * 320));
  model();
};
$("front").onclick = () => {
  yaw = 0;
  pitch = 0;
  model();
};
$("side").onclick = () => {
  yaw = Math.PI / 2;
  pitch = 0;
  model();
};
$("all").onclick = () => {
  visible.fill(true);
  [...$("layers").children].forEach((b) => b.classList.remove("off"));
  draw();
};
$("reset").onclick = () => {
  zoom = 1;
  center = [0, -74, 440];
  yaw = -0.17;
  pitch = 0.03;
  placement(false);
  $("all").click();
  if (review) updatePair();
  else select(sel);
};
$("scenario").onchange = $("seed").onchange = change;
$("pick").onchange = () => select(+$("pick").value);
$("prev").onclick = () => select((sel + pts.length - 1) % pts.length);
$("next").onclick = () => select((sel + 1) % pts.length);
$("jump").onclick = () => {
  const j = score.indexOf(Math.max(...score.slice(0, 80)));
  $("all").click();
  center = pos(j);
  zoom = 2.2;
  select(j);
};
$("ref").onclick = () => {
  source = false;
  change();
};
$("src").onclick = () => {
  source = true;
  change();
};
$("marks").onchange = $("errors").onchange = draw;
$("add").onclick = () => {
  placement(!placing);
  select(sel);
};
$("undo").onclick = () => {
  if (pts.length > 80) {
    pts.pop();
    $("pick").remove(pts.length);
    sel = Math.min(sel, pts.length - 1);
    change();
  }
};
$("export").onclick = () => {
  const rows = [
    "scenario,seed,method,part,point,source_x,source_y,source_z,target_x,target_y,target_z,result_x,result_y,result_z,error_mm",
  ];
  pts.forEach(({ p, i, name }, j) =>
    rows.push(
      [
        $("scenario").value,
        $("seed").value,
        method,
        parts[i].name,
        name,
        ...apply(D.src[key][i], p),
        ...p,
        ...pred[j],
        score[j],
      ].join(","),
    ),
  );
  download(rows, "transfer-" + key.replace("/", "-") + "-" + method + ".csv");
};
function download(rows, filename) {
  const el = document.createElement("a");
  el.href = URL.createObjectURL(
    new Blob([rows.join("\n")], { type: "text/csv" }),
  );
  el.download = filename;
  el.click();
  setTimeout(() => URL.revokeObjectURL(el.href), 5000);
};
installPairReview();
window.onresize = draw;
change();
