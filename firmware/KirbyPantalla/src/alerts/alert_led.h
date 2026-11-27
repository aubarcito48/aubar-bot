#pragma once
#include "esp32-hal-rgb-led.h"
#include "alert_state.h"

// This Waveshare unit uses RGB wire order. Arduino's generic ESP32-S3 default
// is GRB: relying on it made a logical red command illuminate physical green.
inline void writeIndicatorLed(AlertColor color) {
  rgbLedWriteOrdered(38,LED_COLOR_ORDER_RGB,color==AlertColor::Red?48:0,color==AlertColor::Green?48:0,0);
}
inline void writeAlertLed(bool active) { writeIndicatorLed(active?AlertColor::Red:AlertColor::Off); }
