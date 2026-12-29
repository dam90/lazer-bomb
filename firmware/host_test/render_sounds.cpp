// Writes a WAV file of a whole run (arm, 5 s countdown, spray, cooldown) and a cancel.
#include <cstdio>
#include <vector>

#include "effects.h"

int main(int argc, char **argv) {
  if (argc != 2) return 1;
  using grenade::State;
  effects::Synth y;
  std::vector<int16_t> pcm;
  struct { State s; uint32_t ms; } run[] = {{State::SAFE, 1000}, {State::ARMED, 5000}, {State::SPRAYING, 10000}, {State::COOLDOWN, 3000},
                                            {State::SAFE, 1000}, {State::ARMED, 1500}, {State::SAFE, 1000}};
  for (auto &r : run) {
    y.enter(r.s, r.s == State::ARMED ? 5000 : 0);
    for (uint32_t i = 0; i < r.ms * 16; i++) pcm.push_back(static_cast<int16_t>(y.next() * 32000));
  }
  FILE *f = fopen(argv[1], "wb");
  if (!f) return 1;
  uint32_t bytes = static_cast<uint32_t>(pcm.size() * 2);
  auto u32 = [&](uint32_t v) { for (int i = 0; i < 4; i++) fputc(v >> (8 * i) & 255, f); };
  auto u16 = [&](uint32_t v) { fputc(v & 255, f); fputc(v >> 8 & 255, f); };
  fputs("RIFF", f); u32(36 + bytes); fputs("WAVEfmt ", f); u32(16); u16(1); u16(1);
  u32(effects::SAMPLE_RATE); u32(effects::SAMPLE_RATE * 2); u16(2); u16(16); fputs("data", f); u32(bytes);
  for (int16_t v : pcm) u16(static_cast<uint16_t>(v));
  fclose(f);
}
