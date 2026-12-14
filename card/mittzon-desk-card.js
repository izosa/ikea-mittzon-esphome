/*
 * mittzon-desk-card — Home Assistant card for the IKEA MITTZON desk (ESPHome).
 * https://github.com/izosa/ikea-mittzon-esphome
 *
 * Plain JS, no build step, no dependencies. Add as a dashboard resource (JavaScript module)
 * and use:
 *
 *   type: custom:mittzon-desk-card
 *   prefix: desk            # entity IDs are <domain>.<prefix>_<name>, e.g. sensor.desk_height
 *   name: Desk              # optional
 *   subtitle: MITTZON       # optional
 *   presets:                # optional, default: Sit (M1) and Stand (M2)
 *     - name: Sit
 *       button: button.desk_sit
 *       height: sensor.desk_sit_height
 *       today: sensor.desk_sitting_today      # optional history_stats sensor (hours)
 *       icon: mdi:chair-rolling
 *       color: green
 *
 * Any entity can be overridden: height, height_min, height_max, target (number),
 * stop (button), lock (switch), posture (sensor).
 */
const VERSION = "1.0.0";

const COLORS = {
  green: "var(--green-color, #4caf50)", orange: "var(--orange-color, #ff9800)",
  "light-blue": "var(--light-blue-color, #03a9f4)", blue: "var(--blue-color, #2196f3)",
  red: "var(--red-color, #f44336)", purple: "var(--purple-color, #9c27b0)",
  "deep-purple": "var(--deep-purple-color, #673ab7)", amber: "var(--amber-color, #ffc107)",
  teal: "var(--teal-color, #009688)", grey: "var(--grey-color, #9e9e9e)",
};
const color = (c) => COLORS[c] || c || COLORS["deep-purple"];

// Arc geometry: 270° sweep with the gap at the bottom (like a thermostat).
const CX = 100, CY = 100, R = 80, A0 = 135, SWEEP = 270;
const rad = (d) => (d * Math.PI) / 180;
const pt = (deg, r = R) => [CX + r * Math.cos(rad(deg)), CY + r * Math.sin(rad(deg))];
function arcPath(from, to, r = R) {
  const [x1, y1] = pt(from, r), [x2, y2] = pt(to, r);
  const large = to - from > 180 ? 1 : 0;
  return `M ${x1.toFixed(2)} ${y1.toFixed(2)} A ${r} ${r} 0 ${large} 1 ${x2.toFixed(2)} ${y2.toFixed(2)}`;
}

function fmtDuration(hours) {
  const t = Math.round((Number(hours) || 0) * 60);
  return t >= 60 ? `${Math.floor(t / 60)}h ${t % 60}m` : `${t} min`;
}

class MittzonDeskCard extends HTMLElement {
  setConfig(config) {
    const p = config.prefix || "desk";
    this._cfg = {
      name: "Desk", subtitle: "MITTZON",
      height: `sensor.${p}_height`, height_min: `sensor.${p}_height_min`, height_max: `sensor.${p}_height_max`,
      target: `number.${p}_height`, stop: `button.${p}_stop`, lock: `switch.${p}_lock`, posture: `sensor.${p}_posture`,
      presets: [
        { name: "Sit", button: `button.${p}_sit`, height: `sensor.${p}_sit_height`, today: `sensor.${p}_sitting_today`,
          icon: "mdi:chair-rolling", color: "green" },
        { name: "Stand", button: `button.${p}_stand`, height: `sensor.${p}_stand_height`, today: `sensor.${p}_standing_today`,
          icon: "mdi:human-handsup", color: "orange" },
      ],
      ...config,
    };
    this._lastH = undefined;
    this._movingUntil = 0;
    this._drag = null;
    if (this.shadowRoot) this._build();
  }

  static getStubConfig() { return { prefix: "desk" }; }
  getCardSize() { return 7; }
  getGridOptions() { return { columns: 12, min_columns: 6, rows: "auto" }; }

  set hass(hass) {
    this._hass = hass;
    if (!this.shadowRoot) { this.attachShadow({ mode: "open" }); this._build(); }
    // Re-render only when one of our entities changed.
    const ids = this._ids();
    const sig = ids.map((e) => { const s = hass.states[e]; return s ? s.state : "-"; }).join("|");
    const h = this._num(this._cfg.height);
    if (h !== null && this._lastH !== undefined && this._lastH !== null && Math.abs(h - this._lastH) > 0.05) {
      this._movingUntil = Date.now() + 1500;
      clearTimeout(this._moveTimer);
      this._moveTimer = setTimeout(() => this._render(), 1600);
    }
    if (h !== null) this._lastH = h;
    if (sig === this._sig) return;
    this._sig = sig;
    this._render();
  }

