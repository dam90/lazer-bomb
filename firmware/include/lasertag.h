// lasertag.h
#pragma once
#include <stddef.h>
#include <stdint.h>

namespace lasertag {

enum Team : uint8_t { BLUE = 1, RED = 2, GREEN = 3, WHITE = 4 };
enum Mode : uint8_t { SINGLE = 1, MG_LASER = 2, PLASMA = 3 };

constexpr uint8_t  DEFAULT_ID  = 0x36;
constexpr uint8_t  MAGIC       = 0xAA;
constexpr uint16_t HEADER_US   = 1550;
constexpr uint16_t ZERO_US     = 405;
constexpr uint16_t ONE_US      = 770;
constexpr uint16_t SPLIT_US    = 580;
constexpr size_t   FRAME_BYTES = 5;
constexpr size_t   FRAME_LEN   = 41;  // header + 40 bits

inline uint8_t checksum(const uint8_t *b) {
  return static_cast<uint8_t>(b[0] + b[1] + b[2] + b[3] - 0xE2);
}

// Fills out[] with alternating mark/space durations, starting with a mark.
inline void encode(uint8_t team, uint8_t mode, uint16_t out[FRAME_LEN],
                   uint8_t id = DEFAULT_ID) {
  uint8_t b[FRAME_BYTES] = {id, MAGIC, team, mode, 0};
  b[4] = checksum(b);
  out[0] = HEADER_US;
  for (size_t i = 0; i < 40; i++) {
    bool one = (b[i / 8] >> (7 - i % 8)) & 1;
    out[i + 1] = one ? ONE_US : ZERO_US;
  }
}

// Takes durations in microseconds, starting with the header mark.
// Returns true only for a well-formed frame with a valid checksum.
inline bool decode(const uint16_t *in, size_t len, uint8_t b[FRAME_BYTES]) {
  for (size_t i = 0; i < FRAME_BYTES; i++) b[i] = 0;
  if (len != FRAME_LEN || in[0] < 1300 || in[0] > 1800) return false;
  for (size_t i = 0; i < 40; i++) {
    uint16_t us = in[i + 1];
    if (us < 200 || us > 1000) return false;
    b[i / 8] = static_cast<uint8_t>((b[i / 8] << 1) | (us > SPLIT_US));
  }
  return b[1] == MAGIC && b[4] == checksum(b);
}

}  // namespace lasertag
