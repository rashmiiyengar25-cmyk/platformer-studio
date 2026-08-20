window.qaLab = (function () {
  function escapeHtml(s) {
    return (s || "").replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function updateHint(moduleId) {
    var box = document.getElementById("moduleHintBox");
    if (!box || !window.MODULES_HINTS) return;
    var m = window.MODULES_HINTS.find(function (x) { return x.id === moduleId; });
    if (!m) { box.innerHTML = ""; return; }
    var hints = m.hints.map(function (h) { return "<li>" + escapeHtml(h) + "</li>"; }).join("");
    box.innerHTML =
      '<label style="margin-bottom:2px;">Hints for this module</label>' +
      '<div class="hint-box"><div style="margin-bottom:6px;color:var(--ink);">' +
      escapeHtml(m.description) + '</div><ul>' + hints + '</ul></div>';
  }

  function addStep() {
    var container = document.getElementById("stepsContainer");
    if (!container) return;
    var count = container.querySelectorAll(".step-row").length + 1;
    var row = document.createElement("div");
    row.className = "step-row";
    row.innerHTML =
      '<span class="step-num mono">' + count + '.</span>' +
      '<input type="text" name="steps[]" placeholder="Describe exactly what to do…" />' +
      '<button type="button" class="icon-btn" onclick="qaLab.removeStep(this)">×</button>';
    container.appendChild(row);
  }

  function removeStep(btn) {
    var container = document.getElementById("stepsContainer");
    var rows = container.querySelectorAll(".step-row");
    if (rows.length <= 1) return;
    btn.closest(".step-row").remove();
    container.querySelectorAll(".step-row").forEach(function (row, i) {
      row.querySelector(".step-num").textContent = (i + 1) + ".";
    });
  }

  return { updateHint: updateHint, addStep: addStep, removeStep: removeStep };
})();
