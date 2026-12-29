// Runs on a computer: checks the protocol against real captures, and the state machine.
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>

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
  printf("all host tests passed\n");
}
