# Brief smile at conversational boundaries

Approved: greet/farewell with a subtle smile during voice, then normal speech.
Use whole frames from the existing speech video (smile starts around offset 36),
not a separate gesture, static emotional face, or new artwork. Keep original
background and all other automatic emotions paused. Preserve every spoken word,
voice speed/energy, and a single synthesis call for the complete answer.

- [x] Conservatively recognize real greeting/farewell pairs, excluding literal
  repetition, quoted examples, explicit acting and sensitive/supportive greetings.
- [x] Mark one neutral segment with local delivery social-smile. Bias first
  1.25 seconds toward native smiling speech, then continuous normal frames.
- [x] Add optional SPEECH smile USB extension, with fallback for older firmware.
  Firmware plays native smiling speech entry once, not once per heartbeat.
- [x] Test routing, cancel/replay, repeated leases, and bounded visual motion.
- [x] Render greeting/ordinary/farewell demo, compile ESP32 firmware and verify.

Desktop keeps audio activity closures. ESP32 uses its local speech clock and
existing renewable lease; this change does not claim phoneme synchronization.

Validation: 77 Python tests passed. C++ constexpr lease/expiry/stop checks compiled
with the ESP32 toolchain. ESP32 build: 11,665,289 bytes (92%). Uploaded on COM3;
esptool verified the hash and reset the board. New SPEECH smile, repeat lease and
SPEECH off acknowledged by the device. PORTRAIT diagnostics recorded separately.
Rendered 12.75-second greeting/ordinary/farewell sequence with real Kokoro and
controlled replies, reviewed complete frames in tmp/social-smile-review. No
separate visual pose event or synthesis split introduced. Mild smile selection is
an initial aesthetic trial, not a claim that every emotional expression is solved.
Quiet closure ratio: 100%, 89.5%, 89.5%; source-clock mismatches: zero in all
three examples. Explicit acting still precedes social cues; other automatic
emotions remain paused. Older firmware gracefully rejects the new extension and
retains ordinary speech. Previous firmware is in build/original-background-output.
Restart the PC panel to load the updated production director and USB support.
