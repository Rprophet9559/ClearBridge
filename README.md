# ClearBridge

ClearBridge is a local Windows application with a browser interface. Speak or type one request, review a plain-language action preview, and explicitly approve or cancel it. The Python backend validates every proposal and confines live mouse and keyboard input to a dedicated ClearBridge practice window.

## Install and run

Use Windows 10/11, Python 3.11 or newer with Tkinter, and Microsoft Edge or Google Chrome for microphone support. The verified development interpreter is Python 3.14.7. Other supported Python versions must be checked on the target machine. Internet access is required for package installation, LLM interpretation, browser speech recognition and optional gTTS speech output.

1. On GitHub, select the release branch or merged `main`, then **Code > Download ZIP**. Extract the ZIP before running. Open a PowerShell terminal in the extracted folder containing `main.py`.
2. Create an environment and install packages once:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. For full LLM interpretation, configure your own OpenAI API key in this terminal. The following PowerShell prompt hides the value and avoids writing it into command history:

   ```powershell
   $clearbridgeSecret = Read-Host "OpenAI API key" -AsSecureString
   $env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new('', $clearbridgeSecret).Password
   .\.venv\Scripts\python.exe main.py
   ```

   API access and billing are managed by the account owner. The default model is `gpt-4o-mini`; set `OPENAI_MODEL` to another accessible model that supports Responses structured outputs if needed. No key is included in the project. Do not put credentials in source files, screenshots, GitHub, or submitted ZIPs.

4. ClearBridge opens `http://127.0.0.1:8765` in your default browser. If it does not open automatically, enter that address in Edge or Chrome. Keep the terminal open. Stop the server with **Ctrl+C**.

### Run without an API key

```powershell
.\.venv\Scripts\python.exe main.py --demo
```

Offline demo mode recognizes a small set of natural-language examples. It does not call an LLM and is not evidence that FR-4 works with a live account. The UI labels this mode explicitly. Demo mode can be used with simulated practice approval or the real controlled practice window.

For later launches, run the same command without reinstalling packages. A virtual environment is optional; if using system Python instead, install with `py -m pip install -r requirements.txt` and launch with `py main.py`. If `python` opens the Microsoft Store, use `py` or the full environment interpreter path. Do not mix interpreters when installing and running.

## First practice request

1. Leave **Practice mode** on. Select **Type a greeting**, or type `Please type Hello world`.
2. Select **Review request**. Read the proposed action.
3. Select **Approve this action**. The result says **Practice complete. No computer input was sent.**
4. Review another request, then change its text. Approval is invalidated. You must review again.
5. Use **Cancel request** to cancel interpretation, a pending proposal, or a queued action.

Other examples: `Press the tab key`, `Wait for 2 seconds`, `Click at 100 150`. In LLM mode you can rephrase a supported single task. Ambiguous or unsupported requests are rejected; the app cannot locate buttons by sight or perform multi-step workflows.

## Live input in the controlled window

1. Select **Open practice window**. Keep that window visible and do not move it after reviewing an action.
2. Clear the **Practice mode** checkbox and select **Save settings**.
3. Enter `Please type Hello world`, select **Review request**, and read the preview.
4. Select **Approve this action**. During the five-second countdown, switch to the practice window and click inside its text box.
5. The application verifies the original window handle, process, client rectangle and foreground focus before input. Typing checks focus before each character. If focus changes, the window moves, or the target is unavailable, execution stops. Clicks also reject a covered target point.

Coordinates are client pixels in a 640 x 360 area, starting at the practice window's upper-left corner. The window displays the pointer coordinates. The typing area begins below the explanatory text. Move the pointer to a screen corner to trigger PyAutoGUI's failsafe. Cancellation cannot undo characters already typed. There is a small operating-system race between a focus check and input delivery; this is a controlled teaching prototype, not a guarantee for arbitrary applications. No action targets another application by design.

## Microphone, feedback and settings

Select **Start microphone**, grant browser microphone permission, say a short request, and review or edit the transcript before submission. Recording ends after one result or at 30 seconds; use **Stop microphone** or **Cancel request** to stop early. Speech recognition availability depends on the browser/provider. Typed input remains available on failures.

If access is denied, check Windows **Settings > Privacy & security > Microphone** and the browser's site microphone permission. Smart App Control blocking a binary is a separate issue; microphone permissions do not override it. This version uses browser speech recognition rather than loading a Python microphone driver.

Enable **Spoken feedback (Google)** and select **Save settings** to receive fixed status phrases through gTTS. Adjust **Feedback volume** and save. Browser autoplay restrictions, provider errors or lack of internet can prevent audio; text feedback remains visible. Volume and voice preference persist; practice mode always starts on after restart.

## Data and security

- The service binds only to `127.0.0.1`. Host/origin checks and an unpredictable per-process session token protect API calls. Do not expose the port through a public tunnel or port forwarding.
- LLM mode sends the submitted text to OpenAI with `store=false`. This does not mean all provider retention is disabled. Browser speech recognition may send audio to its provider. gTTS receives fixed status phrases only. Do not enter private data or passwords.
- `voicesafe.db` stores voice/volume preferences and at most the latest 50 displayed activity entries (the underlying log retains metadata). History contains timestamps, generated request IDs, action types and outcomes; no raw audio, full transcripts, typed content, action parameters or API keys.
- Pending proposals live only in memory, expire after 120 seconds, and disappear at restart. Every request uses a UUID. Duplicate, edited, cancelled, expired, rejected or already-executed requests cannot be approved.
- Allowed actions: printable ASCII text of 1-200 characters, listed navigation keys, bounded in-window clicks, and waits of 0-10 seconds. No shell commands, file deletion, purchases, password fields, arbitrary application targets or autonomous workflows.
- External service calls have a 30-second application deadline. A late worker response cannot revive a cancelled or expired request. The app never executes a model response directly.

## Test and document the release

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The automated suite uses temporary SQLite databases, a fake desktop target and mocked OpenAI responses. It does not send real keystrokes or use a paid API. See `docs/Acceptance.md` for manual browser, microphone, live target and API checks and their actual verification status. See `docs/UserStories.md` for the story provenance and requirement mapping, and `docs/Final_UML.pdf` for diagrams matching this version.

## Troubleshooting

- **Port already in use:** stop the other ClearBridge terminal or run `main.py --port 8767` and use the printed address.
- **Session expired:** reload the page after restarting the server.
- **Target changed or action failed:** reopen/show the practice window, review again, then focus its text box during the countdown. Keep the target visible and stationary.
- **Missing package:** run the install command with the exact interpreter used to launch the app.
- **No LLM access:** configure the environment variable and check account/model access; use `--demo` only for the limited offline examples.
- **Missing Tkinter:** install a Python distribution that includes Tcl/Tk. Tkinter is not a pip dependency.

## Assignment submission

The ZIP downloaded from GitHub must contain this implementation, not the earlier empty entry-point files. Include the run guide, final UML PDF/editable draw.io file, and acceptance evidence. Do not claim the manual external-service checks passed unless they were performed. If additional original user stories exist outside this repository, reconcile them before claiming every story is complete.
