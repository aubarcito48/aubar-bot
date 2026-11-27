#pragma once
#include "esp32-hal-rgb-led.h"

// This Waveshare unit uses RGB wire order. Arduino's generic ESP32-S3 default
// is GRB: relying on it made a logical red command illuminate physical green.
inline void writeAlertLed(bool active) {
  rgbLedWriteOrdered(38,LED_COLOR_ORDER_RGB,active?48:0,0,0);
}
