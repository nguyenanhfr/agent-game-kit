// HUD and result screen. Reads the simulation state and reports intent through callbacks. Never imports app.
import rules from "../../data/rules.json" with { type: "json" };

export function createHud(root, { onRestart, onMove }) {
  root.innerHTML = `
    <header class="chip"><span class="icon icon-goal"></span>Reach the flag<span class="keys">: arrows or A/D</span></header>
    <div class="bar" role="progressbar" aria-label="Distance to the flag" aria-valuemin="0" aria-valuemax="100"><i></i></div>
    <section class="panel" aria-labelledby="result" hidden>
      <h1 id="result">You win</h1>
      <button type="button"><span class="icon icon-retry"></span>Play again (R)</button>
    </section>
    <nav class="pad" aria-label="Move">
      <button type="button" data-move="-1" aria-label="Move left"><span class="icon icon-left"></span></button>
      <button type="button" data-move="1" aria-label="Move right"><span class="icon icon-right"></span></button>
    </nav>`;
  const bar = root.querySelector(".bar");
  const panel = root.querySelector(".panel");
  const button = panel.querySelector("button");
  button.addEventListener("click", onRestart);
  const pad = root.querySelector(".pad");
  for (const key of pad.querySelectorAll("button")) {
    key.addEventListener("pointerdown", () => onMove(Number(key.dataset.move)));
    for (const release of ["pointerup", "pointercancel", "pointerleave"]) key.addEventListener(release, () => onMove(0));
  }
  let shown = false;
  return function update(game) {
    const done = Math.round(Math.min(1, Math.max(0, game.x / rules.goal)) * 100);
    bar.firstElementChild.style.width = `${done}%`;
    bar.setAttribute("aria-valuenow", done);
    if (game.won !== shown) {
      shown = game.won;
      panel.hidden = !shown;
      pad.hidden = shown;
      if (shown) button.focus();
    }
  };
}
