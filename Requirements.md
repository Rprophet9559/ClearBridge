1. Customer Statement of Requirements
   ClearBridge is a voice-controlled application that is designed to help beginners, older adults, and users with accessibility complications complete tasks by speaking. Users will speak or type a request, view the application's interpretation on what they said, and approve the action from the prompt on their screen. The app will provide visual and spoken feedback throughout the entire process.
   The first version will allow a user to click on a spot on their screen, input a few characters, press an allowed key, and wait a couple of seconds. Proposed actions will be validated by a layer before being executed, and the user will have to approve each action. Users will be able to practice with these options in a special practice mode that doesn't trigger actions on their computer. 
   The app itself will include a browser frontend, a Python interpreter backend that runs locally on the user's computer, speech recognition, an LLM api to interpret the intended user request, PyAutoGUI to automate allowed actions on the user's computer, gTTS to give spoken feedback, and SQLite to store user preferences and non-sensitive logs of user activity. 
  The target of version 1.0 is a single user on a single Windows computer. It will not allow defining autonomous workflows, sending arbitrary commands to the computer, deleting files, making purchases, entering passwords, or recognizing on-screen buttons. The first demo will use a specialized practice window as the allowed mouse and keyboard actions do not alone allow me to ensure the safe usage of every possible external application.

2. Requirements Specification
(Functional Requirement = FR)
ID  |  Requirement
FR-1	The application will provide a browser interface with microphone controls, a text-entry field, request status, action confirmation, settings, and activity history.

FR-2	The application will capture speech after the user activates recording and grants microphone permission, convert it into text, and allow the user to review and edit the transcript before submission.

FR-3	The application will accept manually typed requests as an alternative to speech input.

FR-4	The Python backend will send received text to an LLM API and request one structured action containing an action type and its parameters.

FR-5	The application will validate the proposed action against an allowlist containing click, type_text, press_key, and wait. It will reject malformed responses, unsupported actions, and invalid parameters.

FR-6	The application will display a plain-language description of each valid action and require explicit approval or cancellation. Editing a request will invalidate any previous approval.

FR-7	The local Python service will execute an action once through PyAutoGUI after checking that the action and intended target are valid.

(Non-Functional Requirement = NFR)
ID	|  Requirement
NFR-1:	Primary controls will use plain language, readable text, and clear status indicators. A new user should be able to complete a practice request without command syntax.

NFR-2:	Main workflows will support keyboard navigation, visible focus indicators, labeled controls, and text equivalents for spoken feedback. Status will not rely on color alone.

NFR-3:	Recording, submission, and cancellation controls will display a status change within one second during local testing. External service operations will show progress and time out after a configured limit, initially 30 seconds.

NFR-4:	Validation and approval will be enforced by the backend. Rejected, cancelled, expired, or previously executed actions will not run.

NFR-5:	The backend will listen only on the loopback interface, reject unapproved browser origins, and require a session token for action requests. API credentials will remain outside browser code and source control.

NFR-6:	Raw audio, full transcripts, typed message contents, passwords, and API credentials will not be stored in activity history. The interface will disclose when input is sent to external services.

NFR-7:	Requests will use unique identifiers to prevent duplicate execution. Restarting the application will discard pending approvals rather than resume them automatically.

3. Database and storage

SQLite will be used to store the application’s data in a local file named "voicesafe.db". The mechanism of input will be the user's verbal or text commands.
