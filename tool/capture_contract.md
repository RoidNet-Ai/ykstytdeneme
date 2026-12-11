# Capture contract

Rules every store-screenshot capture in the fleet has to satisfy. Each one is
here because a real run broke it, and each names the check that keeps it out.

## 1. A tab is found by its icon, never by its position

The walker sorted the tab icons by x and called the first one home. In an Arabic
shell the tab row runs right to left, so the leftmost icon is the last tab,
settings. A whole Arabic pass was walked from settings: its scroll frame was the
settings page, and the row it tapped next opened the iOS share sheet. Every RTL
set produced this way is wrong in the same way, in every app.

Find a tab by the icon it carries or by its position in the widget tree, which is
the logical order in every locale. Pixel order is never a name.

## 2. A frame is a screen of the app, or the capture fails

Before writing a frame the walker checks that the app is in the resumed lifecycle
state. If it is not, a system dialog is on top: a share sheet, a review prompt, a
mail composer. The walker throws with the screen's label instead of writing the
frame, and checks again right after the screenshot, because the sheet can arrive
between the check and the shot.

There is no way to dismiss a system sheet from inside the test, so a loud failure
is the only honest outcome. A capture that fails beats a store frame that shows a
dialog nobody looked at.

## 3. The walker taps only controls it looks for by name

Rows that hand off to the system are not screens: share, rate, "our other apps",
mail, outbound links. Tapping one leaves the app, and the next frame is a system
sheet. The walker used to open whatever row sat nearest the middle of the screen,
which is how a share sheet ended up in an Arabic set; it taps only the controls it
finds by name now, so no row can hand the app off.

## 4. A finder resolves labels through the app's table for the pass language

A finder that looks for a literal in one language is blind in the other two. The
quiz step searched for the Turkish words "karışık soru", so the English and
Arabic passes found nothing, skipped the quiz, and shipped a set that was one
screen short instead of a walk that was broken. Take the label from the app's own
table for the language of the pass, or give it in every language the capture runs.

And a finder that matches nothing fails the capture. Skipping the screen is what
makes a broken walk look like a short set.

## 5. A capture's exit code describes the capture, not the walk

A capture that wrote its frames and flushed them is a success, and a capture that
failed to write them is a failure, whatever the test runner thinks of the walk
that produced them. The walker used to call `exit(0)` at the end; that killed the
test isolate before the runner had the test's result, so `flutter test` printed
"0 tests passed. No tests were found." and exited 1 on a complete set of seven
frames. The workflow read that as a failed capture, retried work that had already
succeeded, failed it again, and never reached the pad.

So: never end the walk with `exit()`. Return normally and let the runner report
the test. If a run's frames are complete and the step is still red, the exit code
is the bug to fix, not something to retry around.

`tool/capture_run.sh` is that rule as one script: it runs the walker, ends the
runner on `FLUSH ok frames=N`, kills a runner that has printed nothing new for
five minutes (a total-time cap is always either shorter than a cold build or too
long to catch a hang), and returns 0 only when the walker flushed. Every repo can
call it instead of copying the loop into its workflow.

The capture step ends the test runner itself as soon as the walker prints
`FLUSH ok frames=N`: everything after that print is the runner terminating the
app, and on this project that teardown hangs. One pass printed "1 test passed"
and sat until the job was cancelled; another had the app exit first, so the
runner's terminate found nothing to terminate and stalled the same way. The
flushed frames are the capture, and a run that never flushes is a failed capture.

## 6. A failed capture is not a set

A failure exits non-zero; the workflow retries once, and a second failure exits
the step red. Never verify or publish a partial set as if it were complete, and
never hide a capture step's status with `|| true`.

## 7. The manifest names every frame, and the set is every surface the contract names

One line per frame, `<path> <screen-id>#<n>`. A screen this device cannot
honestly produce is recorded as `- <id>#0 not-applicable:<reason>` with a reason
the guard knows, never left out silently. The guard refuses a frame the manifest
does not name and a screen id the app does not capture.

Eight is not the target. A set is complete when every reachable surface this
contract names is photographed, and the count is whatever that comes to. Each
frame must still be distinct from every other, and a surface the contract names
that the walk misses is a failure with that surface's id in the list. A frame
count is not evidence of completeness on its own: the ids in the manifest are.

The answer frame carries its own numbers. The manifest line for it ends with
`tapped=<i> correct=<i>`, the index of the option the walker tapped and the index
the question's own bank marks correct. Equal means the frame shows a correct
answer, and a capture whose two numbers differ on that frame has photographed a
fail. The numbers are locale-independent and settle the verdict without reading
a pixel.

## 8. Every key the UI asks for exists in the table it is asked of

`python3 tool/keys_gate.py` from the package root: exit 0 clean, 1 on a missing
key or an unsupplied placeholder or a key in both the plain and the formatted
table, 2 when the table file is missing. A test that only checks that ar and en
cover tr passes while the code invents a key that prints its own name on screen.

## 9. A type finder resolves through the library the app imports

The app builds its widgets from `package:material_ui`, a re-hosted copy of the
Material library, so its `InkWell`, `FilledButton`, `NavigationBar` and
`Scaffold` are different classes from `package:flutter/material.dart`'s even
though the names are the same. A `find.byType` written against the flutter copy
matches nothing and returns null, and the walker then falls back to pixels or
skips the screen without saying so. Two device passes threw "the quiz opened but
showed no answer option to tap" for exactly this reason: the options were on
screen the whole time. The capture imports the library the app imports, and when
an app re-hosts a widget library the capture imports that one too. A type finder
that matches nothing fails the capture, so a wrong import is loud, not silent.

## 10. A finder matches a whole label, never a substring of one

A finder that asks "does any text contain this word" is true of the data and
false about the app: the quiz's own button says "See the result" and the result
page's title is "Result", so a substring search called the tenth question the
result page and the set shipped a question under the result's name. The same
shape found a control by its approximate wording and photographed a screen that
was not the one named. Match the whole label, trimmed and case-folded, and where
two controls can share a word, give the full label of the one meant. If the exact
label cannot be found the finder fails the capture; it never falls back to a
substring and never skips the screen.

## Where each rule lives

- Rules 1-5: the walker, `.github/ci/shots_test.dart`.
- Rules 5-7: the guard, `tool/verify_shots.sh`, plus the workflow's capture step.
- Rule 8: `tool/keys_gate.py`.
- Rule 9: the walker's imports, `.github/ci/shots_test.dart`.
- Rule 10: the finders, `.github/ci/shots_test.dart`.
