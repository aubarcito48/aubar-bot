#pragma once
#include <stdint.h>
enum rgb_led_color_order_t { LED_COLOR_ORDER_RGB, LED_COLOR_ORDER_GRB };
inline uint8_t testLedPin=0,testLedRed=0,testLedGreen=0,testLedBlue=0;
inline rgb_led_color_order_t testLedOrder=LED_COLOR_ORDER_GRB;
inline void rgbLedWriteOrdered(uint8_t pin,rgb_led_color_order_t order,uint8_t red,uint8_t green,uint8_t blue) {
  testLedPin=pin; testLedOrder=order; testLedRed=red; testLedGreen=green; testLedBlue=blue;
}
