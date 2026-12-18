// AI-assisted (18 Dec): reads ONE pin so a single channel can be checked. No mouse.
// Serial Monitor or Plotter at 115200. Change PIN below, then upload.
const uint8_t PIN = A2;   // A2 = Board 2 e12,  A3 = Board 3 f12

float rest = 0;

int readPin() {
  analogRead(PIN);
  long s = 0;
  for (int i = 0; i < 16; ++i) s += analogRead(PIN);
  return s / 16;
}

void setup() {
  Serial.begin(115200);
  delay(3000);                       // keep relaxed
  for (int i = 0; i < 100; ++i) { rest += readPin(); delay(10); }
  rest /= 100;
}

void loop() {
  int raw = readPin();
  Serial.print(F("raw:"));    Serial.print(raw);
  Serial.print(F(" volts:")); Serial.print(raw * 5.0 / 1023.0, 2);
  Serial.print(F(" rise:"));  Serial.println(raw - (int)rest);
  delay(100);
}
