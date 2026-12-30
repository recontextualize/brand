# brand

The desktop apps' brand: their mark and colours, the pictures made from the mark,
and their installers' backgrounds. The Mac and Electron apps pin this repository
as a git submodule at `brand/` and use its files where they are. Neither keeps a
copy. It holds no code: the scripts that make the pictures are
[app-tools](https://github.com/recontextualize/app-tools).

The apps are Recontextualize, on the Mac, and Recontextualize Electron. They work in
Knowledge Bases of Xynolog, the platform, whose own brand, with its favicons, is
[xynolog/brand](https://github.com/xynolog/brand).

| Path | What it is | Written by |
|---|---|---|
| `src/mark.svg` | The mark: selection corners around a point, on the dark tile. The one drawing every icon comes from, and the source of blue, cyan and ink | Hand |
| `src/palette.toml` | Every other colour the apps use: each annotation motivation's colour in the app and on a picture, each state's, and the themes a window can take, in the order they are offered. A theme gives, on a light background, a dark one or both, the window's background, the sidebar's, the text, the accent, which is also what succeeds, and what shows on the accent. Each names a colour (the mark's, white, black, the text colour, or the platform's yellow, orange, red or grey), never a value, but for a theme, which may write its own as `#rrggbb`, naming the source of a scheme published elsewhere; a theme may leave the background, sidebar or text to the platform | Hand |
| `src/installer-background.svg` | The macOS installer's background, 760 × 560 points: a template, in which `$app` stands for an app's name and `$blue`, `$cyan`, `$ink`, `$white` and `$black` for the colours, which it never writes as values. Each text names its `font-family` and `font-weight`, and a font in `fonts/` must have that family at that weight | Hand |
| `src/apps.toml` | The desktop apps, each keyed in lowercase letters, by the name it gives itself. Each app's own tests fail when the name it is built with and its entry here differ | Hand |
| `app-icon/` | The desktop app icon on Apple's 824-in-1024 grid: `app-icon.svg`, `icon.png` (1024 px), `icon.icns` and `icon.ico` | `generate.sh` |
| `menu-bar/` | `mark.svg`: what the mark draws on its tile, in black, without the tile, on a square that just fits it. For a menu bar, or anything else that gives the picture its own colour | `generate.sh` |
| `installer-background/` | Each app's installer background, `mac.tiff` and so on by its key in `src/apps.toml`: one TIFF holding the picture at 1x, at 72 pixels to the inch, and at 2x, at 144, of which macOS draws the one its screen takes | `generate.sh` |
| `fonts/` | Orbitron, the wordmark's typeface, as `Orbitron[wght].ttf`, and Inter, every other text's on the installer's background, as `InterVariable.ttf`, each with its SIL Open Font License | Upstream |

All of it except `fonts/` is all rights reserved (`LICENSE`).

## Changing the mark, the colours or an installer

Edit `src/mark.svg`, keeping its `0 0 64 64` viewBox, its `<title>`, its
`<rect id="tile">` with a `#rrggbb` fill (ink), and its `edge` gradient's two
stops, cyan then blue, each with a `#rrggbb` stop-color. What it draws on the
tile is `<path>`s and `<circle>`s, so that `artwork.py` can tell how far it
reaches: each path a line with `fill="none"`, round ends and corners, and a `d` of `M`,
`L`, `H` and `V` only, and each circle filled. To change any other colour, edit
`src/palette.toml`. To change the installer's background, edit
`src/installer-background.svg`; to name an app again, or add one, edit
`src/apps.toml`. Then write the pictures again:

```bash
bash app-tools/generate.sh artwork .
```

That writes `app-icon/`, `menu-bar/` and `installer-background/` whole. Commit
them with the source. It also refuses a palette no app could take. app-tools says
how it draws; it runs in a container, which `build-tools/` picks.

An app takes new artwork by moving its `brand` pin. The Mac app keeps the colours
as Swift, which it writes from `src/mark.svg` and `src/palette.toml` with
app-tools, and its tests fail until it has written them again.
