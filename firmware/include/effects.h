// Light and sound effects. No hardware dependencies, so they can be tested, and
// listened to, on a computer.
#pragma once
#include <math.h>
#include <stdint.h>

#include "grenade_fsm.h"

namespace effects {

using grenade::State;

struct Rgb { uint8_t r, g, b; };

constexpr int STATUS_COUNT = 2;       // the first lights sit under the control plate
constexpr uint32_t LIGHT_MAX_MA = 350;  // cap for all lights together

// ---- Light ----

// A smooth wave: 0 at x = 0, 255 at x = 128, back to 0 at x = 256.
inline int wave(uint32_t x) {
  int t = x & 255;
  if (t > 127) t = 255 - t;
  int v = t * t * (384 - 2 * t) / 8192;  // smoothstep
  return v > 255 ? 255 : v;
}

// Hue 0-255 around the rainbow, value 0-255.
inline Rgb hue(uint32_t h, int v) {
  int s = (h & 255) * 6, f = s & 255;
  int up = v * f / 255, down = v * (255 - f) / 255;
  uint8_t V = static_cast<uint8_t>(v), U = static_cast<uint8_t>(up), D = static_cast<uint8_t>(down);
  switch (s >> 8) {
    case 0: return {V, U, 0};
    case 1: return {D, V, 0};
    case 2: return {0, V, U};
    case 3: return {0, D, V};
    case 4: return {U, 0, V};
    default: return {V, 0, D};
  }
}

inline uint32_t current_ma(const Rgb *px, int n) {
  uint32_t sum = 0;
  for (int i = 0; i < n; i++) sum += px[i].r + px[i].g + px[i].b;
  return sum * 20 / 255;  // about 20 mA per colour at full brightness
}

// t = ms since this state began. The whole body never flashes more than three
// times a second, because fast full-field flashing can trigger seizures.
inline void render(State s, uint32_t t, uint32_t delay_ms, Rgb *px, int n) {
  for (int i = 0; i < n; i++) {
    bool status = i < STATUS_COUNT;
    uint32_t at = static_cast<uint32_t>(i - STATUS_COUNT) * 32;  // one stick is one full wave
    switch (s) {
      case State::SAFE:  // slow rainbow
        px[i] = status ? Rgb{0, 12, 0} : hue(t / 32 + at / 2, 30 + wave(t / 16 + at) / 6);
        break;
      case State::ARMED: {  // amber turning red, climbing faster and faster
        uint32_t done = delay_ms ? (t < delay_ms ? t : delay_ms) * 255 / delay_ms : 255;
        uint32_t climb = t / 5 + t * done / 1500;
        int v = 20 + wave(at - climb) * static_cast<int>(100 + done / 2) / 255;
        px[i] = status ? Rgb{90, static_cast<uint8_t>(35 - done * 35 / 255), 0} : hue(24 - done * 24 / 255, v);
        break;
      }
      case State::SPRAYING: {  // white burst, then swirling cyan and violet plasma
        int swirl = (wave(at + t / 3) + wave(at * 2 - t / 2)) / 2;
        Rgb c = hue(125 + swirl * 85 / 255, 90 + swirl * 130 / 255);
        int burst = t < 600 ? 255 - static_cast<int>(t) * 255 / 600 : 0;
        px[i] = {static_cast<uint8_t>(c.r + (255 - c.r) * burst / 255), static_cast<uint8_t>(c.g + (255 - c.g) * burst / 255),
                 static_cast<uint8_t>(c.b + (255 - c.b) * burst / 255)};
        break;
      }
      case State::COOLDOWN: {  // fading blue
        uint32_t left = t < grenade::COOLDOWN_MS ? grenade::COOLDOWN_MS - t : 0;
        px[i] = {0, 0, static_cast<uint8_t>(status ? 20 : 8 + left * 110 / grenade::COOLDOWN_MS)};
        break;
      }
    }
  }
  uint32_t ma = current_ma(px, n);
  if (ma > LIGHT_MAX_MA) {
    for (int i = 0; i < n; i++) {
      px[i].r = static_cast<uint8_t>(px[i].r * LIGHT_MAX_MA / ma);
      px[i].g = static_cast<uint8_t>(px[i].g * LIGHT_MAX_MA / ma);
      px[i].b = static_cast<uint8_t>(px[i].b * LIGHT_MAX_MA / ma);
    }
  }
}

// WS2812B bits as SPI bits at 2.5 MHz: 0 is 100 and 1 is 110. Nine bytes per light.
inline void ws2812_spi(const Rgb *px, int n, uint8_t *out) {
  for (int i = 0; i < n; i++) {
    const uint8_t grb[3] = {px[i].g, px[i].r, px[i].b};
    for (int c = 0; c < 3; c++) {
      uint32_t bits = 0;
      for (int b = 7; b >= 0; b--) bits = bits << 3 | (grb[c] >> b & 1 ? 6u : 4u);
      *out++ = static_cast<uint8_t>(bits >> 16);
      *out++ = static_cast<uint8_t>(bits >> 8);
      *out++ = static_cast<uint8_t>(bits);
    }
  }
}

// ---- Sound ----

constexpr int SAMPLE_RATE = 16000;

class Synth {
 public:
  // Call when the state changes, and once at power-up.
  void enter(State s, uint32_t delay_ms) {
    cancelled_ = s == State::SAFE && (state_ == State::ARMED || state_ == State::SPRAYING);
    state_ = s;
    delay_ms_ = delay_ms;
    n_ = 0;
  }

