# Terminal Test Table — Concert Ticket Price Calculator
# This test table was generated with Qwen3.8-Flash-Next.

Each session starts from launching the program normally:

```bash
python concert_ticket_price_calculator.py
```

Text the user types is shown **bold** on the prompt line (the terminal
echoes keystrokes after each prompt).

## Summary

| # | Test type | User actions (keystrokes) | Expected behavior | Result |
|---|-----------|---------------------------|-------------------|--------|
| 1 | Normal use | Log in as `erica_keklak` with correct password; view documents; log out; quit | Authenticates, lists all 7 documents + upcoming-events dashboard, logs out after confirmation, returns to Login Menu, quits on `q` with "Goodbye!" | PASS |
| 2 | Unusual (valid) values | Sign in with **email address** instead of username; set one seat's price manually to `$0.01` (far outside any realistic range) | Email login resolves to the account; manual price is accepted because it is a valid non-negative number; saved to Seat Sheet and reported back | PASS |
| 3 | Invalid input | Enter `Bob` (uppercase), `ab` (too short), `shitt` (offensive term), `!!!` (neither format), then `admin` + a wrong password | Each entry rejected with a specific policy message; account is *not* locked after 1 failed attempt; user declines retry and reset; program returns to Login Menu and quits | PASS |

---

## Test 1 — Normal use

```
====================
  Login Menu
====================
Would you prefer to log in, enter as a guest, or sign up?
Enter g to enter as a guest
Enter s to sign up
Enter q to quit
Enter your username if you are registered: erica_keklak
Enter your password (case sensitive): tHiS!sMy3xTrEmElyStr0ngPAsSw0rD
Welcome back, erica_keklak! You are logged in.

======================================
  View Documents Menu — erica_keklak
======================================

Your documents
| name | category |
| --- | --- |
| accepted_credit_card_fees_sheet.csv | Accepted Credit Card Fees Sheet |
| event_cash_flow.csv | Event Cash Flow |
| event_schedule.csv | Event Schedule |
| performer_database.csv | Performer Database |
| pricing_contractor_fee_table.csv | Pricing Contractor Fee Table |
| seat_sheet.csv | Seat Sheet |
| venue_description.csv | Venue Description |

Upcoming events and offerings to set prices
| event | venue | type | start | needs_prices |
| --- | --- | --- | --- | --- |
| World Tour | Stadium 1 | performance_concert | 2026-12-01 19:00 | set prices |
| 480th Reenactment of the Battle of Thermopylae | Stadium 1 | sport_martial_arts | 2026-12-10 17:00 | set prices |
| Cubes vs Flakes | Stadium 1 | sport_hockey | 2026-12-15 17:00 | set prices |
| Autumn Gala | Media Room | performance_theater | 2026-11-30 18:00 | set prices |
Choose:
  1  change user preferences
  2  upload a new document
  ...
  13  negotiate all seat prices by individual seat
  q  logout
: q

====================
  Logout Menu
====================
Proceed with logging out? (y/n): y
Logged out.

====================
  Login Menu
====================
Would you prefer to log in, enter as a guest, or sign up?
Enter g to enter as a guest
Enter s to sign up
Enter q to quit
Enter your username if you are registered: q
Goodbye!
Program finished.
```

## Test 2 — Unusual (but valid) values

Signing in by email and pricing a seat at one cent — both unusual,
neither illegal under the policies.

```
====================
  Login Menu
====================
...
Enter your username if you are registered: ejk26@njit.edu
Enter your password (case sensitive): tHiS!sMy3xTrEmElyStr0ngPAsSw0rD
Welcome back, erica_keklak! You are logged in.

======================================
  View Documents Menu — erica_keklak
======================================
...
: 8

=======================
  Set Seat Price Menu
=======================
    1. World Tour at Stadium 1 (performance_concert)
    2. 480th Reenactment of the Battle of Thermopylae at Stadium 1 (sport_martial_arts)
    3. Cubes vs Flakes at Stadium 1 (sport_hockey)
    4. Autumn Gala at Media Room (performance_theater)
Select the event (1-4, q to cancel): 1
    1. FN (12 seats, utility 1.0, base price $30.50)
    2. 1N (8 seats, utility 0.85, base price $9.00)
Choose a section (1-2, q to cancel): 2
    1. 1N-A1A
    2. 1N-A2
    ...
    8. 1N-B4A
Choose the seat (1-8, q to cancel): 1

  Current price for 1N-A1A: $999,999.99  (default $999,999.99 — seat is effectively unavailable)
Choose:
  v  view the price formula
  f  apply a price based on the formula
  m  apply a new price with no calculation
  q  back
: m
New price in USD: 0.01
  1N-A1A priced at $0.01 and saved.

======================================
  View Documents Menu — erica_keklak
======================================
...
: q

====================
  Logout Menu
====================
Proceed with logging out? (y/n): y
Logged out.

====================
  Login Menu
====================
...
Enter your username if you are registered: q
Goodbye!
Program finished.
```

(The `$0.01` is accepted because it satisfies the only rule for a manual
price — a non-negative number; the program deliberately allows prices
with no underlying calculation.)

## Test 3 — Invalid input

```
====================
  Login Menu
====================
...
Enter your username if you are registered: Bob
  x "Bob" is not a valid username: usernames must start with a lowercase
    letter, contain only lowercase letters, digits, or underscores, and be
    at least three characters long.

====================
  Login Menu
====================
...
Enter your username if you are registered: ab
  x "ab" is not a valid username: usernames must start with a lowercase
    letter, ... and be at least three characters long.

====================
  Login Menu
====================
...
Enter your username if you are registered: shitt
  x "shitt" is not a valid username: it matches an offensive-term
    pattern; please choose another.

====================
  Login Menu
====================
...
Enter your username if you are registered: !!!
  x that looks like neither a username nor an email address.

====================
  Login Menu
====================
...
Enter your username if you are registered: admin
Enter your password (case sensitive): WrongPass1!
  x Wrong password (1/3).
Try again? (y/n): n
Reset your password with your email? (y/n): n

====================
  Login Menu
====================
...
Enter your username if you are registered: q
Goodbye!
Program finished.
```

After one wrong password the admin is **not** locked (three strikes
lock a normal account; the admin can never be locked). Every rejection
returns to the Login Menu so the user can retry, per the UX spec.
