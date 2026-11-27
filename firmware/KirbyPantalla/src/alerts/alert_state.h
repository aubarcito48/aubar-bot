#pragma once
#include <stdint.h>

// Independent of portrait state. Unsigned subtraction also handles millis wrap.
class AlertState {
 public:
  void set(bool red, uint32_t now) { active_=red; started_=now; }
  void update(uint32_t now) {
    if(active_ && static_cast<uint32_t>(now-started_)>=5000U) active_=false;
  }
  bool active() const { return active_; }
 private:
  bool active_=false;
  uint32_t started_=0;
};
