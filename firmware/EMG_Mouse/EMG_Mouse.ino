// EMG mouse, SIMPLE version for demo. A0 = UP (biceps), A1 = DOWN (triceps).
// AI-assisted (17 Dec): written as a minimal fallback. No unmixing, no calibration steps.
// Boot: relax your arm for 3 s (that sets "rest"). Send 'r' in the Serial Monitor to redo it.
// D2 LOW (shunt fitted) = armed, HIGH = mouse output killed.
#include <Mouse.h>

const uint8_t PIN_UP = A0, PIN_DOWN = A1, KILL_PIN = 2;

// Tune these three if needed (units = ADC counts above rest):
const float THR_UP   = 45.0f;   // biceps must rise this far above rest to start moving
const float THR_DOWN = 15.0f;   // triceps must rise this far above rest (weak signal: only about 40 counts in calibration)
const float FULL     = 110.0f;  // biceps: this many counts above the bar = full speed
const float FULL_DOWN = 35.0f;  // triceps: weaker signal, so full speed comes sooner
const float MAX_PX   = 3.0f;    // max pixels per 10 ms
const float WIN_UP   = 1.5f;    // UP wins only if biceps is 1.5x the triceps pin (biceps gives 3x or more)
const float WIN_DOWN = 0.7f;    // DOWN wins when triceps is above 0.8x the biceps pin: a triceps push drives BOTH pins about equally

float restU = 0, restD = 0, vel = 0, frac = 0, sa = 0, sb = 0, lastTarget = 0;
uint8_t hang = 0;
bool dirUp = false, dirDown = false;
uint32_t lastTick = 0, lastPrint = 0, armAt = 0;

float readAvg(uint8_t pin) {
  analogRead(pin);                       // dummy read: let the ADC mux settle
  uint32_t s = 0;
  for (uint8_t i = 0; i < 8; ++i) s += analogRead(pin);
  return s / 8.0f;
}

void measureRest() {
  Serial.println(F("RELAX your arm for 3 s..."));
  Mouse.release(MOUSE_LEFT);
  double su = 0, sd = 0; uint16_t n = 0;
  const uint32_t t0 = millis();
  while (millis() - t0 < 3000) {
    if (millis() - t0 > 800) { su += readAvg(PIN_UP); sd += readAvg(PIN_DOWN); ++n; }
    delay(10);
  }
  restU = n ? su / n : 0; restD = n ? sd / n : 0;
  vel = frac = 0; dirUp = dirDown = false;
  armAt = millis() + 1000;
  Serial.print(F("rest UP=")); Serial.print(restU, 1);
  Serial.print(F(" DOWN=")); Serial.println(restD, 1);
}

void setup() {
  Serial.begin(115200);
  pinMode(KILL_PIN, INPUT_PULLUP);
  Mouse.begin();
  delay(1500);
  measureRest();
}

void loop() {
  if (Serial.available() && Serial.read() == 'r') measureRest();
  const uint32_t now = millis();
  if (now - lastTick < 10) return;
  lastTick = now;

  const float xu = readAvg(PIN_UP), xd = readAvg(PIN_DOWN);
  float a0 = xu - restU; if (a0 < 0) a0 = 0;    // biceps counts above rest
  float b0 = xd - restD; if (b0 < 0) b0 = 0;    // triceps counts above rest
  sa += 0.35f * (a0 - sa); sb += 0.35f * (b0 - sb);   // light smoothing of the readings (about 25 ms)
  const float a = sa, b = sb;

  // Slowly follow drift of rest while nothing is happening.
  if (a < 0.5f * THR_UP && b < 0.5f * THR_DOWN) { restU += 0.001f * (xu - restU); restD += 0.001f * (xd - restD); }

  // Winner takes all, with a start bar and a lower stop bar (hysteresis).
  const float onU = THR_UP, offU = 0.7f * THR_UP, onD = THR_DOWN, offD = 0.7f * THR_DOWN;
  bool wantUp   = a > (dirUp ? 1.15f : WIN_UP) * b && (dirUp   ? a > offU : a > onU);
  bool wantDown = b > (dirDown ? 0.45f : WIN_DOWN) * a && (dirDown ? b > offD : b > onD);
  dirUp = wantUp; dirDown = wantDown;

  float target = 0;                              // px per 10 ms, negative = up on screen
  if (wantUp) {
    float u = (a - 0.3f * b - THR_UP) / FULL; if (u < 0) u = 0; if (u > 1) u = 1;
    target = -MAX_PX * u;
  } else if (wantDown) {
    float u = (b - 0.1f * a - THR_DOWN) / FULL_DOWN; if (u < 0) u = 0; if (u > 1) u = 1;
    target = MAX_PX * u;
  }
  // Bridge short dips: for 60 ms after a direction drops out, keep moving at 60 % of the last speed.
  if (target != 0) { lastTarget = target; hang = 6; }
  else if (hang > 0) { --hang; target = 0.6f * lastTarget; }
  vel += 0.12f * (target - vel);                 // about 80 ms smoothing
  if (a > 800 || b > 800) { vel = 0; target = 0; }   // rail / cable fault

  const bool armed = digitalRead(KILL_PIN) == LOW && now > armAt;
  if (armed) {
    frac += vel;
    const int16_t dy = (int16_t)frac;
    frac -= dy;
    if (dy) Mouse.move(0, (int8_t)constrain(dy, -127, 127), 0);
  } else { vel = frac = 0; }

  if (now - lastPrint > 200) {
    lastPrint = now;
    Serial.print(F("raw ")); Serial.print(xu, 0); Serial.print('/'); Serial.print(xd, 0);
    Serial.print(F("  UP ")); Serial.print(a, 0);
    Serial.print(F("  DOWN ")); Serial.print(b, 0);
    Serial.print(F("  -> ")); Serial.print(wantUp ? F("UP") : wantDown ? F("DOWN") : F("-"));
    Serial.print(armed ? F("  armed") : F("  KILLED"));
    Serial.println();
  }
}
