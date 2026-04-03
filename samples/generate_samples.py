"""
Generate sample images for cv-15 Medical X-ray Classifier.
Run: pip install Pillow numpy && python generate_samples.py
Output: 4 grayscale images — normal chest, pneumonia-like, nodule, effusion.
"""
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
import os

OUT = os.path.dirname(__file__)


def save(img, name):
    img.save(os.path.join(OUT, name))
    print(f"  created: {name}")


def base_chest(W=512, H=512):
    arr = np.zeros((H, W), dtype=np.uint8)
    # background
    arr[:] = 30
    # ribcage outline
    cx, cy = W // 2, H // 2
    # lung fields (lighter)
    for lx, rx in [(cx - 180, cx - 20), (cx + 20, cx + 180)]:
        for y in range(cy - 160, cy + 160):
            for x in range(lx, rx):
                dist = ((x - (lx + rx) // 2) ** 2 / ((rx - lx) // 2) ** 2 +
                        (y - cy) ** 2 / 160 ** 2)
                if dist < 1.0:
                    arr[y, x] = min(255, int(180 - dist * 80))
    # spine
    arr[cy - 200:cy + 200, cx - 8:cx + 8] = 220
    # ribs
    for i in range(8):
        ry = cy - 150 + i * 40
        for side in [-1, 1]:
            for x in range(20, 160):
                rx = cx + side * x
                ry2 = ry + int(x * 0.15)
                if 0 <= ry2 < H and 0 <= rx < W:
                    arr[ry2, rx] = min(255, arr[ry2, rx] + 60)
    return arr


def normal_chest():
    arr = base_chest()
    img = Image.fromarray(arr, mode="L").filter(ImageFilter.GaussianBlur(1))
    d = ImageDraw.Draw(img)
    d.text((10, 490), "Normal", fill=200)
    return img.convert("RGB")


def pneumonia():
    arr = base_chest()
    # add consolidation (bright patch in right lower lobe)
    cx, cy = 256, 256
    for y in range(cy + 40, cy + 130):
        for x in range(cx + 30, cx + 150):
            dist = ((x - (cx + 90)) ** 2 / 60 ** 2 + (y - (cy + 85)) ** 2 / 45 ** 2)
            if dist < 1.0:
                arr[y, x] = min(255, arr[y, x] + int(100 * (1 - dist)))
    img = Image.fromarray(arr, mode="L").filter(ImageFilter.GaussianBlur(1.5))
    d = ImageDraw.Draw(img)
    d.text((10, 490), "Pneumonia", fill=200)
    return img.convert("RGB")


def nodule():
    arr = base_chest()
    # small bright nodule in left upper lobe
    cx, cy = 256, 256
    nx, ny = cx - 80, cy - 60
    for y in range(ny - 15, ny + 15):
        for x in range(nx - 15, nx + 15):
            dist = ((x - nx) ** 2 + (y - ny) ** 2) / 15 ** 2
            if dist < 1.0 and 0 <= y < 512 and 0 <= x < 512:
                arr[y, x] = min(255, arr[y, x] + int(120 * (1 - dist)))
    img = Image.fromarray(arr, mode="L").filter(ImageFilter.GaussianBlur(1))
    d = ImageDraw.Draw(img)
    d.text((10, 490), "Nodule", fill=200)
    return img.convert("RGB")


def effusion():
    arr = base_chest()
    # pleural effusion — bright blunting at right base
    cx, cy = 256, 256
    for y in range(cy + 100, cy + 180):
        for x in range(cx + 20, cx + 180):
            if y < 512 and x < 512:
                fade = (y - (cy + 100)) / 80
                arr[y, x] = min(255, arr[y, x] + int(90 * fade))
    img = Image.fromarray(arr, mode="L").filter(ImageFilter.GaussianBlur(2))
    d = ImageDraw.Draw(img)
    d.text((10, 490), "Effusion", fill=200)
    return img.convert("RGB")


if __name__ == "__main__":
    print("Generating cv-15 samples...")
    save(normal_chest(), "sample_normal.jpg")
    save(pneumonia(), "sample_pneumonia.jpg")
    save(nodule(), "sample_nodule.jpg")
    save(effusion(), "sample_effusion.jpg")
    print("Done — 4 images in samples/")
