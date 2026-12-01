# Acceptance evidence

Verification date: December 1, 2026. Interpreter: Python 3.14.7 on Windows.

## Automated verification

Run `python -m unittest discover -s tests -v` from the repository root. The suite contains 34 tests, all passing in the verified run. It includes additional boundary cases inside parameterized subtests.

Covered: non-empty/blank input, proposal preview, practice-mode non-execution, no execution before approval, exactly-once approval, request edits, cancellation before submission and during interpretation/countdown, expiry, changed targets, execution failure, superseded requests, duplicate IDs, content-free history, restart behavior, persisted preferences, invalid model output, deadlines, schema boundaries, mocked OpenAI request contract, host/origin/session-token checks, HTTP workflow, page/assets and missing routes.

The tests use a fake desktop and mocked OpenAI HTTP responses. Passing them does not prove physical microphone capture, external model quality, real Windows input, or audio playback.

## Browser checks performed

The browser interface was opened against the local service in offline demo mode. Blank submission displayed a clear error. Selecting the greeting example and reviewing it displayed a plain-language preview with approval enabled. Practice approval completed without computer input and added metadata history. Editing a reviewed request immediately disabled approval and recorded cancellation. These checks address the recorded US-1 contrast and request-box targeting problems.

Real Windows input was also verified in offline interpretation mode: explicit live approval typed `Hello world` into the dedicated practice-window text box and reached the executed state. A separate approval with the ChatGPT window deliberately foreground reached the failed state, confirming the focus guard. The application was returned to practice mode afterward. These live checks do not validate OpenAI interpretation or microphone services. Browser evidence is saved in `browser-verification.jpg`.

## Manual release checks

| Check | Steps and expected result | Evidence status |
|---|---|---|
| Live LLM | Configure a real API key; run without `--demo`; submit a supported paraphrase and an ambiguous request. Valid proposal or helpful rejection within 30 seconds. | Not verified with a paid account in this automated run. |
| Microphone | In Edge/Chrome, activate recording and allow permission; speak, edit transcript, then review. Denial/provider failure must leave typed entry usable. | Requires device/provider verification. |
| Spoken feedback | Enable voice, save, review and approve in practice mode. Confirm audible fixed status phrases and volume control. | Requires network/audio verification. |
| Keyboard accessibility | Use Tab and Shift+Tab through text, examples, review, cancel, approval and settings; activate with keyboard. Visible focus and text status must remain readable at 200% zoom. | Requires complete manual keyboard/zoom review. |
| Live target | Open practice window; disable practice mode and save; review a greeting; approve and focus target text box within five seconds. Verify one greeting only, then attempt replay. | Real Windows typing passed; duplicate approval covered by automated tests. |
| Focus change | During a live countdown, leave another app focused; expected failure with no input there. Move the target after preview; approval must reject it. | Physical foreground-window rejection passed; moved-target rejection covered by automated tests. |
| Responsiveness | Time recording, review and cancellation status updates locally. Each must appear within one second; provider deadlines must be at most 30 seconds. | Immediate browser feedback implemented; timed manual measurement still required. |

## Requirement map

| Requirement | Implementation | Verification |
|---|---|---|
| FR-1 | `web/index.html`, `web/app.js`, settings and history API | Browser smoke checks, HTTP tests |
| FR-2 | Web Speech API, permission/error handling, editable textarea | Manual microphone check required |
| FR-3 | Browser textarea and server blank validation | Automated + browser checks |
| FR-4 | `clearbridge/interpreter.py`, Responses API | Mocked contract passes; live account check required |
| FR-5 | `clearbridge/actions.py` | Boundary/malformed action tests |
| FR-6 | `clearbridge/service.py`, edit cancellation, text digest | Edit/cancel/expiry tests + browser checks |
| FR-7 | `clearbridge/desktop.py`, bounded practice window | Simulated exactly-once/target tests; live typing and foreground rejection passed |
| NFR-1 | Plain labels, examples, normal-mode LLM | Browser smoke; novice usability study not conducted |
| NFR-2 | Semantic labels/buttons, focus CSS, live status | Manual full keyboard/zoom check required |
| NFR-3 | Immediate frontend status; 30-second deadlines | Deadline test; manual timing required |
| NFR-4 | Backend state machine and validation | Gate tests |
| NFR-5 | Loopback bind; host/origin/token enforcement; environment key | HTTP security tests |
| NFR-6 | Metadata-only SQLite; disclosure; fixed gTTS phrases | Privacy tests and source review |
| NFR-7 | UUID registry, terminal states, in-memory approvals | Replay/restart tests |

Completion claim: the release implements the published requirement paths, but unperformed external-service, accessibility and hardware checks remain verification limits. No participant study, recognition accuracy percentage or real-LLM benchmark result is claimed.
