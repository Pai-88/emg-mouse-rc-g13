// EMG mouse, SIMPLE 5-channel version. AI-assisted (17 Dec): minimal fallback, extends the 2-channel simple sketch.
//   A0 = UP (biceps)            A1 = DOWN (triceps)
//   A2 = LEFT (wrist flexors)   A3 = RIGHT (wrist extensors)
//   A4 = CLICK (middle deltoid)
// Boot: relax for 3 s (sets rest). Channels whose pin looks unplugged or noisy are switched OFF and listed.
// Send 'r' to measure rest again. D2 LOW = armed, HIGH = mouse output killed.
#include <Mouse.h>

const uint8_t PINS[5] = {A0, A1, A2, A3, A4};
const uint8_t KILL_PIN = 2;
enum { UPc = 0, DOWNc = 1, LEFTc = 2, RIGHTc = 3, CLKc = 4 };

// Start bars (ADC counts above rest) and counts-above-bar for full speed:
const float THR[5]   = {45.0f, 15.0f, 40.0f, 40.0f, 60.0f};
const float FULLS[5] = {110.0f, 35.0f, 80.0f, 80.0f, 1.0f};
const float MAX_PX   = 3.0f;      // max pixels per 10 ms per axis
// Channels you have actually wired. Set one to false to ignore that pin completely (UP, DOWN, LEFT, RIGHT, CLICK):
const bool WIRED[5]  = {true, true, true, true, true};

float rest[5], sm[5];
bool en[5];
bool actU = false, actD = false, actL = false, actR = false, clickHeld = false;
uint8_t clickOnN = 0, clickOffN = 0, hangX = 0, hangY = 0;
float velX = 0, velY = 0, fracX = 0, fracY = 0, lastTX = 0, lastTY = 0;
uint32_t lastTick = 0, lastPrint = 0, armAt = 0;

float readAvg(uint8_t pin) {
  analogRead(pin);                       // dummy read: let the ADC mux settle
  uint32_t s = 0;
  for (uint8_t i = 0; i < 8; ++i) s += analogRead(pin);
  return s / 8.0f;
}

void releaseAll() {
  if (clickHeld) Mouse.release(MOUSE_LEFT);
  clickHeld = false; clickOnN = clickOffN = 0;
  actU = actD = actL = actR = false;
  velX = velY = fracX = fracY = 0; hangX = hangY = 0;
}

void measureRest() {
  Serial.println(F("RELAX your arm for 3 s..."));
  releaseAll();
  double sum[5] = {0}; float mn[5], mx[5]; uint16_t n = 0;
  for (uint8_t i = 0; i < 5; ++i) { mn[i] = 1023; mx[i] = 0; }
  const uint32_t t0 = millis();
  while (millis() - t0 < 3000) {
    if (millis() - t0 > 800) {
      for (uint8_t i = 0; i < 5; ++i) {
        const float v = readAvg(PINS[i]);
        sum[i] += v; if (v < mn[i]) mn[i] = v; if (v > mx[i]) mx[i] = v;
      }
      ++n;
    }
    delay(10);
  }
  const char *nm[5] = {"UP", "DOWN", "LEFT", "RIGHT", "CLICK"};
  for (uint8_t i = 0; i < 5; ++i) {
    rest[i] = n ? sum[i] / n : 0; sm[i] = 0;
    const float spread = mx[i] - mn[i];
    en[i] = WIRED[i] && rest[i] < 150.0f && spread < 100.0f;      // an unwired, floating or railed pin fails this
    Serial.print(nm[i]); Serial.print(F(" rest=")); Serial.print(rest[i], 1);
    Serial.print(F(" spread=")); Serial.print(spread, 0);
    Serial.println(en[i] ? F("  ok") : F("  OFF (unplugged or noisy)"));
  }
  armAt = millis() + 1000;
}

void setup() {
  Serial.begin(115200);
  pinMode(KILL_PIN, INPUT_PULLUP);
  Mouse.begin();
  delay(1500);
  measureRest();
}

// One axis: 'neg' and 'pos' are the two opposing channels. winN/winP = how many times bigger than the other
// pin a channel must be to START; stayN/stayP = the easier ratio to KEEP going. Returns target speed (px/10ms).
float axisTarget(float neg, float pos, uint8_t nIdx, uint8_t pIdx, bool &negAct, bool &posAct,
                 float winN, float winP, float stayN, float stayP, float leakN, float leakP) {
  const float onN = THR[nIdx], onP = THR[pIdx];
  negAct = en[nIdx] && neg > (negAct ? stayN : winN) * pos && (negAct ? neg > 0.7f * onN : neg > onN);
  posAct = en[pIdx] && pos > (posAct ? stayP : winP) * neg && (posAct ? pos > 0.7f * onP : pos > onP);
  if (negAct && posAct) negAct = posAct = false;
  float t = 0;
  if (negAct) { float u = (neg - leakN * pos - onN) / FULLS[nIdx]; if (u < 0) u = 0; if (u > 1) u = 1; t = -MAX_PX * u; }
  else if (posAct) { float u = (pos - leakP * neg - onP) / FULLS[pIdx]; if (u < 0) u = 0; if (u > 1) u = 1; t = MAX_PX * u; }
  return t;
}

