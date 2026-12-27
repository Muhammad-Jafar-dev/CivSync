# User acceptance test checklist (WBS 5.9)

Ask 3 to 5 consenting participants to try the CivSync report flow on the development preview. Tell them it is a UI simulation with no real civic report or database operation. Do not collect actual names, emails, passwords or real personal complaints. Use participant IDs only.

## Tasks
- Find registration and login.
- Enter two different sample passwords and recognize the error.
- Select a category, describe a fictional civic issue (10 to 1000 characters) and place a pin.
- Create a simulated report and locate its status timeline.
- Find the officer preview, accept, start and resolve the sample task.
- Return to the citizen screen and confirm resolved or reopen it.

## Recording
| ID | Completed independently? | Confusing step | Feedback | Follow-up fix |
|---|---|---|---|---|
| P1 | Not tested | | | |
| P2 | Not tested | | | |
| P3 | Not tested | | | |
| P4 (optional) | Not tested | | | |
| P5 (optional) | Not tested | | | |

No participant results are recorded yet. These observations assess UI usability only. Repeat against the real API once the backend is integrated.

## Facilitator notes
Start each trial with a fresh preview. Ask the participant to describe what they expect before acting. Give no directions until they ask for help. Record the first obstacle, elapsed time and any hint per task. Mark independent, assisted or incomplete. Ask them to reopen once, resolve again, then confirm and explain what Closed means. Finally ask them to file Other and explain why the officer list has only one task. Ask whether they believe any data was saved. Record misunderstandings separately from network or tile failures. Reset after each trial.
