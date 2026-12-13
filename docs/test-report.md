# Verification report

Run on 13 December 2026 with Python 3.12, Node 24, and Chromium against the built React application and a temporary on-disk SQLite database.

| Suite | Result |
| --- | --- |
| Backend HTTP integration | 23 passed; 97% combined statement/branch coverage across the API package, excluding the CLI |
| Frontend Node unit tests | 4 passed |
| Vite production build | Passed |
| Chromium smoke tests | 2 passed: desktop attendee and mobile organizer |

## What was exercised

- Registration, duplicate email, invalid credentials, password and session storage, bearer expiry and revocation.
- Authentication and admin authorization for event management, code uniqueness on create/update, search filters and UTC date boundaries, and protected inventory updates.
- Strict ticket counts, failed bookings with unchanged stock, immutable prices, start-time rejection, owner-only cancellation, second cancellation rejection and stock restoration.
- Integrity follow-up: reopening the database preserves the authenticated booking and stock; simultaneous cancellation restores seats exactly once; out-of-range API IDs return 422, not database errors.
- Two users racing for the same inventory: precisely one completed the booking; the other received a conflict without overselling.
- In Chromium: register and sign in, filter by event name, verify a sold-out control, book and cancel, reload an authenticated session and sign out. The organizer created an event on mobile, updated it, added seats and archived it. The mobile catalog did not horizontally overflow.
- Five screenshots came from the tested application, not mockups.

The GitHub CI workflow is included. This report records local runs. The project's first hosted source-branch run passed; follow-up commits rerun the same workflow. There is no live deployment. The Dockerfile is provided but was not built in the test environment. See the README for verification commands.
