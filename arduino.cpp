/**
 * @file    adc121s021_mosfet_burst_logger.ino
 * @brief   Deterministic 40 us MOSFET drive pulse followed by a 16-sample
 *          (0 us to 75 us, 5 us step) ADC121S021 capture, 12-bit bit-packing
 *          into 24 bytes, and 2 Mbps UART transmission on ATmega328P.
 *
 * @hardware
 *   - MCU:          ATmega328P (Arduino Uno / Nano @ 16 MHz external clock)
 *   - ADC:          Texas Instruments ADC121S021CIMF (12-bit SPI ADC, max SCLK = 4 MHz)
 *   - Pin 1 (VA)    -> Arduino 5V supply rail
 *   - Pin 2 (GND)   -> Common ground shared between target circuit GND and Arduino GND
 *   - Decoupling    -> Parallel 10 uF electrolytic capacitor and 100 nF (104) ceramic
 *                      capacitor placed between Pin 1 (VA) and Pin 2 (GND)
 *   - Pin 3 (VIN)   -> Analog signal node under measurement in the target circuit
 *   - Pin 4 (SCLK)  -> D13 (PB5) : Serial clock (4 MHz)
 *   - Pin 5 (SDATA) -> D12 (PB4) : Serial data output (MISO)
 *   - Pin 6 (~CS)   -> D10 (PB2) : Active-low chip select / conversion start
 *   - MOSFET Gate   -> D8  (PB0) : Driven HIGH for 40 us, then held LOW during
 *                      acquisition and 2 Mbps UART transmission
 *
 * @timing (at 16 MHz F_CPU, 1 Timer1 tick = 62.5 ns, 5 us = 80 ticks)
 *   - MOSFET ON pulse:   40 us = 640 ticks (t = 0 us to 40 us)
 *   - Sample instants:   0, 5, 10, ..., 75 us relative to post-pulse start (16 samples)
 *   - SPI clock rate:    4 MHz (F_CPU / 4); 16 SCLK cycles = 4.0 us per sample
 *   - Bit-packing:       16 x 12-bit samples -> 24 packed bytes (3 bytes per 2 samples)
 *   - UART TX (2 Mbps):  24 bytes x 10 bits/byte (8N1) = 240 bits -> 120 us on wire
 */

#include <Arduino.h>
#include <SPI.h>
#include <avr/interrupt.h>
#include <avr/io.h>

// Total number of 12-bit ADC samples captured per waveform burst.
constexpr uint8_t SAMPLE_COUNT = 16U;

// Packed payload size: (16 samples * 12 bits) / 8 bits per byte = 24 bytes.
constexpr uint8_t PACKED_BYTE_COUNT = (SAMPLE_COUNT * 12U) / 8U;

// Port B bit masks on ATmega328P (Arduino Uno / Nano).
constexpr uint8_t MOSFET_BIT = PB0;  // Digital pin D8  : MOSFET gate control
constexpr uint8_t CS_BIT     = PB2;  // Digital pin D10 : ADC121S021 active-low ~CS

// Timer1 tick counts at 16 MHz (1 tick = 62.5 ns, prescaler = 1):
//   - MOSFET ON duration: 40 us * 16 ticks/us = 640 ticks
//   - Sample step:         5 us * 16 ticks/us =  80 ticks
constexpr uint16_t MOSFET_ON_TICKS   = 640U;
constexpr uint16_t SAMPLE_STEP_TICKS = 80U;

// Lead compensation (in Timer1 ticks) before each scheduled sample boundary to
// account for GPIO pin edge latency, loop overhead, and SPI transfer framing.
constexpr uint16_t SAMPLE_EDGE_COMP_TICKS = 10U;

// Raw 12-bit ADC readings stored in right-aligned format (bits 11..0 valid).
uint16_t samples[SAMPLE_COUNT];

// 24-byte transmit buffer holding sixteen 12-bit samples packed into 3-byte pairs.
uint8_t txBuffer[PACKED_BYTE_COUNT];

/**
 * @brief   Clocks out 16 bits (two dummy bytes) over hardware SPI to read one
 *          12-bit conversion result from the ADC121S021.
 * @note    Caller controls ~CS (CS_BIT) assertion/deassertion around the transfer
 *          so conversion start and frame boundaries remain tightly controlled.
 * @return  Right-aligned 12-bit unsigned sample in range [0, 4095].
 */
static inline __attribute__((always_inline))
uint16_t readADC12() {
  // Clock out upper byte (4 leading zero/status bits + 4 upper data bits @ 4 MHz).
  SPDR = 0x00U;
  while (!(SPSR & _BV(SPIF))) {
    // Wait for first 8 SCLK cycles (~2.0 us) to complete
  }
  const uint8_t highByte = SPDR;

  // Clock out lower byte (8 lower data bits @ 4 MHz).
  SPDR = 0x00U;
  while (!(SPSR & _BV(SPIF))) {
    // Wait for second 8 SCLK cycles (~2.0 us) to complete
  }
  const uint8_t lowByte = SPDR;

  // Combine into a 16-bit word and mask out upper 4 bits, leaving 12-bit data.
  const uint16_t value = (static_cast<uint16_t>(highByte) << 8) | lowByte;
  return value & 0x0FFFU;
}

