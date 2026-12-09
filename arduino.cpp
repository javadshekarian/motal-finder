
#include <Arduino.h>
#include <SPI.h>
#include <avr/interrupt.h>
#include <avr/io.h>

#define SAMPLE_COUNT 16

#define MOSFET_BIT PB0
#define CS_BIT     PB2

#define MOSFET_ON_TICKS 640
#define SAMPLE_STEP_TICKS 80

// Compensation for software polling and GPIO edge latency.
#define SAMPLE_EDGE_COMP_TICKS 10

uint16_t samples[SAMPLE_COUNT];
uint8_t txBuffer[24];

static inline __attribute__((always_inline))
uint16_t readADC12()
{
    SPDR = 0;

    while (!(SPSR & _BV(SPIF))) {}

    uint8_t highByte = SPDR;

    SPDR = 0;

    while (!(SPSR & _BV(SPIF))) {}

    uint8_t lowByte = SPDR;

    uint16_t value =
        ((uint16_t)highByte << 8) | lowByte;

    return value & 0x0FFF;
}

static inline __attribute__((always_inline))
void waitUntil(uint16_t target)
{
    while ((int16_t)(TCNT1 - target) < 0) {}
}

void packSamples()
{
    uint8_t p = 0;

    for (uint8_t i = 0; i < SAMPLE_COUNT; i += 2)
    {
        uint16_t a = samples[i];
        uint16_t b = samples[i + 1];

        txBuffer[p++] = a >> 4;

        txBuffer[p++] =
            ((a & 0x000F) << 4) | (b >> 8);

        txBuffer[p++] = b & 0x00FF;
    }
}

void setup()
{
    pinMode(8, OUTPUT);
    pinMode(10, OUTPUT);

    digitalWrite(8, LOW);
    digitalWrite(10, HIGH);

    SPI.begin();

    // SPI Mode 0, MSB first, F_CPU / 4 = 4 MHz
    SPSR = 0;
    SPCR = _BV(SPE) | _BV(MSTR);

    Serial.begin(2000000UL);

    // Timer1: normal mode, prescaler = 1
    TCCR1A = 0;
    TCCR1B = _BV(CS10);
    TIMSK1 = 0;
}

void loop()
{
    cli();

    // Reset Timer1
    TCNT1 = 0;

    // MOSFET ON
    PORTB |= _BV(MOSFET_BIT);

    // 40 microseconds = 640 timer ticks
    while (TCNT1 < MOSFET_ON_TICKS) {}

    // MOSFET OFF and ADC CS LOW
    PORTB &= ~(_BV(MOSFET_BIT) | _BV(CS_BIT));

    // Reference time for sampling
    uint16_t sampleStart = TCNT1;

    // Sample 0: 0 us
    samples[0] = readADC12();

    PORTB |= _BV(CS_BIT);

    // Samples 1 to 15
    for (uint8_t i = 1; i < SAMPLE_COUNT; i++)
    {
        uint16_t target =
            sampleStart +
            (uint16_t)i * SAMPLE_STEP_TICKS -
            SAMPLE_EDGE_COMP_TICKS;

        waitUntil(target);

        // Start ADC conversion
        PORTB &= ~_BV(CS_BIT);

        // Read 12-bit result using 16 SCLK clocks
        samples[i] = readADC12();

        // End ADC transaction
        PORTB |= _BV(CS_BIT);
    }

    // Pack 16 x 12-bit samples into 24 bytes
    packSamples();

    // No more timing-critical acquisition work
    sei();

    // Send exactly 24 bytes
    Serial.write(txBuffer, sizeof(txBuffer));

    // Wait until the physical transmission is complete
    Serial.flush();

    // MOSFET remains OFF until the next iteration
}