  // The next sample, -1 to 1.
  float next() {
    uint32_t ms = n_ / (SAMPLE_RATE / 1000);
    float t = static_cast<float>(n_) / SAMPLE_RATE;
    n_++;
    float want = 0, out = 0;  // want = loudness; it glides, so nothing clicks
    switch (state_) {
      case State::SAFE:
        if (cancelled_) {  // two falling notes
          want = ms < 110 || (ms >= 140 && ms < 300) ? 0.4f : 0;
          out = tone(ms < 125 ? 740 : 440);
        } else {  // ready: two rising notes
          want = ms < 80 || (ms >= 100 && ms < 220) ? 0.3f : 0;
          out = tone(ms < 90 ? 880 : 1320);
        }
        break;
      case State::ARMED: {  // beeps that speed up and rise, timed from the bang
        uint32_t left = ms < delay_ms_ ? delay_ms_ - ms : 0;
        uint32_t every = left > 2000 ? 500 : left > 1000 ? 250 : 125;
        want = left > 0 && every - 1 - (left - 1) % every < 50 ? 0.45f : 0;
        out = tone(left > 2000 ? 1000 : left > 1000 ? 1300 : 1700);
        break;
      }
      case State::SPRAYING: {
        float boom = 1 - t / 0.9f;
        boom = boom > 0 ? boom * boom : 0;
        low_ += (0.06f + 0.5f * boom) * (noise() - low_);
        float thump = tone(boom > 0 ? 130 + 420 * boom : 480 + 260 * sine(t * 6.5f) + 90 * sine(t * 17));
        want = 0.8f;
        out = boom > 0 ? boom * (0.55f * thump + 1.1f * low_) + (1 - boom) * 0.35f * thump : 0.35f * thump + 0.5f * low_;
        break;
      }
      case State::COOLDOWN:  // powering down
        want = ms < 900 ? 0.4f * (1 - t / 0.9f) : 0;
        out = tone(ms < 900 ? 900 - 780 * t / 0.9f : 120);
        break;
    }
    level_ += 0.02f * (want - level_);
    if (want == 0 && level_ < 0.0005f) level_ = 0;
    out *= level_;
    return out > 1 ? 1 : out < -1 ? -1 : out;
  }

 private:
  static float sine(float turns) {  // close enough to a sine, and quick without an FPU
    float x = turns - floorf(turns);
    return x < 0.5f ? 16 * x * (0.5f - x) : -16 * (x - 0.5f) * (1 - x);
  }
  float tone(float hz) {
    phase_ += hz / SAMPLE_RATE;
    if (phase_ >= 1) phase_ -= 1;
    return 0.75f * sine(phase_) + 0.25f * sine(3 * phase_);  // harmonics help a tiny speaker
  }
  float noise() {
    seed_ = seed_ * 1664525u + 1013904223u;
    return static_cast<float>(static_cast<int32_t>(seed_)) / 2147483648.0f;
  }

  State state_ = State::SAFE;
  bool cancelled_ = false;
  uint32_t delay_ms_ = 0, n_ = 0, seed_ = 1;
  float phase_ = 0, low_ = 0, level_ = 0;
};

}  // namespace effects
