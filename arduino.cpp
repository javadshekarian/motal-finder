
#include <SPI.h>

#define ADC_CS 10

void setup() {
  pinMode(ADC_CS, OUTPUT);
  digitalWrite(ADC_CS, HIGH);

  SPI.begin();
  SPI.beginTransaction(SPISettings(4000000, MSBFIRST, SPI_MODE0));

  Serial.begin(1000000);
}

void loop() {
  digitalWrite(ADC_CS, LOW);

  uint16_t raw = SPI.transfer(0);
  raw = (raw << 8) | SPI.transfer(0);

  digitalWrite(ADC_CS, HIGH);

  uint16_t sample = raw & 0x0FFF;

  Serial.write((uint8_t)(sample & 0xFF));
  Serial.write((uint8_t)(sample >> 8));
}
