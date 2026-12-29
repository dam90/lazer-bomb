// Runs on a computer: checks the protocol against real captures, and the state machine.
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>

#include "effects.h"
#include "grenade_fsm.h"

#define CHECK(x) \
  do { if (!(x)) { printf("FAIL line %d: %s\n", __LINE__, #x); exit(1); } } while (0)

static int check_file(const std::string &path, bool exact) {
  std::ifstream f(path);
  CHECK(f.good());
  std::string line, name;
  int n = 0;
  while (std::getline(f, line)) {
    if (line.rfind("name: ", 0) == 0) name = line.substr(6);
    if (line.rfind("data: ", 0) != 0) continue;
    std::istringstream s(line.substr(6));
    std::vector<uint16_t> d;
    int v;
    while (s >> v) d.push_back(v);
    uint8_t b[5], r[5];
    bool ok = lasertag::decode(d.data(), d.size(), b);
    CHECK(ok == (name != "Red_single"));  // the known bad capture
    n++;
    if (!ok) continue;
    uint16_t e[lasertag::FRAME_LEN];
    lasertag::encode(b[2], b[3], e, b[0]);
    CHECK(lasertag::decode(e, lasertag::FRAME_LEN, r));
    for (int i = 0; i < 5; i++) CHECK(b[i] == r[i]);
    if (exact) CHECK(std::vector<uint16_t>(e, e + lasertag::FRAME_LEN) == d);
  }
  return n;
}

static void check_effects() {
  using grenade::State;
  using namespace effects;
  constexpr int N = 18, STEP = 20;
  struct { State s; uint32_t ms; } runs[] = {{State::SAFE, 20000}, {State::ARMED, 1000}, {State::ARMED, 10000},
                                             {State::SPRAYING, 10000}, {State::COOLDOWN, 3000}};
  for (auto &run : runs) {
    // Count dips and rises of the whole body's light: at most 3 in any second.
    std::vector<uint32_t> flashes;
    int low = 1 << 30, high = 0, brightest = 0;
    bool rising = true;
    for (uint32_t t = 0; t < run.ms; t += STEP) {
      Rgb px[N];
      render(run.s, t, run.ms, px, N);
      CHECK(current_ma(px, N) <= LIGHT_MAX_MA);
      int sum = 0;
      for (int i = STATUS_COUNT; i < N; i++) sum += px[i].r + px[i].g + px[i].b;
      if (sum > brightest) brightest = sum;
      if (sum > high) high = sum;
      if (sum < low) low = sum;
      if (rising && sum < high * 9 / 10) { rising = false; low = sum; }
      if (!rising && sum > low * 11 / 10 + 5) { rising = true; high = sum; flashes.push_back(t); }
    }
    CHECK(brightest > 300);
    for (size_t i = 3; i < flashes.size(); i++) CHECK(flashes[i] - flashes[i - 3] >= 1000);
    // Sound: there is some, it never clips, and it is quiet when it should be.
    Synth y;
    y.enter(run.s, run.ms);
    float peak = 0, tail = 0;
    for (uint32_t n = 0; n < run.ms * 16; n++) {
      float v = fabsf(y.next());
      if (v > peak) peak = v;
      if (n > run.ms * 16 - 1600 && v > tail) tail = v;
    }
    printf("state %d: %d flashes in %u ms, sound peak %.2f\n", static_cast<int>(run.s), static_cast<int>(flashes.size()), run.ms, peak);
    CHECK(peak > 0.15f && peak < 1.0f);
    if (run.s == State::SAFE || run.s == State::COOLDOWN) CHECK(tail == 0);
  }
  Rgb one = {0x00, 0xFF, 0x01};
  uint8_t spi[9];
  ws2812_spi(&one, 1, spi);
  const uint8_t want[9] = {0xDB, 0x6D, 0xB6, 0x92, 0x49, 0x24, 0x92, 0x49, 0x26};
  for (int i = 0; i < 9; i++) CHECK(spi[i] == want[i]);
}

int main(int argc, char **argv) {
  CHECK(argc == 2);
  std::string dir = argv[1];
  CHECK(check_file(dir + "/captures/Lasertag.ir", false) == 5);
  CHECK(check_file(dir + "/captures/green_and_white_captures.ir", false) == 2);
  CHECK(check_file(dir + "/Lasertag_remote.ir", true) == 12);

  CHECK(grenade::knob_delay_ms(-5, 2245) == 1000 && grenade::knob_delay_ms(0, 2245) == 1000);
  CHECK(grenade::knob_delay_ms(1130, 2245) == 6000);
  CHECK(grenade::knob_delay_ms(2245, 2245) == 10000 && grenade::knob_delay_ms(3000, 2245) == 10000);

  using grenade::State;
  // The second start time makes the 32-bit ms counter wrap mid-countdown.
  for (uint32_t t0 : {1000u, 0xFFFFFFFFu - 500u}) {
    grenade::Fsm f;
    auto at = [&](uint32_t ms) { f.tick(t0 + ms); return f.state(); };
    CHECK(at(0) == State::SAFE && f.hits_all());
    CHECK(f.set_team(lasertag::GREEN) && !f.hits_all() && f.set_hits_all() && f.hits_all());
    CHECK(f.set_team(lasertag::GREEN) && f.set_delay(2000));
    CHECK(!f.set_delay(0) && !f.set_delay(60000) && f.delay_ms() == 2000);
    CHECK(!f.cancel());
    CHECK(f.arm(t0) && !f.arm(t0));
    CHECK(!f.set_team(lasertag::RED) && !f.set_hits_all() && !f.set_delay(5000));
    CHECK(f.team() == lasertag::GREEN);
    CHECK(at(1999) == State::ARMED && f.remaining_ms(t0 + 1999) == 1);
    CHECK(at(2000) == State::SPRAYING);
    CHECK(!f.arm(t0 + 2001) && !f.set_hits_all() && !f.set_delay(5000));
    CHECK(at(11999) == State::SPRAYING && at(12000) == State::COOLDOWN);
    CHECK(!f.arm(t0 + 12001) && !f.cancel());
    CHECK(at(14999) == State::COOLDOWN && at(15000) == State::SAFE);
    // Cancel while armed, then while spraying.
    CHECK(f.arm(t0 + 16000) && f.cancel() && at(30000) == State::SAFE);
    CHECK(f.arm(t0 + 31000) && at(33000) == State::SPRAYING);
    CHECK(f.cancel() && at(34000) == State::SAFE);
  }
  check_effects();
  printf("all host tests passed\n");
}
