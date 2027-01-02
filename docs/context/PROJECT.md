# CivSync project context

Stable knowledge about what CivSync is and what it must do. The submitted report (chapters 1 to 5) remains the authority for requirements and design. This file summarises it for daily work.

## 1. Identity

**CivSync – Smart Civic Complaint & Incident Coordination System.** A BSSE Final Year Project at Riphah International University, Islamabad. Team: Muhammad Jafar Nawaz, Hamza Shahid, Ziafat Hussain. Supervisor: Mr. Abu Zhar.

**The problem.** Citizens in Pakistani cities report civic problems such as garbage, broken roads, water supply, drainage and streetlights. Four gaps are approved (DEC-002):
1. **Departmental responsibility uncertainty.** Citizens don't know which authority handles their street, especially at boundaries like Golra Mor, where Rawalpindi Cantonment (RCB) meets Islamabad (CDA, FGEHA).
2. **Fragmented reporting and tracking.** There is no single place to report and follow progress.
3. **Separate reports about the same problem.** Many citizens report one pothole, and each report is handled separately.
4. **Multi-department coordination.** Some problems need more than one department.

**The solution.** A citizen drops a pin and picks a category. Configured responsibility rules route the report to the right department as a task. The officer processes it, and the citizen confirms the fix or reopens it.

**Not in scope.** Emergency calls and live dispatch. AI deciding departments or judging whether a report is true (DEC-004).

## 2. Core workflow

```mermaid
flowchart LR
  C[Citizen] -->|pin + category + description| R[Report]
  R -->|rule: category + area| I[Incident]
  I --> T1[Departmental task]
  I -.->|more departments| T2[Departmental task]
  T1 --> O[Department officer]
  O -->|accept, start, resolve| T1
  T1 -->|all tasks resolved| I
  I -->|resolved| C
  C -->|confirm: Closed / unresolved: Reopened| I
```

A **Report** is one citizen's submission. An **Incident** is the real-world problem, shared by related reports, and holds the category. A **Departmental task** is one department's share of the work. These three are never the same entity (DEC-003).

## 3. Roles

| Role | Can do | Can see |
|---|---|---|
| Citizen | Register, log in, submit reports, track own reports, confirm or reopen | Only their own reports. Never other citizens' names or photos |
| Department Officer | View and process tasks of their own department (accept, start, resolve, notes) | Only their department's tasks and the linked reports, without citizen identities |
| System Administrator | Manage departments, officers, categories, service areas, rules (Django admin in the MVP), review pending reports | Everything |

Registration always creates a Citizen. Officers and admins are created by the administrator.

## 4. Scope (DEC-013)

| Group | Use cases |
|---|---|
| **MVP, 7th semester** | UC-01 Register, UC-02 Log in, UC-04 Submit report (manual category), UC-06 Track report, UC-08 View assigned work, UC-09 Process task, UC-07 Confirm resolution, UC-14 to UC-18 configuration through Django admin |
| Stretch | UC-05 Join existing incident, photos, UC-03 Password reset (console email), notifications, daily closing |
| Next semester | UC-10 Link, UC-11 Unlink, UC-12 Request department, UC-13 Return task, UC-19 Admin review, UC-20 Approve requests, UC-21 Monitoring, React admin portal, AI suggestion, Gmail reset, load test |

The full use case list with status is in `docs/traceability.md`.

## 5. Non-functional requirements (three only)

| ID | Requirement | How the code meets it |
|---|---|---|
| NFR-01 | Performance during reporting spikes | Stateless JWT API, pagination, database indexes, multiple server workers when deployed |
| NFR-02 | Security: department isolation and citizen privacy | Role checks on every request plus object-level checks (`permissions.py`) |
| NFR-03 | Reliability of the report-to-task chain | One database transaction for incident, report, task and history (DEC-012) |

## 6. Business rules

The binding list is in `docs/CONVENTIONS.md`: section 3 for statuses and transitions, section 4 for the rules. The ones people most often get wrong:
- Routing uses **only** responsibility rules: the category plus the service area containing the pin. The AI never routes.
- Other, a pin outside every area, no matching rule, or a rule with an inactive department gives **PendingAdminReview and no task**. The incident is still created (DEC-024, DEC-030).
- The category lives on the **Incident**, not the Report.
- The incident status is **derived from its tasks**: InProgress when a task is accepted, Resolved when all tasks that aren't cancelled are resolved.
- A citizen's "still unresolved" reopens the incident **and** its resolved tasks.
- Description: 10 to 1000 characters. Nearby search: 300 m, same category, open statuses.

