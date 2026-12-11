"""Side-view animated car for the dashboard's Simulation tab (plain SVG + CSS + a tiny JS loop).

Everything that depends on the latest reading is computed by pure functions here
(`compute_state`, `css_vars`) so it can be unit-tested. The markup structure never changes between
refreshes: only CSS custom properties, state classes and text nodes do. That keeps the DOM nodes (and
therefore CSS animations) alive across the dashboard's 2-second refresh. Continuous motion (wheel
rotation, parallax) is driven by `SCENE_JS`, which reads `--speed` from the scene element."""
import html
import math
from urllib.parse import quote


def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


# ---------------------------------------------------------------- pure logic (unit-tested)

def headlight_level(battery_v: float) -> float:
    """Light output 0..1: full above 12.0 V, dimmed 11.5-12.0 V, very dark below 11.5 V."""
    if battery_v > 12.0:
        return 1.0
    if battery_v >= 11.5:
        return round(0.6 + 0.4 * (battery_v - 11.5) / 0.5, 3)
    return 0.2


def engine_state(coolant_c: float, coolant_max: float = 110.0, warn_from: float = 100.0) -> str:
    """<100 ok (green), 100-110 warn (orange), >110 bad (red)."""
    return "bad" if coolant_c > coolant_max else "warn" if coolant_c >= warn_from else "ok"


def battery_state(battery_v: float, battery_min: float = 11.5, warn_to: float = 12.0) -> str:
    return "bad" if battery_v < battery_min else "warn" if battery_v <= warn_to else "ok"


def shake_px(rpm: float) -> float:
    """Engine vibration amplitude in px: none when the engine is off, growing with rpm."""
    if rpm <= 0:
        return 0.0
    return round(0.4 + 1.6 * _clamp((rpm - 800) / 2200), 2)


def smoke_level(rpm: float) -> float:
    """Exhaust smoke opacity 0..~0.5, rising with rpm."""
    if rpm <= 0:
        return 0.0
    return round(0.12 + 0.35 * _clamp((rpm - 800) / 2200), 3)


def steam_level(coolant_c: float, coolant_max: float = 110.0) -> float:
    """Steam over the hood: only above the overheating threshold, stronger the hotter it gets."""
    if coolant_c <= coolant_max:
        return 0.0
    return round(_clamp(0.45 + (coolant_c - coolant_max) / 16), 3)


def compute_state(reading: dict, active_faults=(), coolant_max: float = 110.0, battery_min: float = 11.5) -> dict:
    """All values the scene needs, derived from the latest reading and the active faults."""
    rpm, speed = float(reading["rpm"]), float(reading["speed_kmh"])
    temp, batt = float(reading["coolant_temp_c"]), float(reading["battery_v"])
    light = headlight_level(batt)
    return {
        "rpm": rpm, "speed": speed, "temp": temp, "battery": batt,
        "temp_state": engine_state(temp, coolant_max),
        "batt_state": battery_state(batt, battery_min),
        "coolant_bad": temp > coolant_max,
        "battery_bad": batt < battery_min,
        "shake": shake_px(rpm), "smoke": smoke_level(rpm), "steam": steam_level(temp, coolant_max),
        "head": light, "tail": light,
        "temp_pct": round(_clamp((temp - 60.0) / 70.0), 3),
        "fault": bool(active_faults),
    }


def css_vars(s: dict) -> str:
    """Inline style (CSS custom properties) for the scene element."""
    return (f"--speed:{s['speed']:.1f};--rpm:{s['rpm']:.0f};--temp:{s['temp']:.1f};--battery:{s['battery']:.2f};"
            f"--shake:{s['shake']}px;--smoke:{s['smoke']};--steam:{s['steam']};--head:{s['head']};"
            f"--tail:{s['tail']};--temp-pct:{s['temp_pct']}")


def scene_classes(s: dict) -> str:
    return " ".join(["sim-scene", f"t-{s['temp_state']}", f"b-{s['batt_state']}",
                     "fault" if s["fault"] else "calm", "flicker" if s["battery_bad"] else ""]).strip()


