# User stories and traceability

The repository's `Requirements.md` is the requirements baseline and is preserved without lowering its requirements. The only original story wording supplied in the assignment conversation is US-1. Historical `UserStoryOne` on `origin/User-Story-1-Text-Request` documents US-1 acceptance results dated October 12. The remaining stories below are reconstructed from the published requirements; they must not be represented as recovered original instructor-approved wording.

| Story | User story | Priority | Acceptance criteria | Requirements |
|---|---|---|---|---|
| US-1 original | As a beginner computer user, I want to type a request into a simple interface so that I can ask for help without knowing commands. | Must | Accept non-empty text, reject blank or whitespace-only input, and display processing status. | FR-1, FR-3 |
| US-2 reconstructed | As a user, I want to speak a request and correct the transcript before submitting it. | Must | Recording starts only on activation/permission; recording status appears immediately; transcript is editable; errors retain typed-input access. | FR-2, NFR-3 |
| US-3 reconstructed | As a beginner, I want a plain-language request interpreted as one bounded action. | Must | Backend calls an LLM in normal mode; validates type and parameters independently; rejects unsupported, malformed and ambiguous proposals. | FR-4, FR-5, NFR-1 |
| US-4 reconstructed | As a user, I want to approve or cancel a clear preview before anything happens. | Must | No execution without explicit approval; editing invalidates the proposal; cancellation and expiry block execution. | FR-6, NFR-4 |
| US-5 reconstructed | As a user, I want to try requests without changing the computer. | Must | Practice mode starts on; approval records a simulated outcome and sends no input. | Customer statement, NFR-4 |
| US-6 reconstructed | As a user, I want an approved action to run once in the intended practice window. | Must | Check target identity/geometry/focus; execute through PyAutoGUI; block replay and stale targets; restart discards approvals. | FR-7, NFR-4, NFR-7 |
| US-7 reconstructed | As a user, I want readable feedback, keyboard controls and saved voice preferences. | Must | Labels, focus styling and text status; optional spoken feedback/volume; preferences persist; service deadlines are visible. | FR-1, NFR-1, NFR-2, NFR-3 |
| US-8 reconstructed | As a user, I want private activity history and a local service protected from other websites. | Must | Show metadata-only history; disclose external processing; keep credentials outside frontend/repository; enforce loopback, host, origin and session token checks. | FR-1, NFR-5, NFR-6 |

## Implementation decisions

- Browser frontend plus local standard-library Python HTTP service replaces the earlier PySide6 desktop interface.
- Browser Web Speech API supplies speech recognition and editable transcripts. No Python microphone DLL is required.
- OpenAI Responses structured outputs propose one action. A separate Python validator enforces the allowlist. Explicit `--demo` mode is a limited offline alternative, not a substitute for FR-4 validation.
- Live input is confined to a dedicated Tkinter practice window. Client coordinates avoid guessing screen targets. Cancellation is cooperative and cannot undo input already delivered.
- SQLite uses the specified `voicesafe.db` filename. Sensitive input remains transient in memory; history contains metadata only.

Historical artifacts are retained in `docs/history/`. They describe the previous implementation, not evidence that the new release passed all live checks.
