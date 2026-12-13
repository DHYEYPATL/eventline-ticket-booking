Me: I’m building an event ticket booking app with FastAPI, SQLite, React, and Tailwind. Let’s start with the booking rule. Write a failing test where an event has four seats, a user books two at ₹250 each, and we expect two seats left plus a saved booking for ₹500. Don’t implement it yet.

AI: The test should check both the API response and what’s stored in the database. Otherwise it could pass even if the booking was never saved.

Me: Good. Now implement the smallest change that passes. Keep the stock update and booking insert in one transaction. Then add a test where two users each try to book three of the last four seats. I expect one booking, one conflict, and one seat left.

AI: The key is to acquire the write lock before reading availability. If both requests read the same stock before either updates it, both could think their booking is valid.

Me: Now test cancellation. Someone else’s booking must not be cancellable, a cancellation at the event start time must fail, and cancelling twice must restore seats only once. After those pass, refactor any repeated code without changing the behavior.

Me: Finally, run the real attendee and admin flows in the browser. Tell me what passed, what failed, and what you didn’t verify. Keep the commits tied to actual changes, and record exactly where AI helped.

1. Turn the brief into decisions

Me: “Before we write code, split the requirements into rules, assumptions, and optional work. The rules are: only admins manage events, attendees book from available inventory, the price is fixed at booking time, and only the owner can cancel before the event starts. I’m leaving payments and live deployment out of the first pass. What’s still ambiguous?”

AI: “The exact start-time boundary, what happens to old bookings when an admin deletes an event, and whether event edits can overwrite available seats.”

Me: “At the start time, booking and cancellation are both closed. Delete means archive so old bookings still make sense. Editing details must not change stock; use the separate add-seats operation. Put those decisions in the README so a reviewer can disagree with them.”

What this shows: You can tell the difference between a requirement and a decision you made because the brief left something open.

2. Write a red test that proves something

Me: “Write one API test, no implementation yet. An event has four seats at ₹250. A signed-in attendee books two. Expect HTTP 201, a saved booking with two tickets and a ₹500 total, and two seats left. Read the result back after the request. Then run only that test and tell me exactly why it failed.”

AI: “I can assert that the response says the booking succeeded.”

Me: “That’s not enough. A handler could return a success response without saving anything. Fetch the attendee’s booking history and the event again. Also, if the test fails because of a broken fixture or a missing login, fix that first. I want it failing because the booking behavior doesn’t exist.”

What this shows: You know the difference between a failing test and a useful failing test.

3. Make it green without hiding an inventory bug

Me: “Now make just that test pass. Keep the stock change and booking insert in one transaction. Don’t add queues or a caching layer. Then write the next test: two buyers each request three of the last four seats. One should succeed, one should get a conflict, and exactly one seat should remain.”

AI: “We can read the seats, check availability, then open a transaction to save the update and booking.”

Me: “Move the read inside the write transaction. If both requests read four seats before either writes, both may pass the check. I want to explain why this is safe with a single SQLite writer and what I’d revisit if the app needed multiple writers.”

What this shows: You can explain why your design protects a business rule, not just name the database you used.

4. Prove the edge cases, then refactor

Me: “Add the cases that could corrupt stock or history: an invalid quantity leaves stock unchanged; an admin price edit doesn’t change an old booking total; a different user can’t cancel; cancellation at the exact start time fails; cancelling twice returns seats only once. Use an injected clock so the cutoff test doesn’t depend on when we run it.”

AI: “The cutoff test returns HTTP 401.”

Me: “That proves the session expired, not that the event started. Refresh the session, keep the event at the cutoff, and verify the rule we meant to test. Once it’s green, refactor only the duplication we can point to. Run the same tests again. Don’t mix a behavior change into the refactor commit.”

What this shows: You debug the test’s assumptions instead of changing the expected result to make it pass.

5. Review what a person actually experiences

Me: “Walk through the built app as two people. As an attendee: register, find an event, book, reload, and cancel. As an admin: create an event, edit it, add seats, then archive it. Check the organizer flow at mobile width. If a test calls the API directly, describe it as an API test, not a browser check.”

AI: “Should I add analytics and a payment screen to make it look more complete?”

Me: “No. I’d rather make the sold-out state obvious and make errors tell users what they can do next. Give me a README that works from a clean clone, actual screenshots, and a test report that separates local checks from hosted CI. Don’t claim live deployment if we haven’t deployed.”

What this shows: You choose improvements that make the required product better instead of piling on features.

6. Be able to extend it without leaning on the chat

Me: “Give me a practice task, but don’t solve it. I’ll add an ‘active bookings’ filter on a separate branch. My first test has one confirmed and one cancelled booking for the same user. The filter returns only the confirmed one; the unfiltered list still shows both. I’ll explain why neither read operation should change inventory.”

AI: “Before editing, predict which existing behavior your change must preserve. Afterward, show the failing test, the smallest fix, and the existing tests still passing.”
