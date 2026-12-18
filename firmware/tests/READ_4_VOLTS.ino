// Shows the voltage on A0 to A3. AI-assisted (18 Dec).
void setup() { Serial.begin(115200); }

void loop() {
  const uint8_t pins[4] = {A0, A1, A2, A3};
  for (uint8_t i = 0; i < 4; ++i) {
    analogRead(pins[i]);                       // throw one away after switching pins
    const float v = analogRead(pins[i]) * 5.0f / 1023.0f;
    Serial.print('A'); Serial.print(i); Serial.print('=');
    Serial.print(v); Serial.print("V   ");
  }
  Serial.println();
  delay(300);
}