  _ids() {
    const c = this._cfg;
    const ids = [c.height, c.height_min, c.height_max, c.lock, c.posture];
    for (const p of c.presets) ids.push(p.height, p.today);
    return ids.filter(Boolean);
  }

  _num(id) {
    const s = id && this._hass && this._hass.states[id];
    const v = s ? parseFloat(s.state) : NaN;
    return Number.isFinite(v) ? v : null;
  }

  _range() {
    let lo = this._num(this._cfg.height_min), hi = this._num(this._cfg.height_max);
    if (lo === null || hi === null || hi - lo < 10) { lo = 62; hi = 126; }
    return [lo, hi];
  }

  _deg(v) {
    const [lo, hi] = this._range();
    return A0 + SWEEP * Math.min(1, Math.max(0, (v - lo) / (hi - lo)));
  }

  _call(domain, service, data) { this._hass.callService(domain, service, data); }

  _build() {
    this.shadowRoot.innerHTML = `
      <style>
        :host { display: block; }
        ha-card { padding: 20px; box-sizing: border-box; }
        .head { display: flex; align-items: center; gap: 14px; }
        .badge { width: 48px; height: 48px; border-radius: 14px; display: grid; place-items: center;
                 background: rgba(127,127,127,.15); color: ${color("deep-purple")}; flex: none; }
        .titles { flex: 1; min-width: 0; }
        .title { font-size: 20px; font-weight: 600; color: var(--primary-text-color); }
        .sub { font-size: 14px; color: var(--secondary-text-color); }
        .round { width: 52px; height: 52px; border-radius: 50%; border: 1px solid var(--divider-color, #444);
                 background: rgba(127,127,127,.12); color: var(--primary-text-color); display: grid;
                 place-items: center; cursor: pointer; flex: none; -webkit-tap-highlight-color: transparent; }
        .round.on { background: ${color("red")}; border-color: transparent; color: #fff; }
        .round.stop.active { background: var(--primary-text-color); color: var(--card-background-color, #1c1c1c); }
        .gauge { position: relative; width: 100%; max-width: 340px; margin: 8px auto 0; touch-action: none; }
        svg { width: 100%; display: block; }
        .track { fill: none; stroke: rgba(127,127,127,.22); stroke-width: 14; stroke-linecap: round; }
        .fill { fill: none; stroke: ${color("deep-purple")}; stroke-width: 14; stroke-linecap: round; transition: stroke .3s; }
        .tick { stroke: var(--card-background-color, #1c1c1c); stroke-width: 1.5; }
        .handle { fill: none; stroke: #e8e8e8; stroke-width: 6; cursor: grab; }
        .hit { fill: none; stroke: transparent; stroke-width: 40; cursor: pointer; }
        /* 200x200 box around the arc centre; the svg itself is cropped to 200x172 */
        .center { position: absolute; top: 0; left: 0; right: 0; height: calc(100% * 200 / 172); display: flex; flex-direction: column; align-items: center;
                  justify-content: center; pointer-events: none; }
        .value { display: flex; align-items: flex-start; gap: 6px; color: var(--primary-text-color); }
        .num { font-size: 64px; font-weight: 700; line-height: 1; letter-spacing: -1px; }
        .unit { font-size: 18px; color: var(--secondary-text-color); margin-top: 8px; }
        .value ha-icon { --mdc-icon-size: 26px; color: var(--secondary-text-color); margin-top: 4px; }
        .target { margin-top: 8px; font-size: 15px; color: var(--secondary-text-color); min-height: 20px; }
        .pill { margin-top: 10px; padding: 6px 16px; border-radius: 999px; font-size: 15px; font-weight: 600;
                display: flex; align-items: center; gap: 6px; }
        .pill ha-icon { --mdc-icon-size: 18px; }
        .presets { display: grid; grid-template-columns: repeat(var(--n, 3), 1fr); gap: 10px; margin-top: 6px; }
        .preset { border: 1px solid var(--divider-color, #444); border-radius: 16px; padding: 12px; display: flex;
                  align-items: center; gap: 10px; cursor: pointer; min-width: 0; -webkit-tap-highlight-color: transparent;
                  background: rgba(127,127,127,.06); }
        .preset .ic { width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center; flex: none;
                      background: rgba(127,127,127,.15); color: var(--secondary-text-color); }
        .preset.active { border-color: var(--pc); }
        .preset.active .ic { background: color-mix(in srgb, var(--pc) 22%, transparent); color: var(--pc); }
        .preset .n { font-size: 15px; font-weight: 600; color: var(--primary-text-color); }
        .preset .s { font-size: 13px; color: var(--secondary-text-color); white-space: nowrap; overflow: hidden;
                     text-overflow: ellipsis; }
        .preset .t { min-width: 0; }
        .locked .preset, .locked .hit, .locked .handle { cursor: not-allowed; }
        .locked .preset { opacity: .5; }
        .foot { margin-top: 14px; text-align: center; font-size: 13px; color: var(--secondary-text-color); }
      </style>
      <ha-card>
        <div class="head">
          <div class="badge"><ha-icon icon="mdi:desk"></ha-icon></div>
          <div class="titles"><div class="title"></div><div class="sub"></div></div>
          <div class="round stop" title="Stop"><ha-icon icon="mdi:stop"></ha-icon></div>
          <div class="round lock" title="Lock"><ha-icon icon="mdi:lock-open-variant"></ha-icon></div>
        </div>
        <div class="gauge">
          <svg viewBox="0 0 200 172">
            <path class="track"></path><path class="fill"></path><g class="ticks"></g>
            <circle class="handle" r="9"></circle><path class="hit"></path>
          </svg>
          <div class="center">
            <div class="value"><span class="num">–</span><span class="unit">cm</span><ha-icon class="pi"></ha-icon></div>
            <div class="target"></div>
            <div class="pill"><ha-icon></ha-icon><span></span></div>
          </div>
        </div>
        <div class="presets"></div>
        <div class="foot"></div>
      </ha-card>`;
    const $ = (s) => this.shadowRoot.querySelector(s);
    this._el = {
      card: $("ha-card"), title: $(".title"), sub: $(".sub"), stop: $(".stop"), lock: $(".lock"),
      lockIcon: $(".lock ha-icon"), track: $(".track"), fill: $(".fill"), ticks: $(".ticks"), handle: $(".handle"),
      hit: $(".hit"), num: $(".num"), pi: $(".pi"), target: $(".target"), pill: $(".pill"),
      pillIcon: $(".pill ha-icon"), pillText: $(".pill span"), presets: $(".presets"), foot: $(".foot"), svg: $("svg"),
    };
    const e = this._el;
    e.track.setAttribute("d", arcPath(A0, A0 + SWEEP));
    e.hit.setAttribute("d", arcPath(A0, A0 + SWEEP));
    e.stop.addEventListener("click", () => this._call("button", "press", { entity_id: this._cfg.stop }));
    e.lock.addEventListener("click", () => this._call("switch", "toggle", { entity_id: this._cfg.lock }));
    // Drag along the arc (or tap on it) to pick a target height; released → number.set_value.
    const valueAt = (ev) => {
      const r = e.svg.getBoundingClientRect();
      const x = ((ev.clientX - r.left) / r.width) * 200 - CX, y = ((ev.clientY - r.top) / r.height) * 200 - CY;
      let d = (Math.atan2(y, x) * 180) / Math.PI;
      if (d < 0) d += 360;
      let rel = d - A0; if (rel < 0) rel += 360;
      if (rel > SWEEP) rel = rel - SWEEP < (360 - SWEEP) / 2 ? SWEEP : 0;
      const [lo, hi] = this._range();
      return Math.round((lo + (rel / SWEEP) * (hi - lo)) * 2) / 2;  // 0.5 cm steps
    };
    const down = (ev) => {
      if (this._locked()) return;
      ev.preventDefault();
      e.svg.setPointerCapture(ev.pointerId);
      this._drag = valueAt(ev);
      this._render();
    };
    const move = (ev) => { if (this._drag === null) return; this._drag = valueAt(ev); this._render(); };
    const up = () => {
      if (this._drag === null) return;
      const v = this._drag; this._drag = null;
      const h = this._num(this._cfg.height);
      if (h === null || Math.abs(v - h) >= 0.5) this._call("number", "set_value", { entity_id: this._cfg.target, value: v });
      this._render();
    };
    e.hit.addEventListener("pointerdown", down);
    e.handle.addEventListener("pointerdown", down);
    e.svg.addEventListener("pointermove", move);
    e.svg.addEventListener("pointerup", up);
    e.svg.addEventListener("pointercancel", () => { this._drag = null; this._render(); });
    this._presetSig = null;
    if (this._hass) this._render();
  }

