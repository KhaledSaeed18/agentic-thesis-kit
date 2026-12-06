# The icon family

The kit's icon belongs to a family that starts with the icon of the MCCE site (<https://mcce.khaledsaeed.tech>). Every member keeps the same frame and changes only its hub and, if it needs one, a corner mark. Seen side by side, they read as one family; at a glance, each one is its own.

## What every member keeps (the frame)

- A 512 × 512 view box with a cream tile (`#fff7e8`): 480 wide, corner radius 70, with an ink outline (`#1a1815`) 18 units wide.
- The four-node cross. The spokes are 16 units wide. The nodes are 70 units square, with corner radius 14 and a 12-unit outline: red `#e63946` at the top, yellow `#ffdc58` on the right, mint `#01ffcc` at the bottom, purple `#c4a1ff` on the left.
- Ink outlines on every shape. No gradients, no shadows, no text.

## What each member changes

| Part | Says | MCCE site | This kit |
|---|---|---|---|
| Hub | what the project is about | a plain orange square (`#ff9f1c`) | an orange page with a folded corner: the thesis |
| Corner mark (top right, optional) | what kind of project it is | none | a yellow spark: the agents |

The hub may take another palette colour, or ink, when two members would otherwise look too alike at small sizes.

## Files

- `thesis-icon.svg`: the source.
- `.claude-plugin/icon.png`: the plugin's icon, 1024 px, made from the source. Claude Code's plugin directory takes a square PNG, not an SVG.

To remake the PNG after changing the source (needs PyMuPDF, which `doctor` installs):

```powershell
py -c "import pymupdf,sys; d=pymupdf.open(sys.argv[1]); p=d[0]; z=1024/p.rect.width; p.get_pixmap(matrix=pymupdf.Matrix(z,z), alpha=True).save(sys.argv[2])" assets/brand/thesis-icon.svg .claude-plugin/icon.png
```

Settle the icon before the plugin is first submitted to the plugin directory: the directory may keep the first icon it sees.
