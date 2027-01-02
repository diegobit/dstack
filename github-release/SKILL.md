---
name: github-release
description: Use when writing release notes or creating or editing a GitHub Release.
---

# GitHub Release

Read recent releases for the project's language, voice and title conventions.
Check what changed since the previous release against the diff and the
user's original request.

## Write for someone who uses the software

Load and apply the writing-for-humans skill to the title and notes.

Start with the problem someone ran into or something they can now do.
When useful, show where to find it or give them something to try.

BAD

> ❌ Fixed a race where `proc_pidinfo` returned `EPERM` during the
> `xpcproxy` startup window.

GOOD

> ✅ Sometimes your Mac would wake up for a scheduled task and go back
> to sleep before the task even started. This should work better now.

BAD

> ❌ Added a top-level Night Shift submenu with two-line wake status.

GOOD

> ✅ Night Shift now has its own menu. You can check when your Mac will
> wake up and whether it'll wake up on battery, too.

Keep technical details that help readers use, upgrade or troubleshoot
the software. Call out breaking changes and required actions. Leave
implementation details in the linked changelog.

Preserve the author's own words and uncertainty. Never invent personal
experience, opinions or signatures.

## Publish

If asked only for a draft, return it and stop.

Before creating or editing a GitHub Release, including through a release
script, show the user the exact title and notes. Ask them to review or
edit the text and wait for approval or revised wording, even if they
already asked to cut the release. Skip this review only if they supplied
the exact text or explicitly waived it.

Check the title, notes, links and attachments for secrets and private
details before posting.

Use the project's release workflow. Pass the approved text unchanged.
With `gh`, use `--notes-file` or a single-quoted heredoc with
`--notes-file -` (and avoid unquoted shell expansion when passing notes
to a release script). Do not let generated notes replace or append to
approved text.

Read the release back from GitHub. Verify the tag, title and body against
the approved release and return its URL.
