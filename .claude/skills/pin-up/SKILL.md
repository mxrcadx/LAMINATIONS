---
name: pin-up
description: Submit work on a Laminations dwelling for review as a pull request. Use when someone says pin up, submit, publish, put it online, or open a pull request.
---

# Pin up a dwelling

1. Find the dwelling folder they worked in. If they are on `main`, make a branch first (`NN-short-name/phase`). Never push to `main`, never force-push.
2. Run `python site/check_sizes.py` and `python site/build.py --check`. Fix problems in their folder only and say what you fixed. Make sure every AI use (including yours) is in `ai-log.md`.
3. Commit only their dwelling folder, message starting with the number: `git add dwellings/NN-... && git commit -m "NN: what changed"`.
4. Push the branch and open the pull request: `gh pr create --fill --repo mxrcadx/LAMINATIONS` (from a fork, `gh pr create --repo mxrcadx/LAMINATIONS --head <user>:<branch>`). Fill in the checklist from `.github/pull_request_template.md` and add `Closes #N` if an issue exists.
5. Tell them the pull request link, that the other participant reviews it, and that the page appears at https://mxrcadx.github.io/LAMINATIONS/ about a minute after it is merged.
