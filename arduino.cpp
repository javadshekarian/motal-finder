
#include <SPI.h>

const byte ADC_CS = 10;

const float ADC_VREF = 5.00;

void setup() {
  Serial.begin(115200);

  pinMode(ADC_CS, OUTPUT);
  digitalWrite(ADC_CS, HIGH);

  SPI.begin();
  SPI.beginTransaction(
    SPISettings(1000000, MSBFIRST, SPI_MODE0)
  );

  Serial.println("ADC121S021 Test Started");
}

uint16_t readADC() {
  digitalWrite(ADC_CS, LOW);
  delayMicroseconds(1);

  uint16_t frame = SPI.transfer16(0x0000);

  digitalWrite(ADC_CS, HIGH);
  delayMicroseconds(10);

  return (frame >> 1) & 0x0FFF;
}

void loop() {
  uint16_t raw = readADC();

  float voltage = raw * ADC_VREF / 4096.0;

  Serial.print("ADC: ");
  Serial.print(raw);

  Serial.print(" / 4095");

  Serial.print("    Voltage: ");
  Serial.print(voltage, 4);

  Serial.println(" V");

  delay(100);
}
