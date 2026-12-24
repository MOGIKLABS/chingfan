# User stories

## 1. Register for an account

**Priority:** Must

**As** a new user, **I want to** create an account **so that** I can see the game nights I play in.

### Acceptance criteria
- [ ] The form asks for a username and password, twice
- [ ] Wrong entries show a clear error beside the field
- [ ] After registering I am logged in and see a welcome message
- [ ] Anyone with an account can start a game night, and becomes its host

---

## 2. Log in and out

**Priority:** Must

**As** a registered user, **I want to** log in and out **so that** only I can use my account.

### Acceptance criteria
- [ ] My name shows on every page while I am logged in
- [ ] Pages say when I am not logged in
- [ ] Logging out shows a message
- [ ] Opening a private page while logged out sends me to log in

---

## 3. Start a game night

**Priority:** Must

**As** a host, **I want to** create a game night with four players **so that** we can start scoring.

### Acceptance criteria
- [ ] I can enter a name, a date and four players
- [ ] Empty boxes and repeated player names are refused with an error
- [ ] The new night opens at the table
- [ ] A success message appears

---

## 4. Change or delete a game night

**Priority:** Must

**As** a host, **I want to** edit or delete a game night **so that** I can fix mistakes.

### Acceptance criteria
- [ ] The edit form opens with the current details
- [ ] Delete asks me to confirm first
- [ ] Both show a message when done
- [ ] Only the host of that night can do this

---

## 5. See the table

**Priority:** Must

**As** someone at the table, **I want to** see who is winning at a glance **so that** nobody has to add up.

### Acceptance criteria
- [ ] Each player shows a seat wind tile, name and score
- [ ] The dealer is marked
- [ ] The round wind is in the middle
- [ ] It fits a phone screen without sideways scrolling

---

## 6. Record a winning hand by tapping

**Priority:** Must

**As** an older player who finds busy apps hard, **I want to** answer one question at a time with big picture tiles **so that** I can score a hand without help.

### Acceptance criteria
- [ ] Each screen asks one question
- [ ] Buttons are at least 44 pixels high
- [ ] I can go back a step without losing my answers
- [ ] I can fill in the hand without typing

---

## 7. Count the fan for me

**Priority:** Must

**As** a host, **I want to** have the app count the fan **so that** nobody argues about the score.

### Acceptance criteria
- [ ] The fan total matches the house rules
- [ ] The patterns that count are listed
- [ ] Patterns are not counted twice
- [ ] A hand under 3 fan cannot be saved, and the page says why
- [ ] The total stops at 13 fan

---

## 8. Show who pays what

**Priority:** Must

**As** a player, **I want to** see exactly what each person pays **so that** we can settle up quickly.

### Acceptance criteria
- [ ] The amounts come from the house rules for that night
- [ ] On a self-draw, all three pay the top price
- [ ] On a discard, the discarder pays more than the other two
- [ ] A false win costs the person who called it the penalty in the house rules
- [ ] Being the dealer does not change what anyone pays
- [ ] Payments always add up to zero

---

## 9. Correct a saved hand

**Priority:** Must

**As** a host, **I want to** edit a hand after saving it **so that** a mistake does not spoil the night.

### Acceptance criteria
- [ ] The hand opens with its saved answers
- [ ] All scores update after saving
- [ ] A message confirms the change

---

## 10. Delete a saved hand

**Priority:** Must

**As** a host, **I want to** delete a hand **so that** a hand entered by accident does not count.

### Acceptance criteria
- [ ] I am asked to confirm
- [ ] All scores update
- [ ] A message confirms it

---

## 11. Keep players to viewing only

**Priority:** Must

**As** a host, **I want to** stop other players changing scores **so that** the record can be trusted.

### Acceptance criteria
- [ ] Players do not see add, edit or delete buttons
- [ ] Typing in the address of an edit page shows a message and sends them back
- [ ] A player cannot open a night they are not in

---

## 12. Keep a money log

**Priority:** Must

**As** a host, **I want to** record what each person starts and finishes with **so that** we know who is up and who is down.

### Acceptance criteria
- [ ] I can enter how much money each player starts with
- [ ] I can enter what each player has left at the end
- [ ] The page shows how much each player won or lost
- [ ] If the start and finish totals do not match, the page says so
- [ ] It works without recording any hands

---

## 13. Set our own house rules

**Priority:** Must

**As** a host, **I want to** set our own prices **so that** the app fits how my family plays.

### Acceptance criteria
- [ ] I can set the minimum, middle and top prices, and the false win penalty
- [ ] The prices are already filled in, and I can change any of them
- [ ] My prices are remembered for the next game night
- [ ] Changing them does not alter nights already played

---

## 14. Look up the hands

**Priority:** Should

**As** someone learning the game, **I want to** see each hand as a picture with its fan **so that** I know what to aim for.

### Acceptance criteria
- [ ] Each hand shows its name, fan and example tiles
- [ ] It works without logging in

---

## 15. Change the round or dealer

**Priority:** Should

**As** a host, **I want to** change the round wind or dealer by hand **so that** the seats are right after a drawn game.

### Acceptance criteria
- [ ] I choose by tapping a wind tile or player
- [ ] Seat winds update straight away

---

## 16. Switch language

**Priority:** Should

**As** a Cantonese speaker, **I want to** switch between Chinese and English **so that** everyone at the table can read it.

### Acceptance criteria
- [ ] One button switches the language
- [ ] My choice is remembered on the next page

---

## 17. Take a photo of the hand

**Priority:** Could

**As** a host, **I want to** photograph the winning tiles **so that** I do not have to tap them in.

### Acceptance criteria
- [ ] The photo fills in the tiles for me to check
- [ ] I can correct any tile before saving
- [ ] If the photo cannot be read, I can still tap the tiles
- [ ] The API key never reaches the browser

---

## 18. Hear the result

**Priority:** Could

**As** an older player, **I want to** have the result read out **so that** I do not have to read small numbers.

### Acceptance criteria
- [ ] A button reads out the winner, fan and payments
- [ ] It speaks in the language chosen
- [ ] Everything read out is also on screen