void loop() {
  if (Serial.available() && Serial.read() == 'r') measureRest();
  const uint32_t now = millis();
  if (now - lastTick < 10) return;
  lastTick = now;

  float raw[5];
  for (uint8_t i = 0; i < 5; ++i) {
    raw[i] = readAvg(PINS[i]);
    float v = raw[i] - rest[i]; if (v < 0) v = 0;
    sm[i] += 0.35f * (v - sm[i]);
    if (!en[i]) sm[i] = 0;
  }
  const float a = sm[UPc], b = sm[DOWNc], l = sm[LEFTc], r = sm[RIGHTc], c = sm[CLKc];

  // Slowly follow drift of rest while everything is quiet.
  bool quiet = true;
  for (uint8_t i = 0; i < 5; ++i) if (sm[i] > 0.5f * THR[i]) quiet = false;
  if (quiet) for (uint8_t i = 0; i < 5; ++i) rest[i] += 0.001f * (raw[i] - rest[i]);

  // Vertical: UP needs 1.5x the triceps pin, DOWN wins at 0.7x (a triceps push drives both pins).
  float ty = axisTarget(a, b, UPc, DOWNc, actU, actD, 1.5f, 0.7f, 1.15f, 0.45f, 0.3f, 0.1f);
  float tx = axisTarget(l, r, LEFTc, RIGHTc, actL, actR, 1.3f, 1.3f, 1.1f, 1.1f, 0.3f, 0.3f);

  // Click: the deltoid channel must be clearly the strongest, for 50 ms; release after 30 ms below.
  float others = a; if (b > others) others = b; if (l > others) others = l; if (r > others) others = r;
  const bool clickWant = en[CLKc] && c > (clickHeld ? 0.6f : 1.0f) * THR[CLKc] && c > 1.2f * others;
  if (clickWant) { clickOffN = 0; if (clickOnN < 255) ++clickOnN; } else { clickOnN = 0; if (clickOffN < 255) ++clickOffN; }
  const bool armed = digitalRead(KILL_PIN) == LOW && now > armAt;
  if (!clickHeld && clickOnN >= 5 && armed) { Mouse.press(MOUSE_LEFT); clickHeld = true; }
  if (clickHeld && (clickOffN >= 3 || !armed)) { Mouse.release(MOUSE_LEFT); clickHeld = false; }
  if (clickHeld || clickOnN > 0) { tx = ty = 0; }     // freeze the cursor while a click is rising or held

  // Bridge short dips (60 ms at 60 % of the last speed), then smooth (about 80 ms).
  if (tx != 0) { lastTX = tx; hangX = 6; } else if (hangX > 0) { --hangX; tx = 0.6f * lastTX; }
  if (ty != 0) { lastTY = ty; hangY = 6; } else if (hangY > 0) { --hangY; ty = 0.6f * lastTY; }
  velX += 0.12f * (tx - velX);
  velY += 0.12f * (ty - velY);
  if (a > 800 || b > 800 || l > 800 || r > 800) { velX = velY = 0; }   // rail / cable fault

  if (armed) {
    fracX += velX; fracY += velY;
    const int16_t dx = (int16_t)fracX, dy = (int16_t)fracY;
    fracX -= dx; fracY -= dy;
    if (dx || dy) Mouse.move((int8_t)constrain(dx, -127, 127), (int8_t)constrain(dy, -127, 127), 0);
  } else { velX = velY = fracX = fracY = 0; }

  if (now - lastPrint > 200) {
    lastPrint = now;
    Serial.print(F("raw "));
    for (uint8_t i = 0; i < 5; ++i) { Serial.print(raw[i], 0); Serial.print(i < 4 ? '/' : ' '); }
    Serial.print(F(" | U ")); Serial.print(a, 0); Serial.print(F(" D ")); Serial.print(b, 0);
    Serial.print(F(" L ")); Serial.print(l, 0); Serial.print(F(" R ")); Serial.print(r, 0);
    Serial.print(F(" C ")); Serial.print(c, 0);
    Serial.print(F("  -> "));
    Serial.print(actU ? 'U' : actD ? 'D' : '-'); Serial.print(actL ? 'L' : actR ? 'R' : '-');
    Serial.print(clickHeld ? F(" CLICK") : F("      "));
    Serial.println(armed ? F("  armed") : F("  KILLED"));
  }
}
