// EMG mouse, no calibration. AI-assisted (18 Dec).
// A0 = biceps (click), A1 = inner forearm (right), A2 = outer forearm (left),
// A3 = side of shoulder, board B1 (up).
// Relax for 2 s after upload or reset. D2 to GND = armed.
#include <Mouse.h>

const uint8_t CH = 4;
const uint8_t PINS[CH] = {A0, A1, A2, A3};
const char *NAME[CH] = {"CLICK", "RIGHT", "LEFT", "UP"};

const float ON = 0.35f, OFF = 0.20f;  // fraction of that muscle's recent best squeeze
const float MIN_RISE[CH] = {40, 20, 40, 40};    // click, right, left, up: ignore anything smaller
const float MIN_PEAK[CH] = {120, 60, 120, 120};  // the size that counts as a full squeeze, at least
const float GAIN[CH] = {1.0f, 2.0f, 1.0f, 1.0f};  // click, right, left, up: raise a weak muscle
const float LEFT_SPEED = 4.0f;             // pixels per 10 ms: higher = faster
const float RIGHT_SPEED = 8.0f;            // pixels per 10 ms: higher = faster
const float UP_SPEED = 4.0f;               // pixels per 10 ms: higher = faster
const float MAX_PEAK[CH] = {600, 120, 600, 600}; // a spike cannot raise the "full squeeze" above this

float rest[CH], sm[CH], peak[CH];
float vx = 0, fx = 0, vy = 0, fy = 0;
int8_t active = -1;
uint8_t clickN = 0;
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
  float sum[CH] = {0};
  for (uint8_t n = 0; n < 200; ++n) {
    for (uint8_t i = 0; i < CH; ++i) sum[i] += readPin(PINS[i]);
    delay(10);
  }
  for (uint8_t i = 0; i < CH; ++i) { rest[i] = sum[i] / 200; sm[i] = 0; peak[i] = MIN_PEAK[i]; }
}

void loop() {
  static uint32_t tick = 0, printed = 0;
  if (millis() - tick < 10) return;
  tick = millis();

  float score[CH];
  for (uint8_t i = 0; i < CH; ++i) {
    const float raw = readPin(PINS[i]);
    const float v = raw > rest[i] ? raw - rest[i] : 0;
    sm[i] += 0.08f * (v * GAIN[i] - sm[i]);
    if (active < 0) rest[i] += (raw < rest[i] ? 0.02f : 0.0004f) * (raw - rest[i]);
    peak[i] = min(max(max(peak[i] * 0.9995f, sm[i]), MIN_PEAK[i]), MAX_PEAK[i]);   // forgets old squeezes slowly
    score[i] = sm[i] > MIN_RISE[i] ? sm[i] / peak[i] : 0;
  }
  // Curling right also stirs the left channel. So if the right reading is more than
  // 0.6 of the left one, you mean right; only a clearly bigger left channel means left.
  const bool meansRight = sm[1] > 0.6f * sm[2];
  if (meansRight) score[2] = 0;
  if (!meansRight || sm[1] <= 0.8f * sm[0]) score[1] = 0;   // biceps much bigger: not right

  // The muscle working hardest wins; the current one keeps control unless clearly beaten.
  int8_t best = -1;
  float top = 0;
  for (uint8_t i = 0; i < CH; ++i) {
    const float s = score[i] + (active == i ? 0.1f : 0);
    if (score[i] > (active == i ? OFF : ON) && s > top) { top = s; best = i; }
  }
  active = best;

  const bool armed = digitalRead(2) == LOW;
  clickN = (active == 0) ? (clickN < 255 ? clickN + 1 : 255) : 0;
  if (!held && clickN >= 4 && armed) { Mouse.press(MOUSE_LEFT); held = true; }
  if (held && (active != 0 || !armed)) { Mouse.release(MOUSE_LEFT); held = false; }

  float tx = 0, ty = 0;
  if (armed && active > 0) {
    const float u = constrain((score[active] - OFF) / (1.0f - OFF), 0.30f, 1.0f);
    if (active == 1) tx = u * RIGHT_SPEED;
    if (active == 2) tx = -u * LEFT_SPEED;
    if (active == 3) ty = -u * UP_SPEED;
  }
  vx += 0.08f * (tx - vx);
  vy += 0.08f * (ty - vy);
  if (!armed || active == 0) vx = fx = vy = fy = 0;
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
