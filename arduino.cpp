/**
 * @file    adc121s021_burst_logger.ino
 * @brief   Deterministic 16-sample burst acquisition from an ADC121S021 ADC
 *          with 12-bit bit-packing and 2 Mbps UART transmission on ATmega328P.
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
 *   - MOSFET Gate   -> D8  (PB0) : Held LOW throughout acquisition and TX
 *
 * @timing (at 16 MHz F_CPU, 1 timer tick = 62.5 ns, 5 us = 80 ticks)
 *   - Sampling instants: 0, 5, 10, ..., 75 us (16 samples total)
 *   - Single SPI read:   16 SCLK cycles @ 4 MHz = 4.0 us (leaves 1.0 us margin/step)
 *   - Bit-packing:       16 x 12-bit samples -> 24 packed bytes (3 bytes per 2 samples)
 *   - UART TX (2 Mbps):  24 bytes x 10 bits/byte (8N1) = 240 bits -> 120 us on wire
 */

#include <Arduino.h>
#include <avr/io.h>
#include <avr/interrupt.h>

// Number of ADC samples captured per waveform burst (0 us to 75 us in 5 us steps).
constexpr uint8_t NUM_SAMPLES = 16;

// Packed byte count for 16 twelve-bit samples: (16 * 12) / 8 = 24 bytes.
constexpr uint8_t PACKED_BYTES = (NUM_SAMPLES * 12U) / 8U;

// Timer1 ticks per 5 us sample interval: 5 us * 16 ticks/us (prescaler = 1) = 80 ticks.
constexpr uint16_t SAMPLE_INTERVAL_TICKS = 80U;

// Raw right-aligned 12-bit ADC readings (valid bits in [11:0], upper 4 bits zeroed).
uint16_t rawSamples[NUM_SAMPLES];

// Contiguous 24-byte buffer holding 12-bit packed sample pairs for UART transfer.
uint8_t packedData[PACKED_BYTES];

/**
 * @brief Initializes GPIO directions/idle states, 2 Mbps UART, 4 MHz SPI,
 *        and 16 MHz free-running Timer1 for sub-microsecond sample pacing.
 */
void setup() {
  // Configure Port B directions:
  //   PB0 (D8)  : Output (MOSFET control, kept LOW)
  //   PB2 (D10) : Output (ADC ~CS, active LOW)
  //   PB3 (D11) : Output (SPI MOSI pin must be output for hardware SPI master mode)
  //   PB4 (D12) : Input  (ADC SDATA -> MISO)
  //   PB5 (D13) : Output (ADC SCLK -> SCK)
  DDRB |= (1 << PB0) | (1 << PB2) | (1 << PB3) | (1 << PB5);
  DDRB &= ~(1 << PB4);

  // Set safe initial logic levels: MOSFET off (LOW) and ADC deselected (~CS = HIGH).
  PORTB &= ~(1 << PB0);
  PORTB |= (1 << PB2);

  // Configure USART0 for 2,000,000 baud (8N1) using double-speed mode (U2X0 = 1).
  // Formula: BAUD = F_CPU / (8 * (UBRR0 + 1)) -> 16,000,000 / (8 * (0 + 1)) = 2,000,000 bps.
  UBRR0H = 0;
  UBRR0L = 0;
  UCSR0A = (1 << U2X0);
  UCSR0B = (1 << TXEN0);                 // Enable transmitter only; no RX or TX interrupts needed
  UCSR0C = (1 << UCSZ01) | (1 << UCSZ00); // 8 data bits, no parity, 1 stop bit (8N1)

  // Configure hardware SPI in Master Mode at F_CPU / 4 = 4 MHz (max ADC121S021 SCLK).
  // CPOL = 1, CPHA = 1 (SPI Mode 3) aligns data capture with ADC121S021 clocking.
  // SPR1 = 0, SPR0 = 0, SPI2X = 0 selects the /4 clock prescaler.
  SPCR = (1 << SPE) | (1 << MSTR) | (1 << CPOL) | (1 << CPHA);
  SPSR &= ~(1 << SPI2X);

  // Configure Timer1 in normal mode with prescaler = 1 (16 MHz clock, 62.5 ns per tick).
  // TCNT1 is cleared right before each burst and polled directly for deterministic timing.
  TCCR1A = 0;
  TCCR1B = (1 << CS10);
}

/**
 * @brief   Performs a single 16-bit SPI transfer to read one 12-bit sample from ADC121S021.
 * @details Asserts ~CS (PB2) LOW, shifts out two dummy bytes (16 SCLK pulses at 4 MHz = 4.0 us),
 *          deasserts ~CS HIGH, and masks out leading zero/status bits to return a 12-bit value.
 * @return  12-bit unsigned conversion result in range [0, 4095].
 */
