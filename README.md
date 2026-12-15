# Deny Everything: The Golden Retriever Sofa Cushion Contest

[![make.fun · u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/maelaozera/deny-everything-golden-retriever/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/maelaozera/deny-everything-golden-retriever/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

An editorial cartoon drawn entirely in code: a golden retriever sits
proudly and calmly in the middle of an exploded teal sofa cushion,
white fluff drifting everywhere — on his head like a hat, on the arms
of the sofa, across the floor — while the picture frame and wall clock
hang crooked from the blast. His half-mast side-eye and small smirk
say it all: *…what cushion?*

## Running

Requires Python 3.13 and Pillow.

```sh
python3 main.py
```

This writes a 1024×1024 PNG to `/output/entry.png` (creating `/output`
if needed; if that path is not writable it falls back to `./entry.png`).
The scene is rendered at 2× supersampling with PIL and downscaled for
smooth ink lines — no image assets, everything is procedural.

## License

MIT — see [LICENSE](LICENSE).
