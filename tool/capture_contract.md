# Capture contract

Rules every store-screenshot capture in the fleet has to satisfy. Each one is
here because a real run broke it, and each names the check that keeps it broken
things out.

## 1. A tab is found by its icon, never by its position

The walker sorted the tab icons by x and called the first one home. In an Arabic
shell the tab row runs right to left, so the leftmost icon is the last tab,
settings. A whole Arabic pass was walked from settings: its scroll frame was the
settings page, and the row it tapped next opened the iOS share sheet. Every RTL
set produced this way is wrong in the same way, in every app.

Find the tab by the icon it carries (`Icons.home_outlined` /
`Icons.home_rounded`) or by its label, and tap that. Position is never a name.

## 2. A frame is a screen of the app, or the capture fails

Before writing a frame the walker checks that the app is in the resumed lifecycle
state. If it is not, a system dialog is on top: a share sheet, a review prompt, a
mail composer. The walker throws with the screen's label instead of writing the
frame, and checks again right after the screenshot, because the sheet can arrive
between the check and the shot.

There is no way to dismiss a system sheet from inside the test, so a loud failure
is the only honest outcome. A capture that fails beats a store frame that shows
a dialog nobody looked at.

## 3. Rows that hand off to the system are not screens

Share, rate, "our other apps", mail and outbound links leave the app. The walker
skips them by label when it picks a row to open. That label list is a floor, not
the whole set; rule 2 is what catches what the list misses.

## 4. The manifest names every frame

One line per frame, `<path> <screen-id>#<n>`. A screen this device cannot
honestly produce is recorded as `- <id>#0 not-applicable:<reason>` with a reason
the guard knows, never left out silently. The guard refuses a frame the manifest
does not name and a screen id the app does not capture.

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

## 6. A failed capture is not a set

A failure exits non-zero; the workflow retries once, and a second failure exits
the step red. Never verify or publish a partial set as if it were complete, and
never hide a capture step's status with `|| true`.

## 7. Every key the UI asks for exists in the table it is asked of

`python3 tool/keys_gate.py` from the package root: exit 0 clean, 1 on a missing
key or an unsupplied placeholder, 2 when the table file is missing. A test that
only checks that ar and en cover tr passes while the code invents a key that
prints its own name on screen.

## Where each rule lives

- Rules 1-3: the walker, `.github/ci/shots_test.dart`.
- Rules 4-6: the guard, `tool/verify_shots.sh`, plus the workflow's capture step.
- Rule 6: `tool/keys_gate.py`.
