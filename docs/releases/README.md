# Release notes

The text of the GitHub Release for each tag, one file per tag, taken from `CHANGELOG.md` and
`contracts/cns-releases.json` and nothing else. A tag with no entry of its own in `CHANGELOG.md` gets what the tag
points at and its row in the table of earlier releases. The Release title is the tag; the body is the file below its
first line.

Before 2026-10-30 GitHub had two Releases: `v1.5.1`, published 2026-10-11 with no title and no notes, and `v2.2.0`,
a draft with no title and no notes. On 2026-10-30 the owner published `v2.2.0` as the latest release, gave `v1.5.1`
its title and text, and created Releases for `v2.0.0` and `v2.1.0`, each with the text of its file here; the tags did
not move. The other ten tags (v2.3.0 included) have no Release: the owner decided that for the older nine, and v2.3.0 is
awaiting its text. Checked on 2026-11-07: four Releases exist on GitHub, and the repository has fourteen tags. Checked on 2026-12-09 from the releases API: six Releases exist (`v4.3.0` latest, `v4.0.0`, `v2.2.0`, `v2.1.0`, `v2.0.0`, `v1.5.1`) and the repository has 21 tags; `v2.2.0` is no longer the latest. Checked on 2026-12-31 from the releases API: nine Releases exist (`v5.0.0` latest) and the repository has 24 tags; the pages for `v5.0.0`, `v4.5.1` and `v4.5.0` had no notes then. Checked on 2027-01-01 (UTC) from the releases API: the owner has added the text of its file here to each of those three pages; `v5.0.0` is still the latest and those three tags did not move. On 2026-12-31 the owner decided that `v2.3.0`, `v2.4.0`, `v3.0.0`, `v4.1.0`, `v4.2.0` and `v4.4.0` get no Release. Publishing or editing a Release is done by
the owner on GitHub; these files do not do it.

| tag | type | package | GitHub Release |
|---|---|---|---|
| [`v5.0.0`](v5.0.0.md) | lightweight | 5.0.0 | published 2026-12-30, latest; text added 2027-01-01 (UTC) |
| [`v4.5.1`](v4.5.1.md) | lightweight | 4.5.1 | published 2026-12-20; text added 2027-01-01 (UTC) |
| [`v4.5.0`](v4.5.0.md) | lightweight | 4.4.0 | published 2026-12-18; not a release (owner's decision of 2026-12-17); warning text added 2027-01-01 (UTC) |
| `v4.4.0` | lightweight | 4.4.0 | none (owner's decision of 2026-12-31); no file here, the text is the `[4.4.0]` entry of `CHANGELOG.md` |
| `v4.3.0` | lightweight | 4.3.0 | published 2026-11-29; no file here, the text is the `[4.3.0]` entry of `CHANGELOG.md` |
| `v4.2.0` | annotated | 4.2.0 | none (owner's decision of 2026-12-31); no file here, the text is the `[4.2.0]` entry of `CHANGELOG.md` |
| `v4.1.0` | annotated | 4.1.0 | none (owner's decision of 2026-12-31); no file here, the text is the `[4.1.0]` entry of `CHANGELOG.md` |
| `v4.0.0` | lightweight | 4.0.0 | published 2026-11-12; no file here, the text is the `[4.0.0]` entry of `CHANGELOG.md` |
| [`v3.0.0`](v3.0.0.md) | annotated | 3.0.0 | none (owner's decision of 2026-12-31) |
| [`v2.4.0`](v2.4.0.md) | annotated | 2.4.0 | none (owner's decision of 2026-12-31) |
| [`v2.3.0`](v2.3.0.md) | annotated | 2.3.0 | none (owner's decision of 2026-12-31) |
| [`v2.2.0`](v2.2.0.md) | lightweight | 2.2.0 | published 2026-10-30; latest until later Releases were published |
| [`v2.1.0`](v2.1.0.md) | annotated | 2.1.0 | published 2026-10-30 |
| [`v2.0.0`](v2.0.0.md) | annotated | 2.0.0 | published 2026-10-30 |
| [`v1.9.0`](v1.9.0.md) | annotated | 1.9.0 | none |
| [`v1.8.0`](v1.8.0.md) | lightweight | 1.8.0 | none |
| [`v1.7.0`](v1.7.0.md) | lightweight | 1.7.0 | none |
| [`v1.6.0`](v1.6.0.md) | lightweight | 1.6.0 | none |
| [`v1.5.1`](v1.5.1.md) | lightweight | 1.4.0 | published 2026-10-11; title and text added 2026-10-30 |
| [`v1.5.0`](v1.5.0.md) | annotated | 1.5.0 | none |
| [`v1.4.0`](v1.4.0.md) | lightweight | 1.4.0 | none |
| [`v1.0.0`](v1.0.0.md) | annotated | 1.0.0 | none |
| [`v0.2.0`](v0.2.0.md) | annotated | 0.2.0 | none |
| [`v0.1.0`](v0.1.0.md) | annotated | 0.1.0 | none |
