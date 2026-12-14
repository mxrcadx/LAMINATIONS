---
name: start-dwelling
description: Start a new dwelling in the Laminations library. Use when someone says start a dwelling, add a house, new precedent, or make a folder for a dwelling.
---

# Start a dwelling

The person may be new to git. Before each step, say in one plain sentence what you are doing.

1. Ask for the slot number (01–06 for the study, 07 on for later additions), the main hazard and the dwelling's name, unless they gave them. Check `dwellings/` so the number is not already used; numbers are never reused.
2. Make sure `main` is current (`git switch main && git pull`), then make a branch: `git switch -c NN-short-name/start`.
3. Run `python site/new_dwelling.py NN hazard "Name" --lead "Their Name"`.
4. Fill in `dwelling.yaml` only with what they tell you or what a source they give you states. Leave unknown fields empty. Construction facts never come from you.
5. Add a dated line to the new `NOTES.md` under Done, and a row to `ai-log.md` saying Claude made the folder.
6. Run `python site/check_sizes.py` and `python site/build.py --check`, then offer to pin it up with the `pin-up` skill.
