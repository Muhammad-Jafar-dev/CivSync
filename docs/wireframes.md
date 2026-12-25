# WBS 2.6 | CivSync screen wireframes

These sketches follow the current React pages. White panels sit on slate backgrounds with teal actions. Two-column sections stack on narrow screens. Preview navigation and the amber simulation notice appear only in development.

## Citizen | UC-01, 02, 04, 06, 07
~~~text
Sign in                 Create account
[Email] [Password]      [Full name] [Email] [Password] [Confirm]
[Sign in]               [Create account]   Citizen only

CivSync                               My portal   Name   Sign out
[Report an issue]                     [My reports]
 Category       [select]               Reference | Incident or review state
 Description    [10-1000]              Category  | Description
 [Create simulated report]             [View report details]
                       Leaflet map     ----------------------------------
                       [Demo pin]      Report + incident | Status timeline
                       Coordinates     When resolved     | Time and event
                                       [Confirm resolved] [Still unresolved]
~~~
Other enters PendingAdminReview without a simulated task. Only the single-citizen example closes immediately on confirmation. Real closure depends on all linked citizens or the seven-day rule.

## Department officer | UC-08, 09
~~~
CivSync                               My portal   Name   Sign out
[Assigned tasks] -> Reference / status / category / department
[View task details]
Description + task and incident state  | Status timeline
[Accept task] -> [Start work]          | Time and event
              -> [Mark resolved]       |
Coordinates + Leaflet map              |
~~~
Only the next action appears. Reopened tasks show Resume work. The example department is fictional. Django must scope both lists and individual actions to the officer's department.

## System administrator | MVP
~~~
CivSync                               My portal   Name   Sign out
System configuration
[Open Django Admin] -> Separate Django login
                       Departments | Categories
                       Service areas | Responsibility rules
~~~
The React landing page links to Django Admin. A dedicated React administration portal belongs to next semester.