  _locked() { const s = this._hass && this._hass.states[this._cfg.lock]; return !!s && s.state === "on"; }

  _render() {
    if (!this._el || !this._hass) return;
    const c = this._cfg, e = this._el;
    const h = this._num(c.height);
    const locked = this._locked();
    const moving = Date.now() < this._movingUntil;
    const postureState = (this._hass.states[c.posture] || {}).state;
    const standing = postureState === "standing";
    const [lo, hi] = this._range();

    e.card.classList.toggle("locked", locked);
    e.title.textContent = c.name;
    e.sub.textContent = c.subtitle || "";
    e.lock.classList.toggle("on", locked);
    e.lockIcon.setAttribute("icon", locked ? "mdi:lock" : "mdi:lock-open-variant");
    e.stop.classList.toggle("active", moving);

    // Gauge
    const shown = this._drag !== null ? this._drag : h;
    const deg = shown === null ? A0 : this._deg(shown);
    e.fill.setAttribute("d", deg - A0 < 0.5 ? "" : arcPath(A0, deg));
    e.fill.style.stroke = moving ? color("blue") : color("deep-purple");
    const [hx, hy] = pt(deg);
    e.handle.setAttribute("cx", hx.toFixed(2)); e.handle.setAttribute("cy", hy.toFixed(2));
    e.handle.style.display = shown === null ? "none" : "";
    e.num.textContent = shown === null ? "–" : shown.toFixed(1);
    e.pi.setAttribute("icon", standing ? "mdi:human-handsup" : "mdi:chair-rolling");
    e.target.textContent = this._drag !== null ? "release to move" : "";

    let pc, pi, pt_;
    if (locked) { pc = "red"; pi = "mdi:lock"; pt_ = "Locked"; }
    else if (moving) { pc = "blue"; pi = "mdi:swap-vertical"; pt_ = "Moving"; }
    else if (standing) { pc = "orange"; pi = "mdi:human-handsup"; pt_ = "Standing"; }
    else { pc = "green"; pi = "mdi:chair-rolling"; pt_ = "Sitting"; }
    e.pill.style.background = `color-mix(in srgb, ${color(pc)} 22%, transparent)`;
    e.pill.style.color = color(pc);
    e.pillIcon.setAttribute("icon", pi);
    e.pillText.textContent = pt_;

    // Preset ticks on the arc + preset buttons
    e.ticks.innerHTML = c.presets.map((p) => {
      const v = this._num(p.height);
      if (v === null || v < lo - 1 || v > hi + 1) return "";
      const [x, y] = pt(this._deg(v));
      return `<circle class="tick" cx="${x.toFixed(2)}" cy="${y.toFixed(2)}" r="4" fill="${color(p.color)}"></circle>`;
    }).join("");
    const psig = c.presets.map((p) => p.name).join("|");
    if (psig !== this._presetSig) {
      this._presetSig = psig;
      e.presets.style.setProperty("--n", c.presets.length);
      e.presets.innerHTML = c.presets.map((p, i) => `
        <div class="preset" data-i="${i}" style="--pc:${color(p.color)}">
          <div class="ic"><ha-icon icon="${p.icon || "mdi:bookmark"}"></ha-icon></div>
          <div class="t"><div class="n"></div><div class="s"></div></div>
        </div>`).join("");
      e.presets.querySelectorAll(".preset").forEach((el) => el.addEventListener("click", () => {
        if (this._locked()) return;
        this._call("button", "press", { entity_id: c.presets[+el.dataset.i].button });
      }));
    }
    e.presets.querySelectorAll(".preset").forEach((el) => {
      const p = c.presets[+el.dataset.i];
      const v = this._num(p.height);
      el.classList.toggle("active", !moving && v !== null && h !== null && Math.abs(h - v) < 1);
      el.querySelector(".n").textContent = p.name;
      const today = p.today && this._hass.states[p.today];
      el.querySelector(".s").textContent = today ? fmtDuration(today.state) : v === null ? "" : `${v.toFixed(1)} cm`;
    });
    e.foot.textContent = `${lo.toFixed(0)}–${hi.toFixed(0)} cm`;
  }
}

customElements.define("mittzon-desk-card", MittzonDeskCard);
window.customCards = window.customCards || [];
window.customCards.push({
  type: "mittzon-desk-card", name: "MITTZON Desk", preview: false,
  description: "Height gauge, presets, stop and lock for the IKEA MITTZON desk (ESPHome).",
});
console.info(`%c MITTZON-DESK-CARD %c ${VERSION} `, "background:#673ab7;color:#fff", "");
