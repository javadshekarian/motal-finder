
/**
 * @file    adc121s021_mosfet_burst_logger.ino
 * @brief   Deterministic 40 us MOSFET pulse followed by 16 ADC samples,
 *          12-bit bit-packing into 24 bytes, and 2 Mbps UART transmission.
 *
 *          Each frame consists of:
 *            - 24 bytes ADC payload
 *            - 1 byte synchronization marker (0xA5)
 *
 * @hardware
 *   - MCU:          ATmega328P / Arduino Uno @ 16 MHz
 *   - ADC:          TI ADC121S021CIMF
 *   - SCLK:         D13 (PB5)
 *   - SDATA:        D12 (PB4)
 *   - CS:           D10 (PB2)
 *   - MOSFET Gate:  D8 (PB0)
 *
 * @timing
 *   - MOSFET ON:    40 us
 *   - Samples:      16 samples, 5 us interval
 *   - SPI:          4 MHz
 *   - UART:         2 Mbps, 8N1
 *   - Payload:      24 bytes
 *   - Marker:       1 byte (0xA5)
 */

#include <Arduino.h>
#include <SPI.h>
#include <avr/interrupt.h>
#include <avr/io.h>

// Total number of 12-bit ADC samples captured per waveform burst.
constexpr uint8_t SAMPLE_COUNT = 16U;

// Packed payload size: 16 samples * 12 bits / 8 = 24 bytes.
constexpr uint8_t PACKED_BYTE_COUNT = (SAMPLE_COUNT * 12U) / 8U;

// Synchronization marker sent after every ADC payload.
constexpr uint8_t SYNC_MARKER = 0xA5U;

// Port B bit masks on ATmega328P.
constexpr uint8_t MOSFET_BIT = PB0;
constexpr uint8_t CS_BIT     = PB2;

// Timer1 tick counts at 16 MHz.
constexpr uint16_t MOSFET_ON_TICKS   = 640U;
constexpr uint16_t SAMPLE_STEP_TICKS = 80U;

// Lead compensation before each scheduled sample boundary.
constexpr uint16_t SAMPLE_EDGE_COMP_TICKS = 10U;

// Raw 12-bit ADC readings.
uint16_t samples[SAMPLE_COUNT];

// 24-byte transmit buffer.
uint8_t txBuffer[PACKED_BYTE_COUNT];

/**
 * @brief Read one 12-bit ADC conversion result using hardware SPI.
 */
static inline __attribute__((always_inline))
uint16_t readADC12() {

  SPDR = 0x00U;

  while (!(SPSR & _BV(SPIF))) {
  }

  const uint8_t highByte = SPDR;

  SPDR = 0x00U;

  while (!(SPSR & _BV(SPIF))) {
  }

  const uint8_t lowByte = SPDR;

  const uint16_t value =
      (static_cast<uint16_t>(highByte) << 8) | lowByte;

  return value & 0x0FFFU;
}

/**
 * @brief Wait until Timer1 reaches the specified target.
 */
static inline __attribute__((always_inline))
void waitUntil(uint16_t target) {

  while (static_cast<int16_t>(TCNT1 - target) < 0) {
  }
}

/**
 * @brief Pack 16 twelve-bit samples into 24 bytes.
 */
void packSamples() {

  uint8_t p = 0U;

  for (uint8_t i = 0U; i < SAMPLE_COUNT; i += 2U) {

    const uint16_t a = samples[i];
    const uint16_t b = samples[i + 1U];

    txBuffer[p++] = static_cast<uint8_t>(a >> 4);

    txBuffer[p++] = static_cast<uint8_t>(
        ((a & 0x000FU) << 4) |
        ((b >> 8) & 0x000FU)
    );

    txBuffer[p++] = static_cast<uint8_t>(b & 0x00FFU);
  }
}

/**
 * @brief Initialize GPIO, SPI, UART and Timer1.
 */
void setup() {

  pinMode(8, OUTPUT);
  pinMode(10, OUTPUT);

  digitalWrite(8, LOW);
  digitalWrite(10, HIGH);

  // Hardware SPI: MSB first, Mode 0, 4 MHz.
  SPI.begin();

  SPSR = 0U;
  SPCR = _BV(SPE) | _BV(MSTR);

  // UART: 2 Mbps, 8N1.
  Serial.begin(2000000UL);

  // Timer1: normal mode, prescaler = 1.
  TCCR1A = 0U;
  TCCR1B = _BV(CS10);
  TIMSK1 = 0U;
}

/**
 * @brief Execute one complete acquisition and transmission cycle.
 */
void loop() {

  // Disable interrupts during time-critical acquisition.
  cli();

  // Start timing and turn MOSFET ON.
  TCNT1 = 0U;

  PORTB |= _BV(MOSFET_BIT);

  // MOSFET ON for 40 us.
  while (TCNT1 < MOSFET_ON_TICKS) {
  }

  // Turn MOSFET OFF and start ADC sample 0.
  PORTB &= ~(_BV(MOSFET_BIT) | _BV(CS_BIT));

  const uint16_t sampleStart = TCNT1;

  // Sample 0.
  samples[0] = readADC12();

  PORTB |= _BV(CS_BIT);

  // Samples 1 through 15.
  for (uint8_t i = 1U; i < SAMPLE_COUNT; ++i) {

    const uint16_t target = static_cast<uint16_t>(
        sampleStart +
        (static_cast<uint16_t>(i) * SAMPLE_STEP_TICKS) -
        SAMPLE_EDGE_COMP_TICKS
    );

    waitUntil(target);

    // Begin SPI frame.
    PORTB &= ~_BV(CS_BIT);

    // Read ADC.
    samples[i] = readADC12();

    // End SPI frame.
    PORTB |= _BV(CS_BIT);
  }

  // Pack samples into 24 bytes.
  packSamples();

  // Re-enable interrupts.
  sei();

  // -------------------------------------------------
  // UART TRANSMISSION
  // -------------------------------------------------

  // 1. Send 24 bytes of ADC payload.
  Serial.write(txBuffer, PACKED_BYTE_COUNT);

  // 2. Wait until all 24 bytes are physically transmitted.
  Serial.flush();

  // 3. Send synchronization marker.
  Serial.write(SYNC_MARKER);

  // 4. Wait until synchronization marker is transmitted.
  Serial.flush();

  // MOSFET remains LOW until next acquisition.
}
