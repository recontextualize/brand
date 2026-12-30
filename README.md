# brand

The brand of Recontextualize's desktop apps. The apps pin this repository as a
git submodule and use its files where they are. None of them keeps a copy.

It holds the macOS installers' backgrounds. They still say Xynolog, the name
the apps have. The mark, the app icons, the Mac app's colours and the fonts the
apps show are in [xynolog/brand](https://github.com/xynolog/brand).

| Path | What it is | Written by |
|---|---|---|
| `src/installer-background.svg` | The macOS installer's background, 760 × 560 points: a template, in which `$app` stands for an app's name and `$blue` and so on for the colours, which it never writes as values. Each text names its `font-family` and `font-weight`, and a font in `fonts/` must have that family at that weight | Hand |
| `src/colours.toml` | Each colour the template may name | Hand |
| `src/apps.toml` | The desktop apps, each keyed in lowercase letters, by the name it gives itself. Each app's own tests fail when the name it is built with and its entry here differ | Hand |
| `installer-background/` | Each app's installer background, `mac.tiff` and so on by its key in `src/apps.toml`: one TIFF holding the picture at 1x, at 72 pixels to the inch, and at 2x, at 144, of which macOS draws the one its screen takes | `generate.sh` |
| `fonts/` | The background's typefaces: Orbitron, the wordmark's, as `Orbitron[wght].ttf`, and Inter, every other text's, as `InterVariable.ttf`, each with its SIL Open Font License | Upstream |

All of it except `fonts/` is all rights reserved (`LICENSE`).

## Changing it

Edit `src/`, run `./generate.sh`, and commit what it writes with the change. It
needs Python and one of Apple's `container`, Docker and Podman, running. The
same sources give the same bytes on every machine.