static inline uint16_t readADC_Fast() {
  // Assert ~CS low to start the SPI frame and clock out conversion bits on SDATA.
  PORTB &= ~(1 << PB2);

  // Transfer upper byte (4 leading zeros + 4 MSBs of 12-bit sample) over 8 SCLK cycles (2.0 us).
  SPDR = 0x00;
  while (!(SPSR & (1 << SPIF))) {
    // Busy-wait until hardware shift register completes 8 clock cycles
  }
  const uint8_t highByte = SPDR;

  // Transfer lower byte (8 LSBs of 12-bit sample) over the next 8 SCLK cycles (2.0 us).
  SPDR = 0x00;
  while (!(SPSR & (1 << SPIF))) {
    // Busy-wait until second byte transfer completes
  }
  const uint8_t lowByte = SPDR;

  // Deassert ~CS high to terminate the SPI transaction.
  PORTB |= (1 << PB2);

  // Combine both bytes and mask to the 12 valid data bits (bits 11..0).
  return (((static_cast<uint16_t>(highByte) << 8) | lowByte) & 0x0FFFU);
}

/**
 * @brief Executes one deterministic acquisition-and-transmit cycle:
 *        1) Masks interrupts and keeps MOSFET (D8) LOW.
 *        2) Captures 16 ADC samples at 0, 5, 10, ..., 75 us via Timer1.
 *        3) Packs sixteen 12-bit samples into twenty-four 8-bit bytes.
 *        4) Streams all 24 bytes over UART at 2 Mbps and waits for full wire completion.
 */
void loop() {
  // Disable global interrupts so ISRs cannot introduce timing jitter during burst capture/TX.
  cli();

  // Keep MOSFET gate drive (D8 / PB0) deasserted (LOW) across the entire cycle.
  PORTB &= ~(1 << PB0);

  // Reset Timer1 counter to establish t = 0 us at the start of sample 0.
  TCNT1 = 0;

  // Capture 16 samples spaced every 5 us (80 timer ticks): 0, 5, ..., 75 us.
  // Each readADC_Fast() call takes ~4.0 us, leaving ~1.0 us before the next 5 us mark.
  for (uint8_t i = 0; i < NUM_SAMPLES; ++i) {
    const uint16_t targetTicks = static_cast<uint16_t>(i) * SAMPLE_INTERVAL_TICKS;

    // Spin until Timer1 reaches the scheduled sample timestamp (unsigned wrap-safe comparison).
    while (static_cast<uint16_t>(TCNT1 - targetTicks) >= 0x8000U) {
      // Wait for exact tick boundary
    }

    rawSamples[i] = readADC_Fast();
  }

  // Pack two 12-bit samples (24 bits total) into three 8-bit bytes to eliminate unused bits:
  //   Byte 0: [s1_11 .. s1_4]
  //   Byte 1: [s1_3  .. s1_0] [s2_11 .. s2_8]
  //   Byte 2: [s2_7  .. s2_0]
  uint8_t outIdx = 0;
  for (uint8_t i = 0; i < NUM_SAMPLES; i += 2) {
    const uint16_t s1 = rawSamples[i];
    const uint16_t s2 = rawSamples[i + 1];

    packedData[outIdx++] = static_cast<uint8_t>(s1 >> 4);
    packedData[outIdx++] = static_cast<uint8_t>(((s1 & 0x0FU) << 4) | ((s2 >> 8) & 0x0FU));
    packedData[outIdx++] = static_cast<uint8_t>(s2 & 0xFFU);
  }

  // Transmit all 24 packed bytes sequentially over USART0 at 2,000,000 baud (~120 us total).
  for (uint8_t i = 0; i < PACKED_BYTES; ++i) {
    while (!(UCSR0A & (1 << UDRE0))) {
      // Wait until UDR0 transmit data register is empty and ready for the next byte
    }
    UDR0 = packedData[i];
  }

  // Clear any stale TXC0 flag and wait until the final stop bit exits the TX pin.
  UCSR0A |= (1 << TXC0);
  while (!(UCSR0A & (1 << TXC0))) {
    // Wait for complete physical transmission of all 240 bits (~120 us)
  }
  UCSR0A |= (1 << TXC0);

  // Re-enable global interrupts once time-critical burst handling is complete.
  sei();

  // Inter-burst pause before starting the next waveform cycle (adjust to match waveform repetition rate).
  delay(1);
}