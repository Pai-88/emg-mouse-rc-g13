// EMG mouse, 5 channels, no calibration. AI-assisted (18 Dec).
// Relax for 2 s after upload or reset. D2 to GND = armed.
#include <Mouse.h>

// ================= TUNE THESE =================
//                      A0      A1      A2      A3      A4
//                     CLICK   RIGHT   LEFT    UP      DOWN
const bool  USE[5]      = {1,      1,      1,      1,      1};     // 0 = switch a channel off
const float GAIN[5]     = {1.0,    2.0,    1.0,    1.0,    2.5};   // higher = easier to trigger
const float MIN_RISE[5] = {40,     20,     40,     40,     20};    // higher = ignores more noise
const float MIN_PEAK[5] = {120,    30,     120,    120,     60};   // lower = faster
const float MAX_PEAK[5] = {600,    90,    600,    600,    120};   // limit after a spike
const float CURSOR_SPEED[5] = {0,      22.0,    12.0,    10.0,    10.0};   // cursor speed
const float ON = 0.35;       // how hard to squeeze to start
const float OFF = 0.20;      // lower = holds on longer (keep below ON)
const float SMOOTH = 0.08;   // higher = snappier, lower = smoother
const float RIGHT_BIAS = 0.6;  // lower if right drifts left, higher if left goes right
const float MAX_HOLD = 4.0;  // seconds on non-stop before it is treated as stuck and re-zeroed
// ==============================================

const uint8_t PINS[5] = {A0, A1, A2, A3, A4};
const char *NAME[5] = {"CLICK", "RIGHT", "LEFT", "UP", "DOWN"};
float rest[5], sm[5], peak[5];
float vx = 0, fx = 0, vy = 0, fy = 0;
int8_t active = -1;
uint8_t clickN = 0;
uint16_t onFor = 0;          // ticks the same channel has stayed on
bool held = false;

float readPin(uint8_t p) {
  analogRead(p);
  long s = 0;
  for (uint8_t i = 0; i < 8; ++i) s += analogRead(p);
  return s / 8.0f;
}

void setup() {
  Serial.begin(115200);
  pinMode(2, INPUT_PULLUP);
  Mouse.begin();
  float sum[5] = {0};
  for (uint8_t n = 0; n < 200; ++n) {
    for (uint8_t i = 0; i < 5; ++i) sum[i] += readPin(PINS[i]);
    delay(10);
  }
  for (uint8_t i = 0; i < 5; ++i) { rest[i] = sum[i] / 200; sm[i] = 0; peak[i] = MIN_PEAK[i]; }
}

void loop() {
  static uint32_t tick = 0, printed = 0;
  if (millis() - tick < 10) return;
  tick = millis();

  float score[5];
  for (uint8_t i = 0; i < 5; ++i) {
    const float raw = readPin(PINS[i]);
    const float v = (USE[i] && raw > rest[i]) ? raw - rest[i] : 0;
    sm[i] += 0.08f * (v * GAIN[i] - sm[i]);
    if (active < 0) rest[i] += (raw < rest[i] ? 0.02f : 0.0004f) * (raw - rest[i]);
    if (i == active && onFor > MAX_HOLD * 100) rest[i] += 0.01f * (raw - rest[i]);
    peak[i] = min(max(max(peak[i] * 0.9995f, sm[i]), MIN_PEAK[i]), MAX_PEAK[i]);
    score[i] = sm[i] > MIN_RISE[i] ? sm[i] / peak[i] : 0;
  }
  // Curling right also stirs the left channel.
  const bool meansRight = sm[1] > RIGHT_BIAS * sm[2];
  if (meansRight) score[2] = 0;
  if (!meansRight || sm[1] <= 0.8f * sm[0]) score[1] = 0;

  // The muscle working hardest wins; the current one keeps control unless clearly beaten.
  int8_t best = -1;
  float top = 0;
  for (uint8_t i = 0; i < 5; ++i) {
    const float s = score[i] + (active == i ? 0.1f : 0);
    if (score[i] > (active == i ? OFF : ON) && s > top) { top = s; best = i; }
  }
  if (best >= 0 && best == active) { if (onFor < 60000) ++onFor; }
  else onFor = 0;
  active = best;

  const bool armed = digitalRead(2) == LOW;
  clickN = (active == 0) ? (clickN < 255 ? clickN + 1 : 255) : 0;
  if (!held && clickN >= 4 && armed) { Mouse.press(MOUSE_LEFT); held = true; }
  if (held && (active != 0 || !armed)) { Mouse.release(MOUSE_LEFT); held = false; }

  float tx = 0, ty = 0;
  if (armed && active > 0) {
    const float u = constrain((score[active] - OFF) / (1.0f - OFF), 0.30f, 1.0f) * CURSOR_SPEED[active];
    if (active == 1) tx = u;
    if (active == 2) tx = -u;
    if (active == 3) ty = -u;
    if (active == 4) ty = u;
  }
  vx += SMOOTH * (tx - vx);
  vy += SMOOTH * (ty - vy);
  if (!armed || active == 0) vx = fx = vy = fy = 0;
  fx += vx; fy += vy;
  const int dx = (int)fx, dy = (int)fy;
  fx -= dx; fy -= dy;
  if (dx || dy) Mouse.move(dx, dy, 0);

  if (millis() - printed > 250) {
    printed = millis();
    for (uint8_t i = 0; i < 5; ++i) { Serial.print(sm[i], 0); Serial.print(' '); }
    Serial.print(F("-> ")); Serial.print(active < 0 ? "--" : NAME[active]);
    Serial.println(armed ? F("") : F("  (not armed)"));
  }
}
