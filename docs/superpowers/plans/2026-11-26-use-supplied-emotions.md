# Use supplied smile and anger footage

User requests using existing videos only; no further generation.
Keep approved neutral speech unchanged. Social smile uses the new talking take,
not neutral footage with a small bias. Anger uses only the short firm-mouth
passage before the source starts smiling. Complete moving frames, original
background, no mouth patches. Explicit anger only; other automatic emotions paused.

- [x] Export reproducible selected whole frames for smile and anger with provenance.
- [x] Use optional full clips in desktop playback, close mouths on existing audio
  pauses, blend back to neutral, clear on cancel/replay and next normal reply.
- [x] Include the same selected sources in firmware; no replay on USB heartbeat.
- [x] Test default/missing clips, explicit requests, original neutral regression.
- [x] Render real-voice preview, compile and verify limits before any device upload.

Limits: the angry source has only a short consistently firm speaking passage;
long replies can reveal repetition. This is not phoneme-level lip sync. The
source audio is not used; retain Kokoro's current voice.

Validation: 82 unittests passed. Reviewed four-turn real-Kokoro render: greeting,
explicit angry answer, neutral followup and farewell (17.58 seconds). The selected
angry loop is visibly firm but limited; no claim of perfect acting or phoneme sync.
Bank: 1204 frames, 176 colors, 11,842,792 bytes. First 1146 IDs unchanged.
Firmware compile passed: 12,203,313 / 12,582,912 bytes (96%). Confirmed embedded
symbol size 0xb4b4e8 equals the current bank size, avoiding stale .incbin cache.
Added asset SHA256 to assembly source and symbol size directive to make future
bank changes rebuild correctly. Original decoded sources are preserved. Demo:
tmp/supplied-emotions-demo/index.html. Neutral image palette changes from 192 to
176 colors to accommodate the added frames within the existing flash partition.

Uploaded on COM3, flash hash verified. PORTRAIT diagnostics confirmed frames in
the new social (1163..1203) and angry (1146..1162) groups with zero decode errors.
Stopped voice and restored manual neutral after the bounded hardware test.
