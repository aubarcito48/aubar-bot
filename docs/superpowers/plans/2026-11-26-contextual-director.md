# Local contextual expression selection

Goal: choose Aubar's reaction from the conversation without another Groq request.
Keep text generation and local animation playback separate. Explicit acting
instructions retain priority. Unknown situations remain neutral.

Implementation uses the installed multilingual encoder with local, reviewable
situation/reaction references. Similarity and separation thresholds are conservative
heuristics, not probabilities. This is a first contextual pilot, not a claim of
general emotional understanding or phoneme-level lip synchronization.

- [x] Add contextual encoding without stripping quoted content or changing legacy training inputs.
- [x] Add semantic situation references, bounded recent context and conservative local selection.
- [x] Pass the existing conversation request to Director; preserve generated words and explicit instructions.
- [x] Test situations, changed context, neutral fallback, missing assets and one remote call only.
- [x] Run the local behavior evaluation and existing regression tests. Report limitations.

Initial automatic reactions cover celebration, surprise, sadness, curiosity,
confusion, playfulness and neutral. All catalog commands remain available explicitly.
The existing encoder was trained for semantic similarity, not conversational
reasoning. Short deictic continuations use the previous user turn. Denials abstain
conservatively. Sarcasm, complex negation and long-range context are not solved.
Regression fixtures include examples used to calibrate these heuristics; passing
them is not a held-out estimate of real conversation accuracy.

Validation: 38 unittest tests passed in the project virtual environment. A separate
12-situation evaluation in `tools/avatar/director/evaluate_context.py` matched 11
expected reactions. It abstained on a child's first steps (expected celebration).
References/thresholds were not adjusted to that result. This tiny evaluation is a
smoke check, not a statistical estimate of accuracy. The remote-call regression
uses a mocked text generator and verifies exactly one generation invocation;
all semantic behavior checks run against installed local model assets.

Animation uses the existing gesture -> whole-face speech -> listening sequence.
No downloads, external classification calls, changes to the Groq prompt, or automatic
storage of personal conversations are required.
