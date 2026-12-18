// EMG mouse with guided calibration, 3 channels. AI-assisted (18 Dec).
// Put the three working channel outputs into A0, A1, A2 in ANY order: calibration learns which is which.
// It learns what each of your moves looks like on all three channels, then picks the closest one.
// D2 to GND = armed. Serial Monitor 115200: type c to calibrate, f / s = faster / slower.
#include <Mouse.h>

const uint8_t CH = 3;                  // working channels
const uint8_t PINS[CH] = {A0, A1, A2};
const uint8_t ACT = 3;                 // 3 = left, right, click.  4 adds up.  5 adds down.
const uint8_t KILL_PIN = 2;
const char *NAME[5] = {"LEFT", "RIGHT", "CLICK", "UP", "DOWN"};
float rest[CH], sm[CH], tpl[ACT][CH], len[ACT];
float speedMax = 2.5f;
float vx = 0, vy = 0, fx = 0, fy = 0;  // cursor velocity, and the part of a pixel not yet sent
const float ON = 0.45f, OFF = 0.22f;   // fraction of your calibration squeeze needed to start / stop
const float SIGNAL_SMOOTH = 0.08f;     // smaller = steadier but slower to react
const float MOVE_SMOOTH = 0.08f;       // smaller = softer start and stop
int8_t active = -1;
uint8_t clickN = 0;
bool ready = false, held = false;

float readPin(uint8_t p) {
  analogRead(p);
  long s = 0;
  for (uint8_t i = 0; i < 8; ++i) s += analogRead(p);
  return s / 8.0f;
}

void releaseAll() {
  if (held) Mouse.release(MOUSE_LEFT);
  held = false; active = -1; clickN = 0; vx = vy = fx = fy = 0;
}

// Average all channels over the last 2 s of a 3 s hold.
void record(float *out) {
  float sum[CH] = {0};
  int n = 0;
  const uint32_t t0 = millis();
  while (millis() - t0 < 3000) {
    for (uint8_t i = 0; i < CH; ++i) {
      const float v = readPin(PINS[i]);
      if (millis() - t0 > 1000) sum[i] += v;
    }
    if (millis() - t0 > 1000) ++n;
    delay(10);
  }
  for (uint8_t i = 0; i < CH; ++i) out[i] = sum[i] / n;
}

void countdown(const char *what) {
  Serial.print(F("\nGet ready: ")); Serial.println(what);
  delay(2500);
  Serial.println(F("  NOW, and hold..."));
}

void calibrate() {
  releaseAll();
  ready = false;
  countdown("RELAX completely");
  record(rest);
  for (uint8_t a = 0; a < ACT; ++a) {
    countdown(NAME[a]);
    float got[CH];
    record(got);
    float q = 0;
    for (uint8_t i = 0; i < CH; ++i) { tpl[a][i] = got[i] > rest[i] ? got[i] - rest[i] : 0; q += tpl[a][i] * tpl[a][i]; }
    len[a] = sqrt(q);
    Serial.print(F("  learned "));
    for (uint8_t i = 0; i < CH; ++i) { Serial.print(tpl[a][i], 0); Serial.print(' '); }
    Serial.println(len[a] < 20 ? F(" <- TOO WEAK: move or re-stick those pads, then type c again") : F(" ok"));
    Serial.println(F("  relax"));
  }
  for (uint8_t a = 0; a < ACT; ++a)
    for (uint8_t b = a + 1; b < ACT; ++b) {
      float dot = 0;
      for (uint8_t i = 0; i < CH; ++i) dot += tpl[a][i] * tpl[b][i];
      if (len[a] > 0 && len[b] > 0 && dot / (len[a] * len[b]) > 0.97f) {
        Serial.print(F("WARNING: these look the same: ")); Serial.print(NAME[a]);
        Serial.print(F(" and ")); Serial.println(NAME[b]);
      }
    }
  for (uint8_t i = 0; i < CH; ++i) sm[i] = 0;
  ready = true;
  Serial.println(F("\nDONE. Shunt D2 to GND to move."));
}

void setup() {
  Serial.begin(115200);
  pinMode(KILL_PIN, INPUT_PULLUP);
  Mouse.begin();
  delay(2000);
  Serial.println(F("Type c to calibrate."));
}

void loop() {
  if (Serial.available()) {
    const char c = Serial.read();
    if (c == 'c') calibrate();
    if (c == 'f' && speedMax < 8) speedMax += 0.5f;
    if (c == 's' && speedMax > 0.5f) speedMax -= 0.5f;
  }
  if (!ready) return;

  static uint32_t tick = 0, printed = 0;
  if (millis() - tick < 10) return;
  tick = millis();

  float q = 0;
  for (uint8_t i = 0; i < CH; ++i) {
    const float raw = readPin(PINS[i]);
    const float v = raw > rest[i] ? raw - rest[i] : 0;
    sm[i] += SIGNAL_SMOOTH * (v - sm[i]);
    q += sm[i] * sm[i];
    // Follow slow drift of the resting level, only while nothing is active.
    if (active < 0) rest[i] += (raw < rest[i] ? 0.02f : 0.0004f) * (raw - rest[i]);
  }
  const float mag = sqrt(q);

  // Which of the learned patterns does the signal point towards, and how strongly?
  int8_t best = -1;
  float bestCos = 0.8f, level = 0;
  for (uint8_t a = 0; a < ACT; ++a) {
    if (len[a] < 20 || mag < 12) continue;
    float dot = 0;
    for (uint8_t i = 0; i < CH; ++i) dot += sm[i] * tpl[a][i];
    const float cs = dot / (mag * len[a]);
    const float lv = mag / len[a];
    if (cs > bestCos && lv > (active == a ? OFF : ON)) { bestCos = cs; best = a; level = lv; }
  }
  active = best;

  const bool armed = digitalRead(KILL_PIN) == LOW;
  clickN = (active == 2) ? (clickN < 255 ? clickN + 1 : 255) : 0;
  if (!held && clickN >= 4 && armed) { Mouse.press(MOUSE_LEFT); held = true; }
  if (held && (active != 2 || !armed)) { Mouse.release(MOUSE_LEFT); held = false; }

  float tx = 0, ty = 0;                                   // the velocity we are heading for
  if (armed && active >= 0 && active != 2) {
    const float u = constrain((level - OFF) / (1.0f - OFF), 0.15f, 1.0f) * speedMax;
    if (active == 0) tx = -u;
    if (active == 1) tx = u;
    if (active == 3) ty = -u;
    if (active == 4) ty = u;
  }
  vx += MOVE_SMOOTH * (tx - vx);                          // glide towards it instead of jumping
  vy += MOVE_SMOOTH * (ty - vy);
  if (!armed || active == 2) vx = vy = fx = fy = 0;       // stop dead to click or disarm
  fx += vx; fy += vy;
  const int dx = (int)fx, dy = (int)fy;
  fx -= dx; fy -= dy;
  if (dx || dy) Mouse.move(dx, dy, 0);

  if (millis() - printed > 250) {
    printed = millis();
    for (uint8_t i = 0; i < CH; ++i) { Serial.print(sm[i], 0); Serial.print(' '); }
    Serial.print(F("-> ")); Serial.print(active < 0 ? "--" : NAME[active]);
    Serial.println(armed ? F("") : F("  (not armed)"));
  }
}
