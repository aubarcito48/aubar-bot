# Remove the repeated angry chewing cycle

User reviewed recording 17.34 and approved prioritizing natural continuity.
Use one consecutive native passage, source frames 30..118, and play it once.
After it resolves, blend into ordinary audio-clock speech instead of repeating
or holding a talking face. Do not jump to a distant closed-mouth pose on each
pause. Source brow can soften; accept that rather than manufacturing motion.

For mixed greeting/repeat-angry/farewell input, scope an exact repeated target
from its own instruction line to the matching answer substring. Preserve all
words; use neutral for prefix and suffix. If the target cannot be matched,
abstain from global anger rather than applying it to greetings. Single explicit
angry requests retain their existing behavior. Other emotions remain paused.

- [x] Extend native selection, playback once and segment-local clip clock.
- [x] Scope exact repeated text within mixed requests and test exclusions.
- [x] Apply once-only passage to ESP32, keep old frame IDs and original background.
- [x] Render long/mixed utterance, verify no source wraps, compile and device-check.

No new videos. Naturalness still requires user review; native mouth shapes are
not phoneme synchronization. Keep previous firmware for rollback.

Validation: 88 unit tests passed. Reproduced the mixed message from recording
17.34: neutral greeting, angry target, neutral farewell. Rendered 21.625 seconds
of real-Kokoro playback including a long explicit angry answer; source frame
indices never move backwards or restart during each angry segment. Neutral
followup has no emotional clip. Head/body motion remains native full-frame.
Reviewed contact sheet of transitions and source progression. The original
softer mouth shapes are accepted, not claimed eliminated. Demo and traces:
tmp/natural-anger-demo/index.html and results.json.

Bank: 1276 frames, 160 shared colors, 11,526,089 bytes. Original first 1146 frame
IDs preserved. Firmware compile: 11,887,905 / 12,582,912 bytes (94%). Embedded
symbol size 0xafdfc9 matches bank size. Previous firmware: build/supplied-emotions-output.

Uploaded on COM3; flash hash verified. Renewed speech leases preserved one
forward angry passage, then ordinary speech without restart; zero decode errors.
Started with neutral speech before anger to check the segment-local clock.
Stopped speech and restored neutral after the test. Hardware trace: [1166, 1184, 1201, 1219, 584, 603, 621, 639]