# ---------------------------------------------------------------- markup

def _tile(svg: str) -> str:
    return 'url("data:image/svg+xml,' + quote(svg, safe="/:=' ,") + '")'


_MOUNT = _tile("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 600 200' preserveAspectRatio='none'>"
               "<polygon fill='#1d2942' points='0,200 0,130 70,70 140,115 230,35 330,120 410,75 490,125 560,60 600,95 600,200'/>"
               "<polygon fill='#27375a' points='230,35 205,62 225,55 240,70 255,55'/>"
               "<polygon fill='#27375a' points='560,60 540,82 555,76 565,88 580,76'/></svg>")
_CITY = _tile("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 400 120' preserveAspectRatio='none'>"
              "<g fill='#141b2c'><rect x='0' y='60' width='40' height='60'/><rect x='46' y='30' width='34' height='90'/>"
              "<rect x='86' y='70' width='50' height='50'/><rect x='142' y='15' width='30' height='105'/>"
              "<rect x='178' y='50' width='44' height='70'/><rect x='228' y='80' width='36' height='40'/>"
              "<rect x='270' y='35' width='38' height='85'/><rect x='314' y='62' width='42' height='58'/>"
              "<rect x='362' y='45' width='38' height='75'/></g>"
              "<g fill='#f6c85f' opacity='.55'><rect x='54' y='42' width='5' height='6'/><rect x='66' y='62' width='5' height='6'/>"
              "<rect x='150' y='30' width='5' height='6'/><rect x='150' y='60' width='5' height='6'/>"
              "<rect x='190' y='66' width='5' height='6'/><rect x='278' y='50' width='5' height='6'/>"
              "<rect x='290' y='78' width='5' height='6'/><rect x='372' y='62' width='5' height='6'/></g></svg>")

