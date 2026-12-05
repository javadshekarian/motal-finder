#include <Arduino.h>
#include <avr/interrupt.h>

#define SAMPLE_COUNT 16
#define ADC_CS_BIT  PD5
#define ADC_CS_MASK _BV(ADC_CS_BIT)

uint16_t samples[SAMPLE_COUNT];
bool discardFirstFrame = true;

struct Timer0Backup {
    uint8_t tccr0a;
    uint8_t tccr0b;
    uint8_t tcnt0;
    uint8_t ocr0a;
    uint8_t ocr0b;
    uint8_t timsk0;
    bool tov0;
};

void startSampleClock(Timer0Backup &b) {
    uint8_t oldSREG = SREG;
    cli();
    b.tccr0a = TCCR0A;
    b.tccr0b = TCCR0B;
    b.tcnt0  = TCNT0;
    b.ocr0a  = OCR0A;
    b.ocr0b  = OCR0B;
    b.timsk0 = TIMSK0;
    b.tov0   = (TIFR0 & _BV(TOV0)) != 0;
    TIMSK0 = 0;
    TCCR0B = 0;
    TCCR0A = 0;
    DDRD |= _BV(DDD5);
    PORTD |= _BV(PORTD5);
    TCNT0 = 79;
    OCR0A = 79;
    OCR0B = 78;
    TIFR0 = _BV(TOV0) |
            _BV(OCF0A) |
            _BV(OCF0B);
    TCCR0A = _BV(COM0B1) |
             _BV(COM0B0) |
             _BV(WGM01) |
             _BV(WGM00);
    TCCR0B = _BV(WGM02) | _BV(CS00);
    SREG = oldSREG;
}

bool waitNextSample() {
    uint8_t marker = TCNT0;
    if (marker <= 8 || (PIND & ADC_CS_MASK)) {
        return false;
    }
    while (TCNT0 >= marker) {
    }
    if (TCNT0 > 8 || (PIND & ADC_CS_MASK)) {
        return false;
    }
    return true;
}

void stopSampleClock(Timer0Backup &b) {
    uint8_t oldSREG = SREG;
    cli();
    TCCR0B = 0;
    TCCR0A &= ~(_BV(COM0B1) | _BV(COM0B0));
    PORTD |= _BV(PORTD5);
    TCCR0A = 0;
    OCR0A = b.ocr0a;
    OCR0B = b.ocr0b;
    TCNT0 = b.tcnt0;
    TCCR0A = b.tccr0a;
    TCCR0B = b.tccr0b;
    TIMSK0 = b.timsk0;
    uint8_t clearFlags = _BV(OCF0A) | _BV(OCF0B);
    if (!b.tov0) {
        clearFlags |= _BV(TOV0);
    }
    TIFR0 = clearFlags;
    SREG = oldSREG;
}

bool capture16() {
    Timer0Backup timerBackup;
    startSampleClock(timerBackup);
    uint8_t outputIndex = 0;
    uint16_t previousSample = 0;
    uint8_t frameCount = discardFirstFrame ? 17 : 16;
    uint8_t firstStoreFrame = discardFirstFrame ? 2 : 1;
    bool success = true;
    for (uint8_t frame = 0; frame < frameCount; frame++) {
        if (frame == 0) {
            while (PIND & ADC_CS_MASK) {
            }
            if (TCNT0 > 8) {
                success = false;
                break;
            }
        } else {
            if (!waitNextSample()) {
                success = false;
                break;
            }
        }
        SPDR = 0;
        if (frame >= firstStoreFrame) {
            if (outputIndex >= SAMPLE_COUNT) {
                success = false;
                break;
            }
            samples[outputIndex++] = previousSample;
        }
        while (!(SPSR & _BV(SPIF))) {
        }
        uint8_t highByte = SPDR;
        SPDR = 0;
        while (!(SPSR & _BV(SPIF))) {
        }
        uint8_t lowByte = SPDR;
        if (PIND & ADC_CS_MASK) {
            success = false;
            break;
        }
        previousSample =
            ((((uint16_t)highByte << 8) | lowByte) & 0x0FFF);
    }
    stopSampleClock(timerBackup);
    if (!success) {
        discardFirstFrame = true;
        return false;
    }
    if (outputIndex >= SAMPLE_COUNT) {
        discardFirstFrame = true;
        return false;
    }
    samples[outputIndex++] = previousSample;
    if (outputIndex != SAMPLE_COUNT) {
        discardFirstFrame = true;
        return false;
    }
    discardFirstFrame = false;
    return true;
}

void setup() {
    pinMode(LED_BUILTIN, OUTPUT);
    Serial.begin(2000000);
    DDRB |= _BV(DDB2) |
            _BV(DDB3) |
            _BV(DDB5);
    DDRB &= ~_BV(DDB4);
    PORTB |= _BV(PB2);
    PORTB &= ~(_BV(PB3) | _BV(PB4) | _BV(PB5));
    SPCR = _BV(SPE) | _BV(MSTR);
    SPSR = 0;
    DDRD |= _BV(DDD5);
    PORTD |= _BV(PORTD5);
}

void loop() {
    if (!capture16()) {
        digitalWrite(LED_BUILTIN, HIGH);
        while (true) {
        }
    }
    Serial.write(
        (const uint8_t*)samples,
        sizeof(samples)
    );
    Serial.flush();
}
