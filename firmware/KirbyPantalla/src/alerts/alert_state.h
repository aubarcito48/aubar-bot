#pragma once
#include <stdint.h>
enum class AlertColor { Off, Red, Green };

// Independent of portrait state. Unsigned subtraction also handles millis wrap.
class AlertState {
 public:
  void set(bool red, uint32_t now) { setColor(red?AlertColor::Red:AlertColor::Off,now); }
  bool setColor(AlertColor color,uint32_t now) {
    update(now);
    if(color==AlertColor::Green && color_==AlertColor::Red) return false;
    color_=color; started_=now; return true;
  }
  void update(uint32_t now) {
    if(active() && static_cast<uint32_t>(now-started_)>=5000U) color_=AlertColor::Off;
  }
  bool active() const { return color_!=AlertColor::Off; }
  AlertColor color() const { return color_; }
 private:
  AlertColor color_=AlertColor::Off;
  uint32_t started_=0;
};
