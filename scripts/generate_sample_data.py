from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate stage-1 sample images and masks.")
    parser.add_argument("output_dir", type=Path)
    return parser.parse_args()


def write_image(path: Path, image: np.ndarray) -> None:
    extension = path.suffix or ".png"
    ok, encoded = cv2.imencode(extension, image)
    if not ok:
        raise RuntimeError(f"无法编码测试图像：{path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encoded.tobytes())


def create_image(width: int, height: int, accent: tuple[int, int, int]) -> np.ndarray:
    x_gradient = np.linspace(25, 105, width, dtype=np.uint8)
    image = np.repeat(x_gradient[np.newaxis, :, np.newaxis], height, axis=0)
    image = np.repeat(image, 3, axis=2)
    image[:, :, 1] = np.clip(image[:, :, 1] + 35, 0, 255)
    cv2.rectangle(image, (80, 70), (360, 330), accent, -1)
    cv2.circle(image, (570, 250), 130, (190, 150, 70), -1)
    cv2.line(image, (30, 430), (760, 370), (230, 230, 230), 12)
    return image


def create_mask(width: int, height: int, offset: int = 0) -> np.ndarray:
    mask = np.zeros((height, width), dtype=np.uint8)
    cv2.rectangle(mask, (120 + offset, 100), (330 + offset, 305), 255, -1)
    cv2.circle(mask, (560, 250), 95, 255, -1)
    return mask


def main() -> None:
    args = parse_args()
    images_dir = args.output_dir / "images"
    masks_dir = args.output_dir / "predicted_masks"
    output_dir = args.output_dir / "corrected_masks"
    output_dir.mkdir(parents=True, exist_ok=True)

    write_image(
        images_dir / "田块_1.jpg",
        create_image(800, 500, (55, 135, 205)),
    )
    write_image(
        images_dir / "田块_2.png",
        create_image(800, 500, (80, 185, 95)),
    )
    write_image(
        images_dir / "田块_10.tif",
        create_image(800, 500, (170, 85, 165)),
    )

    write_image(masks_dir / "田块_1.png", create_mask(800, 500))
    write_image(masks_dir / "田块_2_mask.png", create_mask(800, 500, offset=35))

    print(images_dir)
    print(masks_dir)
    print(output_dir)


if __name__ == "__main__":
    main()
