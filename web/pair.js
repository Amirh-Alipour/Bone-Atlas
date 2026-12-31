// Pair review keeps human target clicks separate from probes and fit inputs.
let review = null;
const revealedPairs = new Set();
function reviewKey() {
  const anchors = pairIds()
    .map((j) => pts[j].p.join(","))
    .sort();
  return [key, $("bone").value, ...anchors].join("/");
}
const midpoint = (a, b) => a.map((v, k) => (v + b[k]) / 2);
const triple = ([a, b]) => [a, b, midpoint(a, b)];
const distance = (a, b) => norm(sub(a, b));
const pairIds = () => [+$("first").value, +$("second").value];

function installPairReview() {
  parts.forEach((_, i) => $("bone").add(new Option(label(i), i)));
  $("pairMode").onclick = () => {
    if (review) {
      source = review.wasMoved;
      review = null;
    } else {
      review = { wasMoved: source };
      $("bone").value = pts[sel].i;
      fillAnchors(sel);
    }
    document.body.classList.toggle("pairing", !!review);
    $("pairMode").setAttribute("aria-pressed", String(!!review));
    $("pairMode").classList.toggle("on", !!review);
    $("review").hidden = !review;
    $("single").hidden = !!review;
    for (const id of ["add", "undo"]) $(id).hidden = !!review;
    for (const id of ["scenario", "seed", "export"]) $(id).disabled = !!review;
    placement(false);
    if (review) restartPair();
    else {
      $("scores").hidden = false;
      $("ref").disabled = false;
      $("reset").click();
      change();
    }
  };
  $("exitPair").onclick = () => $("pairMode").click();
  $("bone").onchange = () => {
    fillAnchors();
    restartPair();
  };
  $("first").onchange = $("second").onchange = restartPair;
  $("startPair").onclick = () => {
    if (review.stage === "compare" || review.stage === "mark")
      return restartPair();
    if (review.stage === "check") {
      review.rating = revealedPairs.has(reviewKey())
        ? "repeat"
        : $("rating").value;
      revealedPairs.add(reviewKey());
      review.stage = "compare";
    } else review.stage = "mark";
    source = false;
    change();
  };
  $("backPair").onclick = () => {
    review.clicks.pop();
    review.stage = "mark";
    source = false;
    change();
  };
  ["A", "B", "M"].forEach((name, j) => {
    $("see" + name).onclick = () => {
      focus = triple(source ? pairIds().map(pos) : review.clicks)[j];
      center = focus;
      zoom = 4;
      draw();
    };
  });
  $("savePair").onclick = saveReview;
}

function fillAnchors(selected) {
  const ids = pts.map((_, j) => j).filter((j) => pts[j].i === +$("bone").value);
  for (const id of ["first", "second"]) {
    $(id).replaceChildren(...ids.map((j) => new Option(pts[j].name, j)));
  }
  const a = selected ?? ids[0];
  $("first").value = a;
  $("second").value = ids[ids.indexOf(a) + 1] ?? ids[ids.length - 2];
}

function restartPair() {
  review.stage = "study";
  review.clicks = [];
  $("rating").value = "unrated";
  source = true;
  const i = +$("bone").value;
  visible[i] = true;
  $("layers").children[i].classList.remove("off");
  change();
}

function markAnchor(i, p) {
  const clicks = review.clicks;
  if (
    i !== +$("bone").value ||
    (clicks.length && distance(clicks[0], p) < 1e-6)
  ) {
    $("hud").textContent =
      "Choose a distinct point on " + label(+$("bone").value);
    return;
  }
  clicks.push(p);
  if (clicks.length === 2) review.stage = "check";
  updatePair();
}

function observations() {
  const ids = pairIds();
  return {
    original: triple(ids.map((j) => apply(D.src[key][pts[j].i], pts[j].p))),
    target: triple(ids.map((j) => pts[j].p)),
    estimate: triple(ids.map((j) => pred[j])),
    marked: triple(review.clicks),
  };
}

