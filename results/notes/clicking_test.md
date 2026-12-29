# The clicking test

Written on 2026-12-29, before the model had made any click. Waiting for the
user to check it.

**The question:** does knowing the map help an AI find its way through an app?

## How one task goes

1. The model gets a task, for example "How do I turn off animations?"
2. It starts at the Settings main menu.
3. It sees the screen as a list: the left menu and the buttons on that page.
4. It picks one thing: a button that opens a page, **Back**, or **Done**.
5. The next screen opens, and it picks again.
6. It ends when the model picks Done, or after 10 clicks.

It clicks through our saved copy of Settings. The real Settings app is never
opened, so nothing on the laptop can change.

## The three ways

| | Knows the map? | What it reads on each screen |
|---|---|---|
| **Way 1: no map** | No | The whole screen |
| **Way 2: map, reads everything** | Yes, the text map | The whole screen |
| **Way 3: map, reads only changes** | Yes, the text map | The page name, and what changed since the map was made |

Way 3 is the user's idea. In our copy nothing changes, so way 3 only reads the page name.

Everything else is the same for all three: the instructions, the list of pages
visited so far, and the rule that it can only pick things that are really there.
No thinking mode, and always the most likely choice. The map is read once and saved.

## Tasks

The 200 locked questions. All 200 right pages can be reached. The shortest way is
1 click for 1 task, 2 clicks for 178 and 3 clicks for 21.

The script is first tried on the 19 spare questions. The instructions are only
changed because of those, never because of the 200.

## What we count

- **Finished:** it picked Done on the right page. Stopping anywhere else, or running
  out of clicks, is not finished.
- **Clicks**, and **wrong turns** (clicks beyond the shortest way).
- **Tokens read** per task, and how much of the model's space is filled.
- **Seconds** per task.
- **Cost of the map:** reading it once, and after how many tasks that is paid back.

The 52 help questions and the 148 search phrases are also counted apart.

## Rules

- **The map helps it find its way** if way 2 finishes at least 10 more tasks out of
  every 100 than way 1. Or if way 2 finishes at most 5 fewer out of every 100, and needs at
  least 20% fewer clicks on the tasks that both finished.
- **Reading only changes works** if way 3 finishes at most 5 fewer tasks out of every 100
  than way 1, and takes at least 20% less time per task than way 1.
- **If at least one is true,** we train the AI-only map and put it through this
  same test.
- **If neither is true,** we don't train it. We try a bigger model before dropping
  the idea, because the small one reads the map badly.
- The test runs once. The rules don't change after that.

## What this test can't show

- **Our screens are very short.** One is about 100 tokens, because we saved only the
  buttons. Finding a page without the map takes about 370 tokens of reading if the
  model makes no mistakes. The map is 10,207 tokens. So here the text map costs far
  more reading than it saves, and way 3 will probably not be much faster than way 1. If way 3
  fails here, that says little about apps with long screens.
- **Settings is simple.** Most pages are 2 clicks away.
- **It is a list, not a picture.** This model can't look at images.
- **Nothing changes in our copy,** so this is the easiest possible case for way 3.
- **Some links are not certain.** Links marked "same name, not checked" open the page
  with that name. A button whose page we don't know says "not in our copy", and
  still counts as a click.
- 16 links are missing from the map's button lists. We add them to the copy from the
  page paths, for example "Bluetooth & devices > Mouse". The map stays as it is.

## Changes after the first practice run

Made on 2026-12-29, before any of the 200 tasks were tried. They are the same for
all three ways, and the pass rules above did not change.

- **No example task any more.** The example was about Gaming, and without the map the
  model then clicked "Gaming" first almost every time.
- **Clicks that do nothing can't be picked:** the menu item for the page it is
  already on, and a button that already turned out not to open.
- **Done can't be picked on the start screen,** because no setting is there.
- **The model is told clearly to stop** on the right page. It often stood on the right
  page and clicked on.
- The program finishes a name by itself once only one name fits. So the seconds are
  for this test only, and are a little lower than in a real app.

## How the final wording is picked

Written on 2026-12-29, before trying it, and before any of the 200 tasks. After the
changes above, the model said Done too early. To avoid changing words until the
result looks nice, there is one round with a fixed rule:

- Three wordings are tried on 39 practice tasks: the 19 spare ones, and 20 new ones
  written by Claude for pages that are not the answer to any of the 200.
- The wording with the most finished tasks **added up over all three ways** wins, so
  it can't be picked to favour the map. If equal, the shorter one.
- Then it is frozen and the real test runs, whatever the practice numbers are.

**Picked on 2026-12-29: wording 1.** Finished practice tasks (39 tasks):

| Wording | Way 1 | Way 2 | Way 3 | All three |
|---|---|---|---|---|
| **1** | 0 | 8 | 1 | **9** |
| 2 | 1 | 1 | 0 | 2 |
| 3 | 1 | 1 | 1 | 3 |

Known before the real run: with wording 1, way 1 says Done after a single click. With
wordings 2 and 3 it kept clicking and passed through the right page 10 to 12 times,
but almost never stopped there. So a win for the map can partly come from *when the
model stops*, not only from finding the way. The result must say this.

## The same test with a bigger model

Written on 2026-12-29, before the bigger model had run at all.

- **Model:** Qwen3 32B, on one rented A100 with 80 GB, at Modal.
- **Same** map, 200 tasks, three ways, limits and pass rules. The frozen scripts are
  not changed. `other_model.py` only points them at another model.
- **Wording:** picked again for this model from the same three wordings, on the same 39
  practice tasks, with the same rule: the most finished tasks over all three ways.
- The real test runs once, whatever the practice numbers are.
- **Checked first:** the small model gave the same result on Modal as on the laptop for
  all 117 practice walks. In 100 of them every single click was the same. The rest
  differ because another card rounds numbers slightly differently.
- Seconds are only compared between the three ways on the same card, never with the
  laptop.

**Picked for Qwen3 32B on 2026-12-29: wording 1.** Finished practice tasks (39 tasks):

| Wording | Way 1 | Way 2 | Way 3 | All three |
|---|---|---|---|---|
| **1** | 19 | 28 | 21 | **68** |
| 2 | 14 | 24 | 21 | 59 |
| 3 | 3 | 20 | 17 | 40 |

This time way 1 does not give up after one click: it makes about 5 clicks per task.
