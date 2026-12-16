## What changed

<!-- One or two lines. Which pages, and what a reader can now do that they could not before. -->

## Where the facts came from

<!-- Live API call, portal screen, vendor guide + date, or connector code + file. If something
     couldn't be verified, leave it off the page and say here what was left out. -->

## Release note

<!-- Tick one. The Release note check fails until you do, and asks the author. -->

- [ ] Added: an entry at the top of `guides/release-notes.mdx`, dated the day it went live
- [ ] Not needed. Reason:

## Checked

- [ ] `vale api-reference guides plugins legacy index.mdx` is clean
- [ ] `npx -y mint@4.2.917 validate` passes
- [ ] `npx -y mint@4.2.917 broken-links` passes
- [ ] Read it in `mint dev` — tabs, steps and images render
- [ ] Navigation in `docs.json` updated if pages were added, moved or renamed
- [ ] No API keys, customer names, real recipient numbers or internal hostnames

<!-- The house standard is STYLE_GUIDE.md in the repo root. The Vale and Mintlify checks run automatically;
     the brand voice review comments on tone but does not block. -->
