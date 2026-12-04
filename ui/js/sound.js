// Short, quiet feedback sounds made with WebAudio (no audio files). Off unless enabled in settings.

let enabled = false;
let ctx = null;

export function setSoundEnabled(on) { enabled = Boolean(on); }

function tone(freq, start, dur, type = "sine", gain = 0.06) {
  const t0 = ctx.currentTime + start;
  const osc = ctx.createOscillator();
  const g = ctx.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(freq, t0);
  g.gain.setValueAtTime(0.0001, t0);
  g.gain.exponentialRampToValueAtTime(gain, t0 + 0.015);
  g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
  osc.connect(g).connect(ctx.destination);
  osc.start(t0);
  osc.stop(t0 + dur + 0.02);
}

const PATTERNS = {
  correct: [[660, 0, 0.12], [880, 0.09, 0.18]],
  wrong: [[220, 0, 0.22, "triangle", 0.05]],
  level: [[523, 0, 0.14], [659, 0.1, 0.14], [784, 0.2, 0.14], [1047, 0.3, 0.3]],
  done: [[587, 0, 0.12], [740, 0.1, 0.12], [880, 0.2, 0.28]],
  tick: [[1200, 0, 0.04, "square", 0.02]],
};

export function play(name) {
  if (!enabled || !PATTERNS[name]) return;
  try {
    ctx = ctx || new (window.AudioContext || window.webkitAudioContext)();
    if (ctx.state === "suspended") ctx.resume();
    for (const [f, s, d, type, gain] of PATTERNS[name]) tone(f, s, d, type, gain);
  } catch { /* audio is optional */ }
}