function updatePair() {
  const { stage, clicks } = review;
  const check = stage === "check";
  const study = stage === "study",
    done = stage === "compare";
  const i = +$("bone").value;
  const [a, b] = pairIds().map(pos);
  const valid = distance(a, b) > 1e-6;
  $("startPair").disabled = !valid;
  $("startPair").textContent = study
    ? "Mark on reference"
    : check
      ? "Reveal errors"
      : "Start over";
  $("certainty").hidden = !check || revealedPairs.has(reviewKey());
  $("inspectPair").hidden = !(source || check || done);
  $("backPair").disabled = !clicks.length;
  $("scores").hidden = !done;
  $("savePair").hidden = !done;
  $("ref").disabled = study;
  for (const id of ["first", "second", "bone"]) $(id).disabled = !study;
  $("pose").textContent = source
    ? "Moved pose · anchors"
    : done
      ? "Reference · comparison"
      : "Reference · manual review";
  const prompt = "Mark " + (clicks.length ? "B" : "A") + " on " + label(i);
  $("step").textContent = !valid
    ? "Select two distinct anchors."
    : study
      ? "Study A and B from several angles. M is their 3D midpoint."
      : done
        ? "Compare your marks with the transfer. Both are scored against simulated targets."
        : check
          ? "Inspect A, B and their midpoint. Undo to revise before revealing errors."
          : source
            ? "Check the original anchors, then return to Reference."
            : prompt + ". Click the surface. Drag to rotate.";
  $("model").style.cursor = !source && stage === "mark" ? "crosshair" : "grab";
  $("hud").textContent = source
    ? label(i) + "  /  A — M — B"
    : done
      ? "Mint · marked     Orange · transfer     White · target"
      : check
        ? "Your picks · midpoint M"
        : prompt;
  $("hint").textContent =
    "Sections follow the crosshair. Click any section to inspect the mesh.";
  // Until both target marks are placed, never center the camera on a hidden target.
  const vertices = world[i];
  const centroid = [0, 0, 0];
  for (let j = 0; j < vertices.length; j++)
    centroid[j % 3] += vertices[j] / (vertices.length / 3);
  focus = source
    ? midpoint(a, b)
    : clicks.length === 2
      ? midpoint(...clicks)
      : (clicks[0] ?? centroid);
  if (source || clicks.length === 2) {
    center = focus;
    const span = source ? distance(a, b) : distance(...clicks);
    zoom = Math.min(4, 440 / Math.max(1, span));
  } else if (!clicks.length || review.lastSource) {
    center = centroid;
    zoom = 1.3;
  }
  review.lastSource = source;
  const result = $("pairResult");
  result.textContent = "";
  if (done) {
    const { target, estimate, marked } = observations();
    const mm = (p, q) => distance(p, q).toFixed(2);
    result.innerHTML =
      "<table><thead><tr><th>mm</th><th>Fit error</th><th>Mark error</th><th>Gap</th></tr></thead><tbody>" +
      ["A", "B", "M"]
        .map(
          (name, j) =>
            "<tr><th>" +
            name +
            "</th><td>" +
            mm(estimate[j], target[j]) +
            "</td><td>" +
            mm(marked[j], target[j]) +
            "</td><td>" +
            mm(estimate[j], marked[j]) +
            "</td></tr>",
        )
        .join("") +
      "</tbody></table>Gap measures disagreement between fit and marks. Opposing errors can cancel at M.";
  }
  draw();
}

function drawPair(ctx, project, d) {
  if (!visible[+$("bone").value]) return;
  function paint(points, color, radius, letters, ring = false) {
    const screen = points.map((p) => project(...p));
    ctx.lineWidth = 1.7 * d;
    if (screen.length > 1) line(ctx, screen[0], screen[1], color);
    screen.forEach(([x, y], j) => {
      disk(ctx, x, y, (radius + 1) * d, "#0b1821", !ring);
      disk(ctx, x, y, radius * d, color, !ring);
      if (!letters) return;
      ctx.font = "bold " + 14 * d + "px Arial";
      ctx.lineWidth = 3 * d;
      ctx.strokeStyle = "#0b1821";
      ctx.fillStyle = color;
      ctx.strokeText("ABM"[j], x + 8 * d, y - 7 * d);
      ctx.fillText("ABM"[j], x + 8 * d, y - 7 * d);
    });
  }
  if (source) return paint(triple(pairIds().map(pos)), "#76ffde", 4, true);
  if (review.stage === "check")
    return paint(triple(review.clicks), "#76ffde", 4, true);
  if (review.stage === "mark") return paint(review.clicks, "#76ffde", 4, true);
  const { target, estimate, marked } = observations();
  paint(estimate, "#ff915e", 8, false, true);
  paint(marked, "#76ffde", 5, true);
  paint(target, "white", 2.5, false);
}

function saveReview() {
  const { original, target, estimate, marked } = observations();
  const [a, b] = pairIds().map((j) => pts[j].name);
  const part = parts[+$("bone").value].name;
  const rows = [
    "scenario,seed,method,part,a,b,role,review_rating,source_x,source_y,source_z,target_x,target_y,target_z,fit_x,fit_y,fit_z,mark_x,mark_y,mark_z,fit_error_mm,mark_error_mm,gap_mm",
  ];
  ["A", "B", "M"].forEach((role, j) =>
    rows.push(
      [
        $("scenario").value,
        $("seed").value,
        method,
        part,
        a,
        b,
        role,
        review.rating,
        ...original[j],
        ...target[j],
        ...estimate[j],
        ...marked[j],
        distance(estimate[j], target[j]),
        distance(marked[j], target[j]),
        distance(estimate[j], marked[j]),
      ].join(","),
    ),
  );
  const id = [key.replace("/", "-"), method, part, a, b]
    .join("-")
    .replaceAll(" ", "_");
  download(rows, "review-" + id + ".csv");
}
