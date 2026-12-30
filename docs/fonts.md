# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/vwf.py` | Pixel columns drawn for this project | MIT, same as repo | yes | 95 printable ASCII glyphs on B01 page 1 | 8px ink area with 8px and 12px line cells, proportional advances and a real blank |

The name renderer and original symbols read the existing game sheets on the user's disc.
The build adds only the new Latin glyphs in the spare rows. See [marker.md](re/marker.md).
