# Profile artwork

The profile uses the same Gruvpine palette and SVG layout primitives as
NixDaemon: charcoal panels, cream monospace text, thin borders, gold top rules,
numbered section headers, diamond dividers, and a six-color snowflake.

Regenerate all 19 SVG assets from the repository root:

```sh
python3 scripts/render-readme.py
```

Only Python 3 is required. The palette is stored in
`scripts/graphics/gruvpine.json`, copied from NixDaemon's
`modules/_palette.nix` Gruvpine palette. Layouts and profile labels live in
`scripts/render-readme.py`. The artwork is generated locally and has no font
downloads, scripts, or animation. Text uses the same local monospace font stack
as NixDaemon. Every SVG has a title, description, and viewBox.

The hero, status strip, eight headers, three dividers, HTB card, three education
cards, avatar frame, and footer are referenced directly by `README.md`. Shields
badges use the same palette with `labelColor=32302f` and cream logos. The official
HTB badge and service-provided icons retain their own branding.

The HTB card contains the existing profile's static values, not live statistics.
Edit `htb()` and the README badges together when updating rank, level, or XP.

The avatar SVG embeds the original cat image and clips out its old frame; its
pixels are unchanged. Keep `images/avatar-frame.png`, which is its source.
Older PNG/GIF graphics remain for existing external links. The legacy HTML
renderer in `scripts/render-graphics.sh` remains separate and does not generate
the current artwork. Unused historical GitHub charts are unchanged.
