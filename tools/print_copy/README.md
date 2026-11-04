# Copy a photographed print

From the `living-memory` folder, using its Python 3.14 venv:

```sh
.venv/bin/python tools/print_copy/print_copy.py IN.jpg IN2.jpg --out tools/print_copy/copies
```

Add `--keep-border` to retain the print's own paper border. Without it, a clearly
identified pale border is removed. If its inner edge is uncertain, the tool
refuses the copy; inspect the check image or run with `--keep-border`.

Photograph **one flat print**, with dark cloth visible around every edge. Keep the
phone nearly parallel to it. Album pages, sleeves, curved prints, cropped-off
corners or weak edges may be refused. Retake glare or dust problems yourself.

Each successful input produces:

- `NAME-copy.jpg`: a straightened, perspective-flattened JPEG, quality 95, 4:4:4.
- `NAME-check.jpg`: a small view of the original with numbered print corners in
  green and the final picture crop in cyan. **Always inspect this before use.**

An uncertain result produces only a check image and a plain `not found` message.
Amber corners mean the outer print was found but its inner border was uncertain.
Unreadable files get a labelled placeholder check image. The command continues
through the batch; exit status is 0 for all successful, 1 for any failed file,
or 2 for conflicting output names/arguments. Existing outputs are never overwritten;
use a fresh output directory. Inputs with the same filename stem need separate runs.

The copy uses the original resolution, EXIF orientation (including mirroring),
and embedded JPEG ICC profile. There is no sharpening, colour adjustment, AI,
glare repair or dust removal. Perspective interpolation and JPEG re-encoding
necessarily change some pixel values. Two edge pixels are trimmed on each side
to exclude the cloth/paper transition. Output width and height use the longer of
each pair of photographed edges; exact physical proportions cannot be recovered
from an uncalibrated photograph alone. The reported signed angle is the correction
to the average top/bottom edge after EXIF orientation. Other EXIF tags are omitted.
Keep the original phone photos as the archive masters.

Dependencies are `opencv-python-headless` and `numpy`, installed only in `.venv`:

```sh
.venv/bin/python -m pip install opencv-python-headless numpy
.venv/bin/python tools/print_copy/test_print_copy.py
```

The test generates a patterned grey print, rotated 7 degrees with perspective skew
on near-black cloth. It checks size within 2%, straightness of the printed grid,
absence of cloth, border removal/retention, full resolution, EXIF, ICC transport,
refusal cases and file protection. It recreates only its three generated examples
in `tools/print_copy/test-output/`: `synthetic.jpg`, `synthetic-copy.jpg` and
`synthetic-check.jpg`. No real family photos were used to validate the detector.
