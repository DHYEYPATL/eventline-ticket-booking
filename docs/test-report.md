# Verification report

Run on 13 December 2026 against the built React application and a temporary on-disk SQLite database (Python 3.13, Node 22, Chromium).

| Suite | Result |
| --- | --- |
| Backend HTTP integration | 27 passed; 97% combined statement/branch coverage across `ticketing/` (excluding `ticketing/cli.py`) |
| Frontend Node unit tests | 4 passed |
| Vite production build | Passed |
| Chromium smoke tests | 2 passed: desktop attendee and mobile organizer |

## Backend test & coverage output

```text
Ran 27 tests in 62.591s

OK
Name                           Stmts   Miss Branch BrPart  Cover
----------------------------------------------------------------
ticketing\__init__.py              0      0      0      0   100%
ticketing\app.py                  28      2      2      1    90%
ticketing\auth.py                 57      0      8      0   100%
ticketing\booking_service.py      61      0     12      0   100%
ticketing\bookings.py             21      0      0      0   100%
ticketing\catalog.py             116      3     20      3    96%
ticketing\common.py               11      0      0      0   100%
ticketing\schemas.py              24      0      0      0   100%
ticketing\security.py             21      1      2      1    91%
ticketing\store.py                33      1      8      2    93%
----------------------------------------------------------------
TOTAL                            372      7     52      7    97%
```

## What was exercised

- Registration, duplicate email, invalid credentials, password and session storage, bearer expiry and revocation.
- Authentication and admin authorization for event management, code uniqueness on create/update, search filters and UTC date boundaries, invalid bearer token/scheme rejection, invalid seat-addition rejection, and protected inventory updates.
- Strict ticket counts, failed bookings with unchanged stock, immutable prices, start-time rejection, owner-only cancellation, second cancellation rejection and stock restoration.
- Integrity follow-up: reopening the database preserves the authenticated booking and stock; simultaneous cancellation restores seats exactly once; out-of-range API IDs return 422, not database errors.
- Polish checks: singular `"Only 1 seat is available."` grammar when 1 seat remains, and IST (UTC+5:30) hours for seeded demo events.
- Two users racing for the same inventory: precisely one completed the booking; the other received a conflict without overselling.
- In Chromium: register and sign in, filter by event name, verify a sold-out control and its disabled styling, book and cancel, reload an authenticated session and sign out. The organizer created an event on mobile, updated it, added seats and archived it. Both mobile catalog and mobile admin dashboard did not horizontally overflow.
- Five screenshots came from the tested application, not mockups.

The GitHub CI workflow is included. This report records local runs. There is no live deployment. The Dockerfile is provided but was not built in the test environment. See the README for verification commands.

## Continuous integration

The project is configured to run automated checks through GitHub Actions on pushes, pull requests, and manual workflow dispatches. The workflow validates:
- Backend integration tests and the configured coverage threshold.
- Frontend unit tests.
- Vite production build.
- Chromium browser smoke tests.

The workflow uses read-only repository content permissions. [View Eventline GitHub Actions](https://github.com/DHYEYPATL/eventline-ticket-booking/actions/workflows/ci.yml).
