# Infraflow Brand Kit

The brand for **Infraflow**, a small, security-first homelab you build one step at a time.

![Infraflow](logo/svg/infraflow-symbol.svg)

The mark is a honeycomb: three large cells, one holding the terminal you deploy from, with two small ones flowing out, the smallest carrying server lines.

## Which File to Use

- **Main logo, no square:** `logo/svg/infraflow-symbol.svg`, or `infraflow-lockup.svg` with the name. Use this wherever you can. The mark is the same on light and dark; `-white` files are for dark backgrounds.
- **Secondary logo, in a square:** only where a site asks for a square upload. `logo/svg/infraflow-icon.svg` (dark square) or `infraflow-icon-light.svg` (white square); `-on-dark` has a slightly lifted square for dark pages.
- **GitHub avatar:** `social/github-avatar-500.png`.
- **Repo social preview:** `social/banner-1280x640.png` (or the `-dark` one).

## What's Inside

- `logo/svg` and `logo/png`: symbol, both squares, lockup, stacked, wordmark and one-colour versions.
- `icons`: square PNGs from 16 to 1024 px (dark, `-on-dark` and `-light`), `favicon.ico`, `favicon.svg`, `apple-touch-icon-180.png`, `android-chrome-*`, `maskable-*`, `monochrome-*` and `site.webmanifest`. At 48 px and below the two small cells are left out so the icon stays clear.
- `social`: GitHub avatar and banners.
- `colors`: `palette.css`, `tokens.json`, `palette.svg` and `palette.png`.
- `scripts`: `build_kit.py` rebuilds every file (needs `cairosvg` and `Pillow`).

## README Header

Paths assume the kit sits in `docs/brand/`.

```html
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/logo/svg/infraflow-lockup-white.svg">
    <img alt="Infraflow" src="docs/brand/logo/svg/infraflow-lockup.svg" width="280">
  </picture>
</p>
```

## Colours

| Core | Value | Use |
|---|---|---|
| Amber | #F5A91E | Cells, accent |
| Navy | #27384A | Dark cell, wordmark and text on light |
| Grey | #B9C6D3 | The dark cell's ring |
| Night | #151A23 | Square icon, dark canvas |
| White | #FFFFFF | Terminal symbol and server lines |

Text colours, with contrast against the canvas (light / dark):

| Token | Light | Dark | Contrast |
|---|---|---|---|
| fg | #27384A | #F2F2F2 | 11.1 / 15.6 |
| muted | #56616F | #A8B2C0 | 5.8 / 8.1 |
| accent-text | #8A5A00 | #F9BC4A | 5.5 / 10.2 |

Amber is 1.8:1 on the light canvas, so there it is for shapes, not small text.

## Rules

- Keep the cells where they are. Don't recolour, rotate, stretch, outline or add shadows or gradients.
- Leave clear space around the mark of at least a quarter of its width.
- In text, write "Infraflow" with a capital I.