/**
 * @brief   Busy-waits until 16-bit Timer1 (TCNT1) reaches or passes `target`.
 * @details Uses signed 16-bit difference `(int16_t)(TCNT1 - target) < 0` so
 *          comparisons remain valid across 16-bit counter wraparound (up to ~32,767 ticks).
 * @param   target  Target Timer1 tick count.
 */
static inline __attribute__((always_inline))
void waitUntil(uint16_t target) {
  while (static_cast<int16_t>(TCNT1 - target) < 0) {
    // Spin until scheduled tick boundary is reached
  }
}

/**
 * @brief   Packs 16 twelve-bit samples (192 bits total) into 24 eight-bit bytes
 *          (192 bits total) with zero padding bits.
 * @details Mapping for each pair of samples `a = samples[i]` and `b = samples[i+1]`:
 *            - txBuffer[p + 0] = a[11:4]
 *            - txBuffer[p + 1] = { a[3:0], b[11:8] }
 *            - txBuffer[p + 2] = b[7:0]
 */
void packSamples() {
  uint8_t p = 0U;

  for (uint8_t i = 0U; i < SAMPLE_COUNT; i += 2U) {
    const uint16_t a = samples[i];
    const uint16_t b = samples[i + 1U];

    txBuffer[p++] = static_cast<uint8_t>(a >> 4);
    txBuffer[p++] = static_cast<uint8_t>(((a & 0x000FU) << 4) | ((b >> 8) & 0x000FU));
    txBuffer[p++] = static_cast<uint8_t>(b & 0x00FFU);
  }
}

/**
 * @brief   Initializes GPIO pin states, 4 MHz hardware SPI, 2 Mbps Serial UART,
 *          and 16 MHz free-running Timer1.
 */
void setup() {
  // Configure MOSFET control (D8 / PB0) and ADC chip select (D10 / PB2) as outputs.
  pinMode(8, OUTPUT);
  pinMode(10, OUTPUT);

  // Ensure safe idle levels before starting: MOSFET OFF (LOW), ADC ~CS inactive (HIGH).
  digitalWrite(8, LOW);
  digitalWrite(10, HIGH);

  // Initialize hardware SPI and explicitly enforce MSB-first, SPI Mode 0, F_CPU / 4 = 4 MHz.
  SPI.begin();
  SPSR = 0U;
  SPCR = _BV(SPE) | _BV(MSTR);

  // Configure UART at 2,000,000 baud (8N1) for fast post-burst payload transfer.
  Serial.begin(2000000UL);

  // Configure Timer1 in normal free-running mode with prescaler = 1 (16 MHz -> 62.5 ns/tick).
  TCCR1A = 0U;
  TCCR1B = _BV(CS10);
  TIMSK1 = 0U;
}

/**
 * @brief   Executes one burst cycle:
 *            1. Drives MOSFET HIGH for 40 us (640 ticks) with interrupts masked.
 *            2. Turns MOSFET OFF and captures 16 ADC samples at 5 us intervals (0..75 us).
 *            3. Packs 16 x 12-bit samples into 24 bytes.
 *            4. Re-enables interrupts, sends 24 bytes at 2 Mbps, and waits until TX completes.
 */
void loop() {
  // Mask global interrupts during pulse generation and burst sampling to prevent jitter.
  cli();

  // Start timing reference at t = 0 us and turn MOSFET ON (D8 / PB0 -> HIGH).
  TCNT1 = 0U;
  PORTB |= _BV(MOSFET_BIT);

  // Hold MOSFET ON for 40 us (640 ticks @ 16 MHz).
  while (TCNT1 < MOSFET_ON_TICKS) {
    // Wait for end of 40 us MOSFET pulse
  }

  // Turn MOSFET OFF and assert ADC ~CS LOW to start sample 0 immediately after turn-off.
  PORTB &= ~(_BV(MOSFET_BIT) | _BV(CS_BIT));

  // Capture reference tick count for spacing samples 1..15 at 5 us (80 tick) intervals.
  const uint16_t sampleStart = TCNT1;

  // Sample 0 (t ~ 0 us relative to post-pulse start).
  samples[0] = readADC12();
  PORTB |= _BV(CS_BIT);

  // Samples 1 through 15 spaced every 5 us (80 ticks), adjusted by SAMPLE_EDGE_COMP_TICKS.
  for (uint8_t i = 1U; i < SAMPLE_COUNT; ++i) {
    const uint16_t target = static_cast<uint16_t>(
        sampleStart + (static_cast<uint16_t>(i) * SAMPLE_STEP_TICKS) - SAMPLE_EDGE_COMP_TICKS);

    waitUntil(target);

    // Begin SPI frame for sample i.
    PORTB &= ~_BV(CS_BIT);

    // Read 12-bit conversion result (16 SCLK pulses @ 4 MHz = 4.0 us).
    samples[i] = readADC12();

    // End SPI frame for sample i.
    PORTB |= _BV(CS_BIT);
  }

  // Pack sixteen 12-bit values into twenty-four 8-bit bytes for compact UART transfer.
  packSamples();

  // Re-enable interrupts after time-critical burst capture and packing finish.
  sei();

  // Transmit the 24-byte packed frame over UART at 2,000,000 baud (~120 us on wire).
  Serial.write(txBuffer, sizeof(txBuffer));

  // Block until all buffered bytes have physically shifted out of the UART transmitter.
  Serial.flush();

  // MOSFET remains LOW until the next loop iteration begins.
}