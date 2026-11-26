# Restore expressive speech without discarding new work

User authorization: integrate the previously working expression/speech behavior,
retain the new director, policy, clips support and audit for later improvement.
Implementation runs locally in this session.

- [x] Restore the historical soft-edge mouth composition for compatible emotional faces. Full-frame emotional clips retain priority.
- [x] Keep directional staging and brief reactions from the new policy. Centered speech chooses an emotional face rather than universally neutralizing it.
- [x] Keep a constructor switch for the previous neutral-speech implementation so both approaches remain comparable.
- [x] Distinguish full clip, historical composition, animated pose without speech articulation, and neutral fallback in diagnostics and the audit.
- [x] Verify expression retention outside the mouth, moving mouth pixels, neutral reset, cancellation, multi-segment changes and full-clip priority. Run all regressions.
- [x] Re-run the same 24 controlled prompts, inspect a comparison and export a narrated video/report without Groq.

Known historical limits: composed emotional faces are held poses with a moving
mouth, not fully animated emotional speech. Curiosity has an existing animated
upward-looking pose but no compatible speech-mouth rig: preserve that historical
pose and report missing articulation rather than label it as successful lip sync.
No firmware flash or replacement of project history is required.

## Validation

- 52 unit/integration regressions pass, including outside-mouth face preservation,
  actual mouth motion on eight native rigs, full-frame clip priority, neutral
  reset, emotion changes without resetting speech, and closed-mouth pauses that
  preserve the emotion instead of replaying its entrance.
- Offscreen Qt window integration confirms angry/sad historical speech support.
- Same 24 controlled prompts: 24 expected actions selected. Twelve cases use the
  restored composition; seven retain the original curiosity animation without
  lip articulation; five are neutral, gaze, formatting or brief fear controls.
- No emotional case falls back to the neutral speech footage. This does not
  certify naturalness, whole-face animation or phoneme synchronization.
- Visual comparison of angry, sad, suspicious and shy speech reviewed against
  the previous neutral rendering; reports and narrated videos are under
  `tmp/speech-audit-restored-2026-11-26`.
- Final 24-case video rendering reuses the unchanged real Kokoro PCM recordings
  and timing from the first restored run to include the pause fix without
  repeating synthesis. No live Groq, USB, microphone or speakers were used.
- Physical ESP32 firmware was already using historical composition and was not
  flashed. Restart the running desktop app to load these Python changes.