SCENE_CSS = """
<style>
.sim-wrap { container-type: inline-size; }
.sim-scene { position:relative; width:100%; aspect-ratio:900/380; overflow:hidden; border-radius:14px; border:1px solid #2b3345;
  background:#0b1224; --c-engine:#22c55e; --c-batt:#22c55e; transition: border-color .6s; }
.sim-scene.fault { border-color:#ef4444; }
.sim-scene.t-ok { --c-engine:#22c55e; } .sim-scene.t-warn { --c-engine:#f59e0b; } .sim-scene.t-bad { --c-engine:#ef4444; }
.sim-scene.b-ok { --c-batt:#22c55e; } .sim-scene.b-warn { --c-batt:#f59e0b; } .sim-scene.b-bad { --c-batt:#ef4444; }
.sim-scene .l-sky { position:absolute; inset:0; background:linear-gradient(#0a1020 0%, #16233f 55%, #2a3a63 74%); }
.sim-scene .l-mount { position:absolute; left:0; right:0; bottom:26.3%; height:40%; background-image:__MOUNT__; background-repeat:repeat-x; background-size:auto 100%; background-position:0 100%; }
.sim-scene .l-city { position:absolute; left:0; right:0; bottom:26.3%; height:20%; background-image:__CITY__; background-repeat:repeat-x; background-size:auto 100%; background-position:0 100%; }
.sim-scene .l-ground { position:absolute; left:0; right:0; bottom:0; height:26.3%; background:linear-gradient(#2a3042,#181d29); border-top:3px solid #3b445c; }
.sim-scene .l-dash { position:absolute; left:0; right:0; top:58%; height:5%; background-image:repeating-linear-gradient(90deg,#dbe4f0 0 46px,transparent 46px 110px); background-size:110px 100%; opacity:.85; }
.sim-scene .l-glow { position:absolute; inset:0; pointer-events:none; opacity:0; transition:opacity .6s; box-shadow:inset 0 0 70px 6px rgba(239,68,68,.65); }
.sim-scene.fault .l-glow { opacity:1; animation: sim-glow 1.6s ease-in-out infinite alternate; }
@keyframes sim-glow { from { box-shadow:inset 0 0 40px 2px rgba(239,68,68,.35); } to { box-shadow:inset 0 0 85px 10px rgba(239,68,68,.75); } }
.sim-scene .car-svg { position:absolute; inset:0; width:100%; height:100%; }
.sim-scene .ok-badge { position:absolute; left:2.5%; top:4%; padding:.35em .9em; border-radius:999px; font-weight:700; font-size:clamp(11px,1.9cqw,17px);
  background:rgba(34,197,94,.16); border:1px solid #22c55e; color:#4ade80; transition:opacity .5s; }
.sim-scene.fault .ok-badge { opacity:0; }
.sim-scene .bubble { position:absolute; left:46.7%; top:4%; transform:translateX(-50%); max-width:52%; padding:.55em 1em; border-radius:12px;
  background:rgba(127,29,29,.94); border:1px solid #ef4444; color:#fecaca; font-weight:700; font-size:clamp(11px,1.9cqw,17px); line-height:1.35;
  text-align:center; opacity:0; transition:opacity .5s; pointer-events:none; box-shadow:0 0 18px rgba(239,68,68,.5); }
.sim-scene .bubble::after { content:""; position:absolute; left:50%; bottom:-8px; width:14px; height:14px; margin-left:-7px; transform:rotate(45deg);
  background:rgba(127,29,29,.94); border-right:1px solid #ef4444; border-bottom:1px solid #ef4444; }
.sim-scene.fault .bubble { opacity:1; }
.sim-scene .bubble div { white-space:nowrap; }
/* car parts */
.car-svg .car-shake { animation: sim-shake .16s linear infinite; }
@keyframes sim-shake { 0%,100% { transform:translate(0,0); } 25% { transform:translate(var(--shake),calc(var(--shake) * -.5)); } 50% { transform:translate(0,0); } 75% { transform:translate(calc(var(--shake) * -1),calc(var(--shake) * .5)); } }
.car-svg .wheel { transform-box:fill-box; transform-origin:center; }
.car-svg .bay { fill:var(--c-engine); opacity:.38; transition:fill .8s; }
.car-svg .eng-icon { stroke:var(--c-engine); fill:none; stroke-width:1.7; stroke-linejoin:round; stroke-linecap:round; transition:stroke .8s; }
.sim-scene.t-bad .hood { animation: sim-hood .11s linear infinite; }
@keyframes sim-hood { 0%,100% { transform:translateY(0); } 50% { transform:translateY(-1.6px); } }
.car-svg .thermo-fill { fill:var(--c-engine); transform-box:fill-box; transform-origin:50% 100%; transform:scaleY(var(--temp-pct)); transition:transform .8s, fill .8s; }
.car-svg .thermo-bulb { fill:var(--c-engine); transition:fill .8s; }
.car-svg .thermo-track { fill:#0b1224; stroke:#64748b; stroke-width:1.2; }
.car-svg .thermo-val { fill:#e2e8f0; font-size:12px; font-weight:700; }
.car-svg .beam { opacity:var(--head); transition:opacity .8s; }
.car-svg .headlamp { fill:#fef3c7; opacity:calc(.25 + var(--head) * .75); transition:opacity .8s; }
.car-svg .taillamp { fill:#ef4444; opacity:calc(.2 + var(--tail) * .8); transition:opacity .8s; }
.sim-scene.flicker .beam, .sim-scene.flicker .headlamp, .sim-scene.flicker .taillamp { animation: sim-flicker 1.1s steps(1,end) infinite; }
@keyframes sim-flicker { 0% { opacity:.28; } 12% { opacity:.05; } 30% { opacity:.22; } 52% { opacity:.02; } 70% { opacity:.3; } 85% { opacity:.08; } 100% { opacity:.2; } }
.car-svg .smoke { opacity:var(--smoke); transition:opacity .8s; }
.car-svg .puff { fill:#cbd5e1; transform-box:fill-box; transform-origin:center; animation: sim-puff 2.2s ease-out infinite; }
.car-svg .puff:nth-child(2) { animation-delay:.73s; } .car-svg .puff:nth-child(3) { animation-delay:1.46s; }
@keyframes sim-puff { 0% { transform:translate(0,0) scale(.4); opacity:.9; } 100% { transform:translate(-55px,-26px) scale(1.7); opacity:0; } }
.car-svg .steam { opacity:var(--steam); transition:opacity .8s; }
.car-svg .steam-puff { fill:#e2e8f0; transform-box:fill-box; transform-origin:center; animation: sim-steam 2s ease-out infinite; }
.car-svg .steam-puff:nth-child(2) { animation-delay:.5s; } .car-svg .steam-puff:nth-child(3) { animation-delay:1s; } .car-svg .steam-puff:nth-child(4) { animation-delay:1.5s; }
@keyframes sim-steam { 0% { transform:translate(0,0) scale(.5); opacity:.85; } 100% { transform:translate(10px,-62px) scale(2); opacity:0; } }
.car-svg .battery-icon rect, .car-svg .battery-icon path { stroke:var(--c-batt); transition:stroke .8s, fill .8s; }
.car-svg .battery-icon .b-fill { fill:var(--c-batt); opacity:.35; }
.sim-scene.b-bad .battery-icon { animation: sim-blink .9s ease-in-out infinite; }
@keyframes sim-blink { 0%,100% { opacity:1; } 50% { opacity:.15; } }
/* sensor chips */
.car-svg .chip rect { fill:rgba(12,18,32,.88); stroke:#3b82f6; stroke-width:1.4; transition:stroke .5s; }
.car-svg .chip .cl { fill:#94a3b8; font-size:11px; }
.car-svg .chip .cv { fill:#f1f5f9; font-size:19px; font-weight:700; transition:fill .5s; }
.car-svg .chip .cv tspan { font-size:11px; font-weight:500; fill:#94a3b8; }
.car-svg .chip.bad rect { stroke:#ef4444; fill:rgba(69,10,10,.88); }
.car-svg .chip.bad .cv { fill:#fca5a5; }
.car-svg .conn { fill:none; stroke:#64748b; stroke-width:1.3; stroke-dasharray:5 4; transition:stroke .5s; }
.car-svg .conn.bad { stroke:#ef4444; }
.car-svg .dot { fill:#64748b; } .car-svg .dot.bad { fill:#ef4444; }
</style>
"""
SCENE_CSS = SCENE_CSS.replace("__MOUNT__", _MOUNT).replace("__CITY__", _CITY)

