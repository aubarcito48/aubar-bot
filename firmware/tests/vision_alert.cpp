#include <cassert>
#include <string>
#include "../KirbyPantalla/src/usb/usb_control.h"
#include "../KirbyPantalla/src/alerts/alert_led.h"

struct Port {
  std::string input, output;
  int available() { return static_cast<int>(input.size()); }
  int read() { char c=input[0]; input.erase(0,1); return c; }
  int availableForWrite() { return 256; }
  size_t write(const uint8_t* data,size_t size) {
    output.append(reinterpret_cast<const char*>(data),size); return size;
  }
};

int main() {
  writeAlertLed(true);
  assert(testLedPin==38 && testLedOrder==LED_COLOR_ORDER_RGB);
  assert(testLedRed==48 && testLedGreen==0 && testLedBlue==0);
  writeAlertLed(false);
  assert(testLedRed==0 && testLedGreen==0 && testLedBlue==0);
  AlertState alert;
  AvatarController controller;
  controller.start(0);
  UsbControl usb;
  usb.setAlertState(&alert);
  const auto pose=controller.poseVersion();
  auto send=[&](const char* message,uint32_t now) {
    Port port; port.input=message;
    for(int n=0;n<10;++n) usb.poll(port,controller,now);
    return port.output;
  };
  assert(send("ALERT red\n",100)=="OK APPLIED ALERT red\n");
  assert(alert.active());
  assert(controller.poseVersion()==pose);
  assert(send("ALERT blue\n",200)=="ERR INVALID_ARGUMENT\n");
  alert.update(5099); assert(alert.active());
  alert.update(5100); assert(!alert.active());
  assert(send("ALERT red extra\n",5200)=="ERR INVALID_ARGUMENT\n");
  assert(!alert.active());
  assert(send("ALERT red\n",5300)=="OK APPLIED ALERT red\n");
  assert(send("ALERT off\n",5301)=="OK APPLIED ALERT off\n");
  assert(!alert.active());
  alert.set(true,UINT32_MAX-1000U);
  alert.update(3998); assert(alert.active());
  alert.update(3999); assert(!alert.active());
  assert(send("SPEECH on\n",6000)=="OK APPLIED SPEECH on\n");
  assert(controller.speaking(6000));
  assert(send("ALERT red\n",6001)=="OK APPLIED ALERT red\n");
  assert(controller.speaking(6001));
  assert(send("PING\n",6002)=="OK PONG 4\n");
  assert(send("ALERT green\n",6003)=="OK ALERT HELD red\n");
  assert(alert.color()==AlertColor::Red);
  alert.update(11001);
  assert(send("ALERT green\n",11002)=="OK APPLIED ALERT green\n");
  assert(alert.color()==AlertColor::Green);
  writeIndicatorLed(alert.color());
  assert(testLedOrder==LED_COLOR_ORDER_RGB && testLedRed==0 && testLedGreen==48 && testLedBlue==0);
  assert(send("ALERT red\n",11003)=="OK APPLIED ALERT red\n");
  assert(alert.color()==AlertColor::Red);
  assert(send("ALERT off\n",11004)=="OK APPLIED ALERT off\n");
  assert(send("ALERT green extra\n",11005)=="ERR INVALID_ARGUMENT\n");
  assert(send("ALERT green\n",12000)=="OK APPLIED ALERT green\n");
  alert.update(16999); assert(alert.color()==AlertColor::Green);
  alert.update(17000); assert(alert.color()==AlertColor::Off);
}
