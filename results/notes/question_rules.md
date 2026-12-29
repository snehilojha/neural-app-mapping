# Rules for the 200 test questions

Written on 2026-12-29, before any question was collected.

1. **Source:** every English Windows help article in Microsoft's own site list,
   plus the accessibility articles about Windows.
2. **Question:** a heading in an article that says what someone wants to do, like
   "Turn Night light on or off". It becomes "How do I turn Night light on or off?".
   Headings that are already questions stay as they are. No other rewording.
3. **Answer:** the Settings path that Microsoft writes under that same heading.
   The answer never comes from our map.
4. **Leave out a question if:**
   - Microsoft gives no Settings path, or gives paths to different pages
   - the steps are only for Windows 10
   - the page is not in our map (this includes the personal pages we skipped)
   - the path goes on to a page we could not read
   - it is a repeat of another question
5. **Fair mix:** at most 10 questions for the same page.
6. If more than 200 are left, a random draw picks them (seed 2026).
   If fewer are left, we use what we have and say so. We don't make up extras.
7. **Locked:** the questions are never used for training, and are not changed
   after the first model has answered them.

## Change on 2026-12-29, before any model had answered anything

**Why:** Microsoft's site blocked automatic reading after about 200 of 664
articles. That left 45 questions, mostly about Accessibility. We stopped there.

**Second source:** Super User, through its official API. We take the 2,500
Windows 11 questions with the most votes. Text only, no files.

- **Question:** the title exactly as the person wrote it.
- **Answer:** the Settings path in the accepted answer. If there is no accepted
  answer, the one with the most votes, if it has at least 2.
- Spelling differences such as "Personalisation" and "Colours" count as the same.
- Rules 4 to 7 above stay the same and cover both sources.

**New for both sources:**

- Leave out a question if the answer is only a main menu page, like
  "Accessibility", because that is not a real place to change something.
  Windows Update is a real page, so it stays.
- Every question is then read once. It is crossed out only if the page does not
  do what the question asks. Crossed-out questions are kept in a separate file
  with the reason, so anyone can check.
- Each question keeps its source, so the two groups can also be scored apart.

## Third source, added on 2026-12-29, before any model had answered anything

**Why:** the first two sources gave 52 good questions. We need 200.

**Source:** the list Windows uses for its own Settings search box, on this
laptop. For each setting, Microsoft wrote phrases that people might type.
These are Microsoft's guesses, not questions from real people.

- **Question:** one of those phrases, picked at random (seed 2026), unchanged.
- **Answer:** the page where our script saw that exact button. The link between
  phrase and button is Microsoft's. The page is where Settings showed it.
- Leave out a phrase if:
  - it has fewer than 3 words, because it is too vague
  - it contains the name of the page, because it is too easy
  - Microsoft lists the same phrase for a different page as well
  - the button was seen on more than one page, or on none
- **Fair mix:** take one phrase from every page in turn, in random order, then a
  second from every page, and so on. The limit of 10 per page counts all sources.
- Each phrase is read once, in that order, and crossed out only if it is unclear
  or the page does not do what it says. We stop at 148 kept, which makes 200.
- The help questions and the search phrases are scored apart as well as together.

**Known limit:** these phrases only cover buttons that are in our map. So they
can make "map" look better against "no map". They do not favour the text map
over the AI-only file, or the other way round.

**Made clearer while reading the phrases (still before any model answered):**

- If the button is only a link to another page, the phrase is left out, because
  the setting is not on the page where we saw the button (this is rule 4).
- "Unclear" includes phrases that fit two pages in our map equally well.

**Search phrases become questions (2026-12-29, before any model had answered).**
The user pointed out that the phrases read like headlines, not questions. So
each one gets a fixed frame. No words inside the phrase are changed:

- starts with an action word: "turn off animations" -> "How do I turn off animations?"
- ends in "settings": "dark mode settings" -> "Where are the dark mode settings?"
- anything else: "night mode warmth" -> "Where is the setting for night mode warmth?"

The original phrase is kept next to the question. This makes them read like
questions. It does not make them questions from real people.

## Locked on 2026-12-29, before any model had answered anything

The user agreed to lock the list. From now on no question or answer changes.
`questions_lock.json` holds a fingerprint of the questions and of the text map.
The test must check both fingerprints first and stop if either is different.