SCENE_JS = """
<script>
(function () {
  if (window.__ecuSim) return;                       // one animation loop per page
  var st = { speed: 0, wheelTotal: 0, roadX: 0, cityX: 0, mountX: 0, frames: 0 };
  window.__ecuSim = { state: st };
  var last = performance.now();
  function frame(now) {
    var dt = Math.min(0.1, (now - last) / 1000); last = now;
    var scene = document.querySelector('.sim-scene');
    if (scene) {
      var target = parseFloat(getComputedStyle(scene).getPropertyValue('--speed')) || 0;
      if (target < 0.5) target = 0;                  // standing still: the whole scene stops
      st.speed += (target - st.speed) * Math.min(1, dt * 2.5);   // smooth acceleration
      if (target === 0 && st.speed < 0.05) st.speed = 0;
      var k = scene.clientWidth / 900;
      st.wheelTotal += st.speed * 6 * dt;            // degrees: 6 deg/s per km/h
      st.roadX -= st.speed * 6 * k * dt;
      st.cityX -= st.speed * 6 * k * 0.35 * dt;
      st.mountX -= st.speed * 6 * k * 0.12 * dt;
      var deg = (st.wheelTotal % 360).toFixed(2) + 'deg';
      var wheels = scene.querySelectorAll('.wheel');
      for (var i = 0; i < wheels.length; i++) wheels[i].style.transform = 'rotate(' + deg + ')';
      var m = scene.querySelector('.l-mount'), c = scene.querySelector('.l-city'), r = scene.querySelector('.l-dash');
      if (m) m.style.backgroundPositionX = st.mountX.toFixed(1) + 'px';
      if (c) c.style.backgroundPositionX = st.cityX.toFixed(1) + 'px';
      if (r) r.style.backgroundPositionX = st.roadX.toFixed(1) + 'px';
    }
    st.frames++;
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
})();
</script>
"""


