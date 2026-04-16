#include <math.h>

#define PIR_PIN D5
#define LED_PIN D7
#define FAN_RELAY D6
#define TEMP_PIN A0

void setup() {
  Serial.begin(115200);
  pinMode(PIR_PIN, INPUT);
  pinMode(LED_PIN, OUTPUT);
}

void loop() {

  int motion = digitalRead(PIR_PIN);

  if (motion == HIGH) {
    digitalWrite(LED_PIN, HIGH);   // Light ON
    Serial.println("Motion → Light ON");
  } else {
    digitalWrite(LED_PIN, LOW);    // Light OFF
    Serial.println("No Motion → Light OFF");
  }

  int analogValue = analogRead(TEMP_PIN);

  float voltage = analogValue * (3.3 / 1023.0);

  if (voltage <= 0.01) {
    Serial.println("Sensor error");
    delay(1000);
    return;
  }

  float resistance = (3.3 - voltage) * 10000 / voltage;

  float temperature = 1 / (log(resistance / 5000.0) / 3950.0 + 1 / 298.15) - 273.15;

  Serial.print("Temp: ");
  Serial.println(temperature);

  if (temperature < -50) {
    pinMode(FAN_RELAY, OUTPUT);
    digitalWrite(FAN_RELAY, LOW);   // Fan ON
    Serial.println("Fan ON");
  } else {
    pinMode(FAN_RELAY, INPUT);      // Fan OFF
    Serial.println("Fan OFF");
  }

  delay(1000);
}