## 7. Demo data (DEC-015)

Five areas near Golra Mor:

| Area | Authority |
|---|---|
| Chishtiabad, Naseerabad, Dhoke Gujran | RCB, split into four sections: Sanitation, Water Supply, Engineering, Electrical |
| I-14 | CDA |
| G-13 | FGEHA |

There are 22 rules. RCB drainage has no rule on purpose, so it demonstrates admin review. The demo accounts are `admin@`, `officer.sanitation@`, `officer.water@`, `officer.engineering@`, `officer.electrical@`, `officer.cda@`, `officer.fgeha@` and `citizen1@` to `citizen3@`, all `@example.com`. The password comes from `DEMO_PASSWORD` in each person's `.env`. The 16 sample reports in `backend/configuration/fixtures/demo_data.json` are also the routing test cases.

Still open: Chishtiabad (RCB or CDA) and RCB drainage. These are configuration questions, not code questions.

## 8. MVP demo script

Use a freshly seeded database and two browser windows.

| Step | Who | Action | Expected |
|---|---|---|---|
| 1 | Admin | Django admin: show departments, areas and rules | 6 departments, 5 areas, 22 rules |
| 2 | citizen1 | Submit "Garbage" at Dhoke Gujran (33.5985, 72.9890) | Reference number. Routed to RCB Sanitation |
| 3 | citizen2 | Submit "Drainage" at Chishtiabad (33.6205, 72.9742) | Pending admin review, no task |
| 4 | citizen1 | Submit "Streetlights" in I-14 (33.6139, 72.9670) | Routed to CDA. Same city corner, different authority: problem gap 1 |
| 5 | officer.cda | Open tasks | Sees only the CDA task, not the RCB one (NFR-02) |
| 6 | officer.sanitation | Accept, start, resolve the garbage task | Task and incident statuses move. Timeline grows |
| 7 | citizen1 | Open the report and choose Solved | Incident and report Closed |
| 8 | (optional) | Choose Still unresolved instead | Incident and task Reopened. Officer resumes |

Backup plan: if the live system fails, Hamza's frontend preview (`/preview/report`) shows the screens with simulated data. Say clearly that it is a preview.

## 9. Likely viva questions

| Question | Answer to give |
|---|---|
| Why a modular monolith, not microservices? | Submitting a report must save the incident, report and task in one transaction (NFR-03). Across microservices that is hard. With three developers, one deployable app is realistic. |
| How does routing work? | The pin is checked against the stored area boundaries with shapely. The rule for that category and area gives the department. No rule means admin review. |
| Why doesn't the AI route reports? | Responsibility is a legal fact set by the authorities, so it must come from configured rules. The AI only suggests a category. |
| Where is `Report.submit()` from your class diagram? | It is `submit_report()` in `reports/services.py`, because Figure 4.1 separates the data layer from the business logic layer (DEC-016). |
| How do you stop an officer seeing other departments' tasks? | Every request checks the JWT role, and the task queries filter by the officer's department. Another department's task gives 403. The API and its tests are built (T-06). T-09 also checks that every API address needs a valid token, and that access changes at once when the Administrator moves an officer to another department. |
| What if two citizens report the same pothole? | Nearby search (300 m, same category, open) suggests the existing incident, and the citizen can join it (UC-05, stretch). |
| Why no PostGIS? | Five polygons and a point-in-polygon check don't need it. Shapely on GeoJSON is simpler for the team. |
| Is the demo data real? | The areas and authorities are real and backed by sources. The boundaries are approximate and the accounts are fictional. A real client enters its own rules with no code change. |

## 10. Known gaps

| Missing | Why it matters | Blocks work? | How to recover |
|---|---|---|---|
| Exact demo date and FYP-I marking criteria | Sets the real deadline | No | Ask the supervisor or coordinator |
| Full text of the 47 FRs (report chapter 3) | For checking features against requirements | No | It's in the team's report file. Add a copy to `docs/` if useful |
| Decided: Table 5.2 (RAM) in the report vs DEC-020 | DEC-020 is accepted (1 Jan 2027). The repository now agrees with the RAM table in the report | No | Nothing to do |
| Hamza's uncommitted local work, if any | Could be lost or duplicated | No | Hamza checks `git status` |
| Supervisor informed of the demo-area change and the MVP scope | Avoids surprises at evaluation | No | Mention at the next supervisor meeting |