def _chip(x, y, cls, label, value, unit):
    return (f'<g class="chip {cls}"><rect x="{x}" y="{y}" width="150" height="46" rx="10"/>'
            f'<text class="cl" x="{x + 12}" y="{y + 17}">{html.escape(label)}</text>'
            f'<text class="cv" x="{x + 12}" y="{y + 38}">{html.escape(value)}<tspan> {html.escape(unit)}</tspan></text></g>')


def _conn(cls, x1, y1, x2, y2):
    return f'<path class="conn {cls}" d="M{x1} {y1} L{x2} {y2}"/><circle class="dot {cls}" cx="{x2}" cy="{y2}" r="3.5"/>'


def _wheel(cx, cy):
    spokes = "".join(f'<line x1="0" y1="0" x2="{16 * math.cos(a):.1f}" y2="{16 * math.sin(a):.1f}"/>'
                     for a in [i * 2 * 3.14159265 / 5 for i in range(5)])
    return (f'<g transform="translate({cx} {cy})"><g class="wheel"><circle r="28" fill="#0f1420"/><circle r="22" fill="#1e2536"/>'
            f'<circle r="18" fill="#9aa7bd"/><circle r="14.5" fill="#6b778f"/><g stroke="#e5ecf7" stroke-width="3.2" stroke-linecap="round">{spokes}</g>'
            f'<circle r="4.5" fill="#e5ecf7"/><circle cx="0" cy="-22.5" r="1.8" fill="#9aa7bd"/></g></g>')


