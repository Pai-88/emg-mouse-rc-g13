// EMG mouse, 5-channel BEST. AI-assisted (17 Dec): built from the 2-channel sketch he reported working
// (asymmetric UP/DOWN rule, hold-over bridge, smoothing) plus per-channel learning for LEFT, RIGHT and CLICK.
//   A0 UP (biceps)   A1 DOWN (triceps)   A2 LEFT (wrist flexors)   A3 RIGHT (wrist extensors)   A4 CLICK (deltoid)
// Boot: relax for 3 s (sets rest and noise). Send 'r' to redo it, 'p' to print peaks and the click level.
// D2 LOW (shunt to GND) = armed. D2 HIGH or floating = output killed. A pin that reads above 1000 kills the output.
#include <Mouse.h>

const uint8_t PINS[5] = {A0, A1, A2, A3, A4};
const uint8_t KILL_PIN = 2;
enum { UPc = 0, DOWNc = 1, LEFTc = 2, RIGHTc = 3, CLKc = 4 };

const bool  WIRED[5]   = {true, true, true, true, true};   // set a pin false to ignore it completely
// "Firm squeeze" level per channel, in counts above rest. UP and DOWN start at the values that worked on his arm.
const float PEAK0[5]   = {120, 40, 80, 60, 100};
const float PEAKMIN[5] = {70, 25, 30, 30, 40};              // the learned level never goes below this
const float PEAKMAX[5] = {220, 70, 250, 60, 300};          // or above this (DOWN and RIGHT are capped so they stay easy to drive)
const float MAX_PX     = 3.0f;                              // max pixels per 10 ms per axis

// Start / stop at this fraction of the channel's own peak. 0.37 x the starting peaks (120 UP, 40 DOWN) = 45 and 15 counts,
// the thresholds that worked on his arm. (0.25 was too touchy: holding the arm up kept UP on all the time.)
const float ON_N = 0.37f, OFF_N = 0.25f;
// CLICK uses a FIXED threshold in counts above rest (not the learned level). Send '+' or '-' to change it by 5 live.
float clickOn = 60.0f;                                      // press when the deltoid is this many counts above rest
const float CLICK_OFF_RATIO = 0.6f;                         // release below this fraction of clickOn
const float CLICK_WIN = 1.3f;                               // and the deltoid must beat every other channel by this ratio

float rest[5], gate[5], sm[5], peak[5], nrm[5];
bool en[5];
bool actU = false, actD = false, actL = false, actR = false, clickHeld = false;
uint8_t clickOnN = 0, clickOffN = 0, hangX = 0, hangY = 0, hiN[5] = {0, 0, 0, 0, 0};
float velX = 0, velY = 0, fracX = 0, fracY = 0, lastTX = 0, lastTY = 0;
uint32_t lastTick = 0, lastPrint = 0, armAt = 0;

