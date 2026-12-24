"""Remove thin black render artefacts (shadow-acne arcs on the ceiling edge) from panoramas: ceiling zone only, inpainted."""
import sys, cv2, numpy as np
for p in sys.argv[1:]:
    im = cv2.imread(p); h, w = im.shape[:2]
    lum = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    mask = np.zeros((h, w), np.uint8)
    mask[: int(h * 0.42)] = (lum[: int(h * 0.42)] < 28).astype(np.uint8) * 255
    n0 = int((mask > 0).sum())
    mask = cv2.dilate(mask, np.ones((7, 7), np.uint8))
    out = cv2.inpaint(im, mask, 6, cv2.INPAINT_TELEA) if n0 else im
    cv2.imwrite(p, out, [cv2.IMWRITE_JPEG_QUALITY, 93]); print(p.split('/')[-1], "dark px:", n0)