def render_scene(s: dict, labels: dict, fault_lines: list[str], ok_text: str) -> str:
    """Scene markup. `labels`: rpm/speed/coolant/battery names and units; `fault_lines`: bubble lines (already translated)."""
    e = html.escape
    bubble = "".join(f"<div>⚠ {e(line)}</div>" for line in fault_lines)
    c_cls = "bad" if s["coolant_bad"] else ""
    b_cls = "bad" if s["battery_bad"] else ""
    svg = f"""<svg class="car-svg" viewBox="0 0 900 380" preserveAspectRatio="xMidYMid meet" xmlns="http://www.w3.org/2000/svg">
<defs>
<linearGradient id="gBody" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6d8ad0"/><stop offset=".55" stop-color="#3d5aa6"/><stop offset="1" stop-color="#26356a"/></linearGradient>
<linearGradient id="gGlass" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#bfe3ff" stop-opacity=".9"/><stop offset="1" stop-color="#4a79b8" stop-opacity=".85"/></linearGradient>
<linearGradient id="gBeam" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fde68a" stop-opacity=".8"/><stop offset="1" stop-color="#fde68a" stop-opacity="0"/></linearGradient>
</defs>
<g class="car-wrap" transform="translate(250 110)"><g class="car-shake">
<g class="beam"><polygon points="330,104 450,70 450,150 330,118" fill="url(#gBeam)"/></g>
<g class="smoke"><circle class="puff" cx="0" cy="132" r="7"/><circle class="puff" cx="0" cy="132" r="7"/><circle class="puff" cx="0" cy="132" r="7"/></g>
<rect x="-6" y="130" width="16" height="6" rx="2" fill="#7b869c"/>
<path class="body" fill="url(#gBody)" stroke="#1b2548" stroke-width="2" d="M12 140 L12 108 Q12 97 26 94 L72 88 L108 52 Q114 46 126 46 L208 46 Q224 46 234 57 L262 90 L318 98 Q334 101 336 113 L336 140 Z"/>
<path d="M12 128 L336 128" stroke="#1b2548" stroke-opacity=".55" stroke-width="2" fill="none"/>
<path d="M16 100 L66 93" stroke="#a9bcf0" stroke-opacity=".55" stroke-width="2" fill="none"/>
<g class="windows"><path fill="url(#gGlass)" stroke="#1b2548" stroke-width="1.6" d="M82 86 L112 55 Q116 52 124 52 L150 52 L150 86 Z"/>
<path fill="url(#gGlass)" stroke="#1b2548" stroke-width="1.6" d="M160 86 L160 52 L205 52 Q214 52 221 60 L246 86 Z"/></g>
<path d="M155 52 L155 128" stroke="#1b2548" stroke-width="1.8" fill="none"/>
<rect x="164" y="96" width="14" height="4" rx="2" fill="#c7d4f5"/><rect x="118" y="96" width="14" height="4" rx="2" fill="#c7d4f5"/>
<path d="M232 66 L248 70 L246 78 L234 74 Z" fill="#26356a" stroke="#1b2548" stroke-width="1.2"/>
<circle cx="88" cy="140" r="37" fill="#0b0f19"/><circle cx="262" cy="140" r="37" fill="#0b0f19"/>
<g class="hood"><path class="bay" d="M262 95 L318 100 Q330 102 333 113 L333 127 L262 127 Z"/>
<path d="M262 92 L318 99" stroke="#c7d4f5" stroke-opacity=".6" stroke-width="1.4" fill="none"/>
<g class="eng-icon" transform="translate(266 104)"><path d="M3 6 H8 V2 H20 V6 H25 L29 10 V19 H3 Z"/><path d="M12 2 V-1 H16 V2"/><circle cx="16" cy="13" r="3"/><path d="M29 12 H33 M0 9 V16"/></g></g>
<g class="battery-icon" transform="translate(150 114)"><rect class="b-fill" x="0" y="3" width="40" height="17" rx="3" stroke-width="1.8"/><rect x="6" y="0" width="7" height="3" stroke-width="1.4" fill="none"/><rect x="27" y="0" width="7" height="3" stroke-width="1.4" fill="none"/><path d="M8 11.5 H14 M11 8.5 V14.5 M26 11.5 H32" stroke-width="1.8" fill="none" stroke-linecap="round"/></g>
<rect class="taillamp" x="8" y="97" width="9" height="15" rx="2"/>
<rect class="headlamp" x="326" y="102" width="10" height="14" rx="3"/>
<rect x="300" y="132" width="36" height="8" rx="3" fill="#202a4f"/><rect x="12" y="132" width="40" height="8" rx="3" fill="#202a4f"/>
<g class="thermo"><rect class="thermo-track" x="270" y="22" width="10" height="62" rx="5"/><rect class="thermo-fill" x="272.2" y="24" width="5.6" height="58" rx="2.8"/><circle class="thermo-bulb" cx="275" cy="87" r="7"/>
<text class="thermo-val" x="275" y="14" text-anchor="middle">{s['temp']:.1f} {e(labels['c'])}</text></g>
<g class="steam"><circle class="steam-puff" cx="304" cy="94" r="7"/><circle class="steam-puff" cx="318" cy="94" r="8"/><circle class="steam-puff" cx="310" cy="94" r="6"/><circle class="steam-puff" cx="324" cy="96" r="7"/></g>
</g></g>
<g transform="translate(250 110)"><g class="car-shake">{_wheel(88, 140)}{_wheel(262, 140)}</g></g>
{_conn(c_cls, 700, 49, 540, 128)}{_conn("", 700, 123, 560, 214)}{_conn(b_cls, 425, 300, 421, 249)}{_conn("", 240, 322, 336, 276)}
{_chip(700, 26, c_cls, labels['coolant'], f"{s['temp']:.1f}", labels['c'])}
{_chip(700, 100, "", labels['rpm'], f"{s['rpm']:.0f}", labels['rpm_u'])}
{_chip(90, 300, "", labels['speed'], f"{s['speed']:.0f}", labels['kmh'])}
{_chip(350, 300, b_cls, labels['battery'], f"{s['battery']:.2f}", labels['v'])}
</svg>"""
    return (f'<div class="sim-wrap"><div class="{scene_classes(s)}" style="{css_vars(s)}">'
            '<div class="l-sky"></div><div class="l-mount"></div><div class="l-city"></div>'
            '<div class="l-ground"><div class="l-dash"></div></div><div class="l-glow"></div>'
            f'<div class="ok-badge">✓ {e(ok_text)}</div><div class="bubble">{bubble}</div>{svg}</div></div>')
