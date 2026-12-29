// Grenade state machine. No hardware dependencies, so it can be tested on a computer.
#pragma once
#include <stdint.h>

#include "lasertag.h"

namespace grenade {

enum class State : uint8_t { SAFE, ARMED, SPRAYING, COOLDOWN };

constexpr uint32_t SPRAY_MS = 10000;
constexpr uint32_t COOLDOWN_MS = 3000;
constexpr uint32_t MIN_DELAY_MS = 1000;
constexpr uint32_t MAX_DELAY_MS = 30000;

// Delay knob: ten equal steps, 1 s to 10 s.
inline uint32_t knob_delay_ms(int mv, int full_mv) {
  if (mv < 0) mv = 0;
  int step = mv * 10 / full_mv;
  if (step > 9) step = 9;
  return static_cast<uint32_t>(step + 1) * 1000;
}

class Fsm {
 public:
  State state() const { return state_; }
  bool hits_all() const { return hits_all_; }
  lasertag::Team team() const { return team_; }  // only used when !hits_all()
  uint32_t delay_ms() const { return delay_ms_; }

  // Settings are locked unless SAFE, so a knock in flight cannot change them.
  bool set_hits_all() {
    if (state_ != State::SAFE) return false;
    hits_all_ = true;
    return true;
  }
  // Spares team t by sending only its own codes.
  bool set_team(lasertag::Team t) {
    if (state_ != State::SAFE) return false;
    hits_all_ = false;
    team_ = t;
    return true;
  }
  bool set_delay(uint32_t ms) {
    if (state_ != State::SAFE || ms < MIN_DELAY_MS || ms > MAX_DELAY_MS) return false;
    delay_ms_ = ms;
    return true;
  }

  bool arm(uint32_t now) {
    if (state_ != State::SAFE) return false;
    state_ = State::ARMED;
    since_ = now;
    return true;
  }
  // Also stops a spray that is under way.
  bool cancel() {
    if (state_ != State::ARMED && state_ != State::SPRAYING) return false;
    state_ = State::SAFE;
    return true;
  }

  // Call often. Unsigned subtraction stays correct when the ms counter wraps.
  void tick(uint32_t now) {
    uint32_t in_state = now - since_;
    if (state_ == State::ARMED && in_state >= delay_ms_) {
      enter(State::SPRAYING, now);
    } else if (state_ == State::SPRAYING && in_state >= SPRAY_MS) {
      enter(State::COOLDOWN, now);
    } else if (state_ == State::COOLDOWN && in_state >= COOLDOWN_MS) {
      enter(State::SAFE, now);
    }
  }

  uint32_t remaining_ms(uint32_t now) const {
    if (state_ != State::ARMED) return 0;
    uint32_t used = now - since_;
    return used >= delay_ms_ ? 0 : delay_ms_ - used;
  }

 private:
  void enter(State s, uint32_t now) {
    state_ = s;
    since_ = now;
  }

  State state_ = State::SAFE;
  bool hits_all_ = true;
  lasertag::Team team_ = lasertag::RED;
  uint32_t delay_ms_ = 4000;
  uint32_t since_ = 0;
};

}  // namespace grenade
