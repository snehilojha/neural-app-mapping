# Step 4: training the AI-only map for Qwen3 32B (2026-12-29)

One H200 on Modal, 26 minutes, $2.21 (all Modal runs so far: $4.97). The 200 test tasks were not used.

**In short: on held-back practice tasks, the AI-only map finished clearly more than the short list, and
about as many as the full map. The final test on the 200 has not been run.**

## Held-back practice tasks (167, never practised on)

| | Finished | Clicks | Tokens per task | Seconds per task |
|---|---|---|---|---|
| Short list | 85 | 3.68 | 409 | 0.24 |
| **AI-only map** | **107** | 2.71 | 306 | 0.20 |
| Full map | 111 | 2.65 | 299 | 0.32 |

- Against the short list: +13.2 per 100 (likely +6.0 to +20.3).
- Against the full map: -2.4 per 100 (likely -7.9 to +3.1), and 39% less time.
- 100 of these tasks were also used to pick the best notes. On the 67 that were not: AI-only map 41,
  short list 35, full map 46. So against the full map it is -7.5 per 100 (likely -15.0 to +0.1).
- "No map" was not run here, so nothing can be said yet about the rule of 20% less time than way 1.
- The safety stop at halfway: 107 against 85, so the training went on.

## The training

- 536 notes, 141 MB. 7,596 practice steps, 1,899 rounds of 16, rate 0.005.
- The race: after 150 rounds the start from the short list was ahead (0.406 against 0.494), so it went on.
- Same click as the full map on held-back steps: 71% before training, 85% for the best notes. Lazy guess: 41%.
- **The best notes are from round 949, the halfway point.** After that the notes got much better on practised
  steps (0.17 to 0.04) but not on held-back ones (0.27 to 0.28). So the second half did not help, and more different
  practice tasks would probably help more than more rounds.
- All 501 walks were replayed and match.

## Keep in mind

These held-back tasks were written by the same model, in the same way, as the ones it practised on. The 200 test
tasks come from other places, so the result there can be lower.

The notes for the final test: `big/step4/ai_map_short.safetensors`, sha256 `f44a0e78510155eb4173eff75e0dd78e93f99511f617c40602feacad2634136e`