float readAvg(uint8_t pin) {
  analogRead(pin);                                          // dummy read: let the ADC mux settle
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
  double sum[5] = {0}, sq[5] = {0}; float mn[5], mx[5]; uint16_t n = 0;
  for (uint8_t i = 0; i < 5; ++i) { mn[i] = 1023; mx[i] = 0; }
  const uint32_t t0 = millis();
  while (millis() - t0 < 3000) {
    if (millis() - t0 > 800) {
      for (uint8_t i = 0; i < 5; ++i) {
        const float v = readAvg(PINS[i]);
        sum[i] += v; sq[i] += (double)v * v; if (v < mn[i]) mn[i] = v; if (v > mx[i]) mx[i] = v;
      }
      ++n;
    }
    delay(10);
  }
  const char *nm[5] = {"UP", "DOWN", "LEFT", "RIGHT", "CLICK"};
  for (uint8_t i = 0; i < 5; ++i) {
    rest[i] = n ? sum[i] / n : 0;
    const float var = n ? (float)(sq[i] / n - (double)rest[i] * rest[i]) : 0;
    const float sd = var > 0 ? sqrt(var) : 0;
    gate[i] = 5.0f * sd > 10.0f ? 5.0f * sd : 10.0f;        // must rise this many counts to count at all
    sm[i] = 0; nrm[i] = 0; peak[i] = PEAK0[i];
    const float spread = mx[i] - mn[i];
    en[i] = WIRED[i] && rest[i] < 150.0f && spread < 100.0f;
    Serial.print(nm[i]); Serial.print(F(" rest=")); Serial.print(rest[i], 1);
    Serial.print(F(" noise=")); Serial.print(sd, 1);
    Serial.println(en[i] ? F("  ok") : (WIRED[i] ? F("  OFF (unplugged or noisy)") : F("  OFF (not wired)")));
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

// One axis. Direction is decided on the smoothed raw counts (rn, rp) with the ratios that worked on his arm:
// an antagonist pair crosstalks, so the winner must beat the other pin by a ratio. Strength and speed use the
// channel's own normalised level (nn, np). N = negative screen direction (up or left), P = positive (down or right).
float axisTarget(float nn, float np, float rn, float rp, bool eN, bool eP, bool &aN, bool &aP,
                 float winN, float winP, float stayN, float stayP, float leakN, float leakP) {
  const bool wasN = aN;
  aN = eN && rn > (aN ? stayN : winN) * rp && nn > (aN ? OFF_N : ON_N);
  aP = eP && rp > (aP ? stayP : winP) * rn && np > (aP ? OFF_N : ON_N);
  if (aN && aP) { if (wasN) aP = false; else aN = false; }  // both pass only while one was already active: keep it
  float t = 0;
  if (aN) { float u = (nn - leakN * np - ON_N) / (0.9f - ON_N); if (u < 0) u = 0; if (u > 1) u = 1; t = -MAX_PX * u; }
  else if (aP) { float u = (np - leakP * nn - ON_N) / (0.9f - ON_N); if (u < 0) u = 0; if (u > 1) u = 1; t = MAX_PX * u; }
  return t;
}

void loop() {
  if (Serial.available()) {
    const char c = Serial.read();
    if (c == 'r') measureRest();
    if (c == 'p') { Serial.print(F("peaks ")); for (uint8_t i = 0; i < 5; ++i) { Serial.print(peak[i], 0); Serial.print(' '); } Serial.println(); }
    if (c == '+' && clickOn < 300) clickOn += 5;
    if (c == '-' && clickOn > 15) clickOn -= 5;
    if (c == '+' || c == '-' || c == 'p') { Serial.print(F("click on=")); Serial.print(clickOn, 0); Serial.print(F(" off=")); Serial.println(clickOn * CLICK_OFF_RATIO, 0); }
  }
  const uint32_t now = millis();
  if (now - lastTick < 10) return;
  lastTick = now;

  const bool wasAct[5] = {actU, actD, actL, actR, clickHeld};
  float raw[5]; bool fault = false;
  for (uint8_t i = 0; i < 5; ++i) {
    raw[i] = readAvg(PINS[i]);
    float v = raw[i] - rest[i]; if (v < 0) v = 0;
    sm[i] += 0.35f * (v - sm[i]);
    if (!en[i]) { sm[i] = 0; nrm[i] = 0; continue; }
    // Rail or cable fault = a pin stuck above 1000 for half a second. A hard biceps squeeze can touch 1023 for a
    // moment (it did, twice), so one high reading must not cut the output.
    if (raw[i] > 1000) { if (hiN[i] < 255) ++hiN[i]; } else hiN[i] = 0;
    if (hiN[i] >= 50) fault = true;
    // Learn this channel's firm-squeeze level, but ONLY while the channel itself is the active one, so the
    // crosstalk from its antagonist cannot inflate it. When idle it drifts slowly back to its starting value.
    if (wasAct[i] && sm[i] > peak[i]) peak[i] += 0.02f * (sm[i] - peak[i]);
    else peak[i] -= 0.0002f * (peak[i] - PEAK0[i]);
    if (peak[i] < PEAKMIN[i]) peak[i] = PEAKMIN[i];
    if (peak[i] > PEAKMAX[i]) peak[i] = PEAKMAX[i];
    nrm[i] = sm[i] > gate[i] ? sm[i] / peak[i] : 0;
  }

  // Floor tracker: rest follows the signal DOWN quickly and UP slowly (about 25 s), always. Electrodes settle and the
  // arm's resting tone changes after boot (his log: rest 45 at boot, 95 a minute later, so UP stayed on for ever).
  // A hard squeeze held for 3 s only costs about 10 percent of its strength.
  for (uint8_t i = 0; i < 5; ++i) {
    if (!en[i]) continue;
    rest[i] += (raw[i] < rest[i] ? 0.05f : 0.0004f) * (raw[i] - rest[i]);
  }

  // Vertical: UP wins at 1.5x the DOWN pin, DOWN wins at 0.7x the UP pin (its crosstalk is the stronger one).
  float ty = axisTarget(nrm[UPc], nrm[DOWNc], sm[UPc], sm[DOWNc], en[UPc], en[DOWNc], actU, actD,
                        1.5f, 0.7f, 1.15f, 0.45f, 0.3f, 0.1f);
  // Horizontal: symmetric until we have seen the real wrist crosstalk (watch the raw line).
  float tx = axisTarget(nrm[LEFTc], nrm[RIGHTc], sm[LEFTc], sm[RIGHTc], en[LEFTc], en[RIGHTc], actL, actR,
                        1.3f, 1.3f, 1.1f, 1.1f, 0.3f, 0.3f);

  // A strong biceps or triceps squeeze leaks into the wrist channels. If the vertical pair is much stronger than
  // the horizontal pair, the horizontal movement is crosstalk, not intent: block it.
  {
    const float vmax = nrm[UPc] > nrm[DOWNc] ? nrm[UPc] : nrm[DOWNc];
    const float hmax = nrm[LEFTc] > nrm[RIGHTc] ? nrm[LEFTc] : nrm[RIGHTc];
    if (vmax > 1.5f * hmax) { tx = 0; actL = actR = false; }
  }

  float others = nrm[UPc];
  for (uint8_t i = 1; i < 4; ++i) if (nrm[i] > others) others = nrm[i];
  const bool clickWant = en[CLKc] && sm[CLKc] > (clickHeld ? clickOn * CLICK_OFF_RATIO : clickOn) && nrm[CLKc] > CLICK_WIN * others;
  if (clickWant) { clickOffN = 0; if (clickOnN < 255) ++clickOnN; } else { clickOnN = 0; if (clickOffN < 255) ++clickOffN; }
  const bool armed = digitalRead(KILL_PIN) == LOW && now > armAt && !fault;
  if (!clickHeld && clickOnN >= 5 && armed) { Mouse.press(MOUSE_LEFT); clickHeld = true; }
  if (clickHeld && (clickOffN >= 3 || !armed)) { Mouse.release(MOUSE_LEFT); clickHeld = false; }
  if (clickHeld || clickOnN > 0) { tx = ty = 0; }           // freeze the cursor while a click is rising or held

  if (tx != 0) { lastTX = tx; hangX = 6; } else if (hangX > 0) { --hangX; tx = 0.6f * lastTX; }   // bridge short dips
  if (ty != 0) { lastTY = ty; hangY = 6; } else if (hangY > 0) { --hangY; ty = 0.6f * lastTY; }
  velX += 0.12f * (tx - velX);
  velY += 0.12f * (ty - velY);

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
    Serial.print(F("| %U D L R C "));
    for (uint8_t i = 0; i < 5; ++i) { Serial.print((int)(nrm[i] * 100)); Serial.print(' '); }
    Serial.print(F("-> "));
    Serial.print(actU ? 'U' : actD ? 'D' : '-'); Serial.print(actL ? 'L' : actR ? 'R' : '-');
    Serial.print(clickHeld ? F(" CLICK") : F("      "));
    Serial.println(armed ? F("  armed") : (fault ? F("  FAULT") : F("  KILLED")));
  }
}
