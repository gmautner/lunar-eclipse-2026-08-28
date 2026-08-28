#!/usr/bin/env python3
"""Build a reproducible, non-generative HDR composite of the eclipsed Moon.

Every output pixel is derived from the recorded Canon CR2 frames by explicit
RAW development, translation registration, temporal median stacking, linear
radiance fusion, and deterministic tone mapping.  No generated or synthesized
image content is used.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RAW_DIR = Path("/media/gmautner/3239-6131/DCIM/100CANON")
WORK_DIR = PROJECT_ROOT / "work" / "maximum_hdr"
FULL_LINEAR_DIR = WORK_DIR / "full_linear"
DIAGNOSTICS_DIR = WORK_DIR / "diagnostics"
OUTPUT_DIR = PROJECT_ROOT / "output"

# The formal maximum was 01:12:52 BRT.  B232 begins at 01:12:59.00 BRT.
BRACKETS = {"B231": 5158, "B232": 5165, "B233": 5172}
CENTRAL_BRACKET = "B232"

# Canon bracket position, nominal exposure in seconds, and display label.
EXPOSURES = {
    1: (1 / 25, "1/25 s"),
    2: (1 / 3200, "1/3200 s"),
    3: (1 / 640, "1/640 s"),
    4: (1 / 125, "1/125 s"),
    5: (1 / 5, "1/5 s"),
    6: (1.0, "1 s"),
    7: (5.0, "5 s"),
}

# Ascending exposure order used by the radiance merge.  Positions 2 and 3 are
# substantially underexposed at maximum and add noise without extending the
# usable highlight range beyond position 4.
MERGE_POSITIONS = (4, 1, 5, 6, 7)

# Full-resolution LibRaw crop.  It contains the complete lunar disk in all
# three brackets with ample registration margin.
RAW_CROP = (1740, 1000, 1536, 1536)
FINAL_SIZE = 1152

# Fixed B232 as-shot white balance: 1883/1024, 1, 1811/1024, 1.  Supplying it
# explicitly prevents any per-frame auto-WB variation during RAW development.
FIXED_WB = (1.8388671875, 1.0, 1.7685546875, 1.0)


@dataclass
class Frame:
    bracket: str
    position: int
    number: int
    exposure: float
    level: np.ndarray
    signal: np.ndarray
    background: np.ndarray
    noise: np.ndarray


def luminance(bgr: np.ndarray) -> np.ndarray:
    """Linear sRGB luminance for an OpenCV BGR array."""

    return (
        0.0722 * bgr[..., 0]
        + 0.7152 * bgr[..., 1]
        + 0.2126 * bgr[..., 2]
    ).astype(np.float32)


def border_pixels(image: np.ndarray, width: int = 120) -> np.ndarray:
    return np.concatenate(
        (
            image[:width].reshape(-1, image.shape[-1]),
            image[-width:].reshape(-1, image.shape[-1]),
            image[:, :width].reshape(-1, image.shape[-1]),
            image[:, -width:].reshape(-1, image.shape[-1]),
        ),
        axis=0,
    )


def estimate_background(image: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    border = border_pixels(image)
    background = np.median(border, axis=0).astype(np.float32)
    mad = np.median(np.abs(border - background), axis=0)
    noise = np.maximum(1.4826 * mad, 1.0).astype(np.float32)
    return background, noise


def develop_raws(raw_dir: Path, force: bool = False) -> None:
    FULL_LINEAR_DIR.mkdir(parents=True, exist_ok=True)
    x, y, width, height = RAW_CROP
    for bracket, start in BRACKETS.items():
        for position in range(1, 8):
            number = start + position - 1
            source = raw_dir / f"IMG_{number}.CR2"
            target = FULL_LINEAR_DIR / f"IMG_{number}.tiff"
            if target.exists() and not force:
                continue
            if not source.exists():
                raise FileNotFoundError(source)
            command = [
                "dcraw_emu",
                "-r",
                *(f"{value:.10f}" for value in FIXED_WB),
                "-4",
                "-o",
                "1",
                "-q",
                "3",
                "-H",
                "0",
                "-T",
                "-B",
                str(x),
                str(y),
                str(width),
                str(height),
                "-Z",
                str(target),
                str(source),
            ]
            subprocess.run(command, check=True)


def load_frames() -> dict[tuple[str, int], Frame]:
    frames: dict[tuple[str, int], Frame] = {}
    for bracket, start in BRACKETS.items():
        for position in range(1, 8):
            number = start + position - 1
            path = FULL_LINEAR_DIR / f"IMG_{number}.tiff"
            level = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
            if level is None:
                raise RuntimeError(f"Could not read {path}")
            if level.dtype != np.uint16 or level.ndim != 3:
                raise RuntimeError(f"Unexpected TIFF format for {path}: {level.dtype} {level.shape}")
            level_f = level.astype(np.float32)
            background, noise = estimate_background(level_f)
            signal = np.maximum(level_f - background.reshape(1, 1, 3), 0.0)
            frames[(bracket, position)] = Frame(
                bracket=bracket,
                position=position,
                number=number,
                exposure=EXPOSURES[position][0],
                level=level_f,
                signal=signal,
                background=background,
                noise=noise,
            )
    return frames


def alignment_plane(signal: np.ndarray) -> np.ndarray:
    """Exposure-insensitive high-pass log luminance for phase correlation."""

    gray = luminance(signal)
    scale = max(float(np.percentile(gray, 99.6)), 1.0)
    compressed = np.log1p(np.maximum(gray, 0.0) * (40.0 / scale))
    fine = cv2.GaussianBlur(compressed, (0, 0), 0.8)
    plane = fine - cv2.GaussianBlur(fine, (0, 0), 14.0)
    plane -= float(np.mean(plane))
    std = float(np.std(plane))
    if std > 0:
        plane /= std
    return plane.astype(np.float32)


def phase_shift(reference: np.ndarray, target: np.ndarray) -> tuple[np.ndarray, float]:
    ref_plane = alignment_plane(reference)
    target_plane = alignment_plane(target)
    height, width = ref_plane.shape
    window = cv2.createHanningWindow((width, height), cv2.CV_32F)
    shift, response = cv2.phaseCorrelate(ref_plane, target_plane, window)
    return np.array(shift, dtype=np.float64), float(response)


def weighted_median(values: Iterable[float], weights: Iterable[float]) -> float:
    values_a = np.asarray(list(values), dtype=np.float64)
    weights_a = np.maximum(np.asarray(list(weights), dtype=np.float64), 1e-6)
    order = np.argsort(values_a)
    values_a = values_a[order]
    weights_a = weights_a[order]
    midpoint = 0.5 * float(np.sum(weights_a))
    return float(values_a[np.searchsorted(np.cumsum(weights_a), midpoint)])


def estimate_bracket_shifts(
    frames: dict[tuple[str, int], Frame]
) -> tuple[dict[str, np.ndarray], list[dict[str, float | int | str]]]:
    shifts = {CENTRAL_BRACKET: np.zeros(2, dtype=np.float64)}
    records: list[dict[str, float | int | str]] = []
    reliable_positions = (1, 4, 5, 6, 7)
    for bracket in BRACKETS:
        if bracket == CENTRAL_BRACKET:
            continue
        candidates: list[tuple[np.ndarray, float, int]] = []
        for position in reliable_positions:
            shift, response = phase_shift(
                frames[(CENTRAL_BRACKET, position)].signal,
                frames[(bracket, position)].signal,
            )
            candidates.append((shift, max(response, 0.01), position))
            records.append(
                {
                    "kind": "same_exposure",
                    "bracket": bracket,
                    "position": position,
                    "dx_target_vs_B232": float(shift[0]),
                    "dy_target_vs_B232": float(shift[1]),
                    "response": response,
                }
            )
        dx = weighted_median((item[0][0] for item in candidates), (item[1] for item in candidates))
        dy = weighted_median((item[0][1] for item in candidates), (item[1] for item in candidates))
        shifts[bracket] = np.array((dx, dy), dtype=np.float64)
    return shifts, records


def warp_translation(
    image: np.ndarray,
    shift_target_vs_reference: np.ndarray,
    interpolation: int = cv2.INTER_CUBIC,
) -> np.ndarray:
    """Move a target into reference coordinates using a phase-correlation shift."""

    height, width = image.shape[:2]
    matrix = np.array(
        [
            [1.0, 0.0, -float(shift_target_vs_reference[0])],
            [0.0, 1.0, -float(shift_target_vs_reference[1])],
        ],
        dtype=np.float32,
    )
    return cv2.warpAffine(
        image,
        matrix,
        (width, height),
        flags=interpolation,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=0,
    )


def build_temporal_inputs(
    frames: dict[tuple[str, int], Frame], bracket_shifts: dict[str, np.ndarray]
) -> tuple[
    dict[int, np.ndarray],
    dict[int, np.ndarray],
    dict[int, np.ndarray],
    dict[int, np.ndarray],
]:
    """Return central signals/levels and aligned three-frame temporal medians."""

    central_signals: dict[int, np.ndarray] = {}
    central_levels: dict[int, np.ndarray] = {}
    median_signals: dict[int, np.ndarray] = {}
    median_levels: dict[int, np.ndarray] = {}
    for position in range(1, 8):
        central = frames[(CENTRAL_BRACKET, position)]
        central_signals[position] = central.signal
        central_levels[position] = central.level
        aligned_signals = []
        aligned_levels = []
        for bracket in BRACKETS:
            frame = frames[(bracket, position)]
            shift = bracket_shifts[bracket]
            aligned_signals.append(warp_translation(frame.signal, shift))
            aligned_levels.append(warp_translation(frame.level, shift))
        median_signals[position] = np.median(np.stack(aligned_signals), axis=0).astype(np.float32)
        median_levels[position] = np.median(np.stack(aligned_levels), axis=0).astype(np.float32)
    return central_signals, central_levels, median_signals, median_levels


def estimate_cross_exposure_shifts(
    signals: dict[int, np.ndarray]
) -> tuple[dict[int, np.ndarray], list[dict[str, float | int | str]]]:
    """Register an exposure ladder, chaining only adjacent fivefold steps."""

    shifts: dict[int, np.ndarray] = {1: np.zeros(2, dtype=np.float64)}
    records: list[dict[str, float | int | str]] = []

    def record_pair(reference_position: int, target_position: int) -> np.ndarray:
        pair_shift, response = phase_shift(
            signals[reference_position], signals[target_position]
        )
        records.append(
            {
                "kind": "cross_exposure",
                "reference_position": reference_position,
                "target_position": target_position,
                "dx_pair": float(pair_shift[0]),
                "dy_pair": float(pair_shift[1]),
                "response": response,
            }
        )
        return pair_shift

    shifts[4] = record_pair(1, 4)
    shifts[5] = record_pair(1, 5)
    shifts[6] = shifts[5] + record_pair(5, 6)
    shifts[7] = shifts[6] + record_pair(6, 7)
    return shifts, records


def align_exposure_inputs(
    signals: dict[int, np.ndarray],
    levels: dict[int, np.ndarray],
    shifts: dict[int, np.ndarray],
) -> tuple[dict[int, np.ndarray], dict[int, np.ndarray]]:
    aligned_signals = {
        position: warp_translation(signals[position], shifts[position])
        for position in MERGE_POSITIONS
    }
    aligned_levels = {
        position: warp_translation(levels[position], shifts[position])
        for position in MERGE_POSITIONS
    }
    return aligned_signals, aligned_levels


def detect_lunar_disk(
    one_second_signal: np.ndarray, one_second_noise: np.ndarray
) -> tuple[float, float, float, np.ndarray]:
    """Fit the limb without letting the saturated 5 s halo enlarge the disk.

    Several conservative thresholds on the 1 s exposure give nearly identical
    enclosing circles.  Their median is more robust than a low threshold on the
    5 s exposure, whose saturated crescent and motion trail extend beyond the
    physical lunar limb.
    """

    gray = luminance(one_second_signal)
    noise_y = float(
        0.0722 * one_second_noise[0]
        + 0.7152 * one_second_noise[1]
        + 0.2126 * one_second_noise[2]
    )
    candidates: list[tuple[float, float, float, np.ndarray]] = []
    for multiplier in (30.0, 50.0, 80.0):
        threshold = max(multiplier * noise_y, 100.0)
        binary = (gray > threshold).astype(np.uint8)
        binary = cv2.morphologyEx(
            binary,
            cv2.MORPH_CLOSE,
            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)),
        )
        count, labels, stats, _ = cv2.connectedComponentsWithStats(binary, 8)
        if count < 2:
            continue
        component = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        component_mask = (labels == component).astype(np.uint8)
        contours, _ = cv2.findContours(
            component_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE
        )
        contour = max(contours, key=cv2.contourArea)
        (candidate_x, candidate_y), candidate_radius = cv2.minEnclosingCircle(contour)
        if 300.0 < candidate_radius < 600.0:
            candidates.append(
                (
                    float(candidate_x),
                    float(candidate_y),
                    float(candidate_radius),
                    component_mask,
                )
            )
    if not candidates:
        raise RuntimeError("Could not detect lunar disk")
    center_x = float(np.median([item[0] for item in candidates]))
    center_y = float(np.median([item[1] for item in candidates]))
    radius = float(np.median([item[2] for item in candidates]))
    component_mask = candidates[len(candidates) // 2][3]
    if not (300.0 < radius < 600.0):
        raise RuntimeError(f"Implausible lunar radius: {radius:.1f}px")
    return float(center_x), float(center_y), float(radius), component_mask


def disk_mask(shape: tuple[int, int], center_x: float, center_y: float, radius: float) -> np.ndarray:
    yy, xx = np.indices(shape, dtype=np.float32)
    distance = np.sqrt((xx - center_x) ** 2 + (yy - center_y) ** 2)
    inner = radius - 2.0
    outer = radius + 2.0
    t = np.clip((distance - inner) / (outer - inner), 0.0, 1.0)
    smooth = t * t * (3.0 - 2.0 * t)
    return (1.0 - smooth).astype(np.float32)


def noise_luminance(noise_bgr: np.ndarray) -> float:
    return float(
        0.0722 * noise_bgr[0] + 0.7152 * noise_bgr[1] + 0.2126 * noise_bgr[2]
    )


def exposure_ratio(
    short_signal: np.ndarray,
    short_level: np.ndarray,
    short_noise: float,
    long_signal: np.ndarray,
    long_level: np.ndarray,
    long_noise: float,
    mask: np.ndarray,
    expected: float,
) -> tuple[float, int]:
    short_y = luminance(short_signal)
    long_y = luminance(long_signal)
    valid = (
        (mask > 0.98)
        & (short_y > 15.0 * short_noise)
        & (long_y > 15.0 * long_noise)
        & (np.max(short_level, axis=2) < 0.62 * 65535.0)
        & (np.max(long_level, axis=2) < 0.62 * 65535.0)
    )
    ratios = long_y[valid] / np.maximum(short_y[valid], 1e-6)
    ratios = ratios[(ratios > 0.6 * expected) & (ratios < 1.4 * expected)]
    if ratios.size < 500:
        return expected, int(ratios.size)
    measured = float(np.median(ratios))
    # The nominal shutter durations remain the prior; calibration only corrects
    # modest transmission/quantization differences visible in overlap regions.
    calibrated = float(np.clip(measured, 0.85 * expected, 1.15 * expected))
    return calibrated, int(ratios.size)


def calibrate_effective_times(
    signals: dict[int, np.ndarray],
    levels: dict[int, np.ndarray],
    frame_noise: dict[int, float],
    mask: np.ndarray,
) -> tuple[dict[int, float], list[dict[str, float | int]]]:
    times = {position: EXPOSURES[position][0] for position in MERGE_POSITIONS}
    records: list[dict[str, float | int]] = []

    def ratio(short_position: int, long_position: int) -> float:
        nominal = EXPOSURES[long_position][0] / EXPOSURES[short_position][0]
        measured, count = exposure_ratio(
            signals[short_position],
            levels[short_position],
            frame_noise[short_position],
            signals[long_position],
            levels[long_position],
            frame_noise[long_position],
            mask,
            nominal,
        )
        records.append(
            {
                "short_position": short_position,
                "long_position": long_position,
                "nominal_ratio": nominal,
                "used_ratio": measured,
                "sample_count": count,
            }
        )
        return measured

    # Anchor at 1/25 s, the longest completely unclipped bright-crescent frame.
    times[1] = EXPOSURES[1][0]
    times[4] = times[1] / ratio(4, 1)
    times[5] = times[1] * ratio(1, 5)
    times[6] = times[5] * ratio(5, 6)
    times[7] = times[6] * ratio(6, 7)
    return times, records


def smoothstep(value: np.ndarray) -> np.ndarray:
    clipped = np.clip(value, 0.0, 1.0)
    return clipped * clipped * (3.0 - 2.0 * clipped)


def merge_radiance(
    signals: dict[int, np.ndarray],
    levels: dict[int, np.ndarray],
    effective_times: dict[int, float],
    frame_noise: dict[int, float],
    moon_mask: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, dict[int, float]]:
    weighted_radiance = np.zeros_like(next(iter(signals.values())), dtype=np.float64)
    total_weight = np.zeros(moon_mask.shape, dtype=np.float64)
    weight_stack = []
    mean_weights: dict[int, float] = {}
    saturation_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))

    for position in MERGE_POSITIONS:
        signal = signals[position]
        level = levels[position]
        gray = luminance(signal)
        noise = max(frame_noise[position], 1.0)
        low_weight = smoothstep((gray - 5.0 * noise) / (20.0 * noise))

        maximum_level = np.max(level, axis=2)
        high_weight = 1.0 - smoothstep(
            (maximum_level - 0.62 * 65535.0) / (0.28 * 65535.0)
        )
        saturated = cv2.dilate(
            (maximum_level >= 0.90 * 65535.0).astype(np.uint8),
            saturation_kernel,
        ).astype(np.float32)
        high_weight *= 1.0 - saturated

        # Square-root exposure weighting keeps the 5 s frame as the low-noise
        # base while retaining useful high-frequency information from 1 s.
        exposure_weight = math.sqrt(effective_times[position])
        weight = low_weight * high_weight * exposure_weight * moon_mask
        radiance = signal / max(effective_times[position], 1e-9)
        weighted_radiance += radiance.astype(np.float64) * weight[..., None]
        total_weight += weight
        weight_stack.append(weight)
        mean_weights[position] = float(np.mean(weight[moon_mask > 0.98]))

    fallback = signals[1] / effective_times[1]
    hdr = np.where(
        total_weight[..., None] > 1e-8,
        weighted_radiance / np.maximum(total_weight[..., None], 1e-8),
        fallback,
    ).astype(np.float32)
    hdr = np.maximum(hdr, 0.0)
    hdr *= moon_mask[..., None]
    dominant_indices = np.argmax(np.stack(weight_stack), axis=0)
    dominant_positions = np.take(np.asarray(MERGE_POSITIONS), dominant_indices)
    dominant_positions[moon_mask < 0.02] = 0
    return hdr, dominant_positions.astype(np.uint8), mean_weights


def crop_bounds(center_x: float, center_y: float, size: int, shape: tuple[int, int]) -> tuple[int, int, int, int]:
    left = int(round(center_x - size / 2))
    top = int(round(center_y - size / 2))
    left = min(max(left, 0), shape[1] - size)
    top = min(max(top, 0), shape[0] - size)
    return left, top, left + size, top + size


def crop_array(array: np.ndarray, bounds: tuple[int, int, int, int]) -> np.ndarray:
    left, top, right, bottom = bounds
    return array[top:bottom, left:right]


def srgb_encode(linear_bgr: np.ndarray) -> np.ndarray:
    linear_bgr = np.clip(linear_bgr, 0.0, 1.0)
    return np.where(
        linear_bgr <= 0.0031308,
        12.92 * linear_bgr,
        1.055 * np.power(linear_bgr, 1.0 / 2.4) - 0.055,
    )


def tone_map(
    hdr_bgr: np.ndarray,
    moon_mask: np.ndarray,
    white_level: float,
    strength: float,
    saturation: float = 1.08,
    detail_amount: float = 0.16,
) -> np.ndarray:
    scene = np.maximum(hdr_bgr / max(white_level, 1e-9), 0.0)
    scene_y = luminance(scene)
    mapped_y = np.log1p(strength * scene_y) / math.log1p(strength)
    mapped_y = np.clip(mapped_y, 0.0, 1.0)

    # Mild, bounded local contrast from the actual merged luminance.
    blurred = cv2.GaussianBlur(mapped_y, (0, 0), 1.25)
    detailed_y = np.clip(mapped_y + detail_amount * (mapped_y - blurred), 0.0, 1.0)
    mapped = scene * (detailed_y / np.maximum(scene_y, 1e-8))[..., None]

    gray = luminance(mapped)[..., None]
    mapped = gray + saturation * (mapped - gray)
    maximum = np.maximum(np.max(mapped, axis=2, keepdims=True), 1.0)
    mapped /= maximum
    mapped *= moon_mask[..., None]
    return srgb_encode(mapped).astype(np.float32)


def write_png16(path: Path, bgr: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = np.round(np.clip(bgr, 0.0, 1.0) * 65535.0).astype(np.uint16)
    if not cv2.imwrite(str(path), encoded):
        raise RuntimeError(f"Could not write {path}")


def label_font(size: int = 26) -> ImageFont.ImageFont:
    font_path = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    if font_path.exists():
        return ImageFont.truetype(str(font_path), size)
    return ImageFont.load_default()


def make_contact_sheet(
    items: list[tuple[str, np.ndarray]],
    path: Path,
    columns: int,
    tile_size: int = 480,
) -> None:
    rows = math.ceil(len(items) / columns)
    label_height = 48
    canvas = Image.new(
        "RGB",
        (columns * tile_size, rows * (tile_size + label_height)),
        (24, 24, 24),
    )
    font = label_font(24)
    draw = ImageDraw.Draw(canvas)
    for index, (label, bgr) in enumerate(items):
        row, column = divmod(index, columns)
        rgb8 = np.round(np.clip(bgr[..., ::-1], 0.0, 1.0) * 255.0).astype(np.uint8)
        tile = Image.fromarray(rgb8).resize((tile_size, tile_size), Image.Resampling.LANCZOS)
        x = column * tile_size
        y = row * (tile_size + label_height)
        canvas.paste(tile, (x, y))
        draw.text((x + 10, y + tile_size + 8), label, fill=(235, 235, 235), font=font)
    path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(path)


def exposure_preview(signal: np.ndarray, moon_mask: np.ndarray) -> np.ndarray:
    gray = luminance(signal)
    samples = gray[moon_mask > 0.98]
    white = max(float(np.percentile(samples, 99.8)), 1.0)
    scene = np.maximum(signal / white, 0.0)
    scene_y = luminance(scene)
    mapped_y = np.log1p(35.0 * scene_y) / math.log1p(35.0)
    mapped = scene * (mapped_y / np.maximum(scene_y, 1e-8))[..., None]
    maximum = np.maximum(np.max(mapped, axis=2, keepdims=True), 1.0)
    mapped = mapped / maximum * moon_mask[..., None]
    return srgb_encode(mapped)


def dominant_map_image(dominant: np.ndarray) -> np.ndarray:
    colors_bgr = {
        0: (0.0, 0.0, 0.0),
        4: (0.95, 0.35, 0.20),
        1: (0.10, 0.85, 0.95),
        5: (0.20, 0.85, 0.25),
        6: (0.90, 0.25, 0.90),
        7: (0.95, 0.75, 0.15),
    }
    image = np.zeros((*dominant.shape, 3), dtype=np.float32)
    for position, color in colors_bgr.items():
        image[dominant == position] = color
    return image


def sharpness_score(signal: np.ndarray, level: np.ndarray, noise: float, mask: np.ndarray) -> float:
    gray = luminance(signal)
    scale = max(float(np.percentile(gray[mask > 0.98], 99.5)), 1.0)
    normalized = np.log1p(30.0 * np.maximum(gray, 0.0) / scale) / math.log1p(30.0)
    laplacian = cv2.Laplacian(normalized.astype(np.float32), cv2.CV_32F, ksize=3)
    valid = (
        (mask > 0.98)
        & (gray > 12.0 * noise)
        & (np.max(level, axis=2) < 0.80 * 65535.0)
    )
    if np.count_nonzero(valid) < 500:
        return float("nan")
    return float(np.sqrt(np.mean(np.square(laplacian[valid]))))


def save_quality_metrics(
    frames: dict[tuple[str, int], Frame],
    bracket_shifts: dict[str, np.ndarray],
    moon_mask: np.ndarray,
) -> list[dict[str, float | int | str]]:
    records: list[dict[str, float | int | str]] = []
    for bracket, start in BRACKETS.items():
        for position in range(1, 8):
            frame = frames[(bracket, position)]
            shift = bracket_shifts[bracket]
            signal = warp_translation(frame.signal, shift)
            level = warp_translation(frame.level, shift)
            score = sharpness_score(
                signal,
                level,
                noise_luminance(frame.noise),
                moon_mask,
            )
            records.append(
                {
                    "bracket": bracket,
                    "file": f"IMG_{start + position - 1}.CR2",
                    "position": position,
                    "exposure": EXPOSURES[position][1],
                    "sharpness_score": score,
                }
            )
    path = DIAGNOSTICS_DIR / "quality_metrics.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    return records


def build_variant(
    name: str,
    signals: dict[int, np.ndarray],
    levels: dict[int, np.ndarray],
    frames: dict[tuple[str, int], Frame],
    moon_mask: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, dict[str, object]]:
    cross_shifts, cross_records = estimate_cross_exposure_shifts(signals)
    aligned_signals, aligned_levels = align_exposure_inputs(
        signals, levels, cross_shifts
    )
    frame_noise = {
        position: noise_luminance(frames[(CENTRAL_BRACKET, position)].noise)
        for position in MERGE_POSITIONS
    }
    effective_times, calibration_records = calibrate_effective_times(
        aligned_signals, aligned_levels, frame_noise, moon_mask
    )
    hdr, dominant, mean_weights = merge_radiance(
        aligned_signals,
        aligned_levels,
        effective_times,
        frame_noise,
        moon_mask,
    )
    report = {
        "name": name,
        "cross_exposure_alignment": cross_records,
        "cross_exposure_cumulative_shifts": {
            str(position): [float(value) for value in shift]
            for position, shift in cross_shifts.items()
        },
        "effective_exposure_seconds": {
            str(position): float(value) for position, value in effective_times.items()
        },
        "calibration": calibration_records,
        "mean_merge_weight_inside_disk": {
            str(position): value for position, value in mean_weights.items()
        },
    }
    return hdr, dominant, report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    parser.add_argument("--force-develop", action="store_true")
    args = parser.parse_args()

    DIAGNOSTICS_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    develop_raws(args.raw_dir, force=args.force_develop)
    frames = load_frames()

    bracket_shifts, bracket_alignment_records = estimate_bracket_shifts(frames)
    central_signals, central_levels, median_signals, median_levels = build_temporal_inputs(
        frames, bracket_shifts
    )

    # Initial cross-exposure registration lets the 1 s frame define the disk
    # in the same coordinate system as the 1/25 s reference.  The 5 s exposure
    # is deliberately not used for the limb fit because its saturated halo and
    # roughly nine-pixel motion trail make the apparent disk too large.
    initial_cross, _ = estimate_cross_exposure_shifts(median_signals)
    aligned_one_second = warp_translation(median_signals[6], initial_cross[6])
    center_x, center_y, radius, _ = detect_lunar_disk(
        aligned_one_second,
        frames[(CENTRAL_BRACKET, 6)].noise,
    )
    moon_mask = disk_mask(aligned_one_second.shape[:2], center_x, center_y, radius)
    bounds = crop_bounds(center_x, center_y, FINAL_SIZE, moon_mask.shape)

    single_hdr, single_dominant, single_report = build_variant(
        "single_B232", central_signals, central_levels, frames, moon_mask
    )
    median_hdr, median_dominant, median_report = build_variant(
        "median_B231_B232_B233", median_signals, median_levels, frames, moon_mask
    )

    # Use one common scene-referred white so comparisons differ only in their
    # temporal input and tone curve.
    disk_values = luminance(median_hdr)[moon_mask > 0.98]
    white_level = float(np.percentile(disk_values, 99.85))
    tone_variants = (
        ("natural", 120.0),
        ("balanced", 350.0),
        ("shadow_detail", 900.0),
    )
    comparison_items: list[tuple[str, np.ndarray]] = []
    for label, strength in tone_variants:
        rendered = tone_map(median_hdr, moon_mask, white_level, strength)
        cropped = crop_array(rendered, bounds)
        output_path = OUTPUT_DIR / f"maximum_hdr_{label}_2026-08-28.png"
        write_png16(output_path, cropped)
        comparison_items.append((f"{label} — tone strength {strength:g}", cropped))

    single_rendered = tone_map(single_hdr, moon_mask, white_level, 350.0)
    single_cropped = crop_array(single_rendered, bounds)
    write_png16(OUTPUT_DIR / "maximum_hdr_single_bracket_2026-08-28.png", single_cropped)

    linear_normalized = crop_array(median_hdr / max(white_level, 1e-9), bounds).astype(np.float32)
    cv2.imwrite(
        str(OUTPUT_DIR / "maximum_hdr_scene_linear_2026-08-28.tiff"),
        linear_normalized,
        [cv2.IMWRITE_TIFF_COMPRESSION, 1],
    )

    make_contact_sheet(
        comparison_items,
        OUTPUT_DIR / "maximum_hdr_tone_comparison_2026-08-28.png",
        columns=3,
        tile_size=600,
    )

    source_items: list[tuple[str, np.ndarray]] = []
    for position in range(1, 8):
        source_crop = crop_array(central_signals[position], bounds)
        mask_crop = crop_array(moon_mask, bounds)
        preview = exposure_preview(source_crop, mask_crop)
        number = BRACKETS[CENTRAL_BRACKET] + position - 1
        source_items.append(
            (f"IMG_{number}.CR2 — pos {position}, {EXPOSURES[position][1]}", preview)
        )
    make_contact_sheet(
        source_items,
        OUTPUT_DIR / "maximum_bracket_source_contact_2026-08-28.png",
        columns=4,
        tile_size=420,
    )

    write_png16(
        DIAGNOSTICS_DIR / "dominant_exposure_median3.png",
        crop_array(dominant_map_image(median_dominant), bounds),
    )
    write_png16(
        DIAGNOSTICS_DIR / "dominant_exposure_single.png",
        crop_array(dominant_map_image(single_dominant), bounds),
    )
    quality_records = save_quality_metrics(frames, bracket_shifts, moon_mask)

    report = {
        "method": "deterministic RAW registration, temporal median, and radiance fusion",
        "raw_crop_xywh": list(RAW_CROP),
        "final_crop_ltrb": list(bounds),
        "lunar_disk": {
            "center_x": center_x,
            "center_y": center_y,
            "radius": radius,
        },
        "fixed_white_balance_multipliers": list(FIXED_WB),
        "bracket_shifts_target_vs_B232": {
            key: [float(value) for value in shift]
            for key, shift in bracket_shifts.items()
        },
        "same_exposure_alignment": bracket_alignment_records,
        "single_bracket": single_report,
        "median_three_brackets": median_report,
        "white_level_linear_radiance": white_level,
        "quality_metrics": quality_records,
    }
    report_path = DIAGNOSTICS_DIR / "processing_report.json"
    report_path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")

    print(f"Lunar disk: center=({center_x:.2f}, {center_y:.2f}), radius={radius:.2f}px")
    print("Bracket shifts (target relative to B232):")
    for bracket, shift in bracket_shifts.items():
        print(f"  {bracket}: dx={shift[0]:+.3f}px dy={shift[1]:+.3f}px")
    print(f"Scene-referred white level: {white_level:.3f}")
    print(f"Outputs written to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
