#!/usr/bin/env python3
"""Build a deterministic HDR composite near 50% umbral area coverage.

The selected epoch is the ingress crossing near 2026-08-28 00:14:16 BRT.
All pixels come from the recorded CR2 files through explicit RAW development,
registration, temporal medians, radiance fusion, and tone mapping.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import subprocess
from pathlib import Path

import cv2
import numpy as np

import build_maximum_hdr as core


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RAW_DIR = Path("/media/gmautner/3239-6131/DCIM/100CANON")
WORK_DIR = PROJECT_ROOT / "work" / "half_shadow_hdr"
FULL_LINEAR_DIR = WORK_DIR / "full_linear"
DIAGNOSTICS_DIR = WORK_DIR / "diagnostics"
OUTPUT_DIR = PROJECT_ROOT / "output"

BRACKETS = {"B113": 4332, "B114": 4339, "B115": 4346}
CENTRAL_BRACKET = "B114"
TARGET_INGRESS_BRT = "2026-08-28 00:14:16"
TARGET_EGRESS_BRT = "2026-08-28 02:11:09"

EXPOSURES = core.EXPOSURES
MERGE_POSITIONS = (3, 4, 1, 5, 6, 7)
SHARP_POSITIONS = (3, 4, 1, 5, 6)
RAW_CROP = (1390, 660, 1536, 1536)
FINAL_SIZE = 1152
FIXED_WB = core.FIXED_WB


def develop_raws(raw_dir: Path, force: bool = False) -> None:
    FULL_LINEAR_DIR.mkdir(parents=True, exist_ok=True)
    x, y, width, height = RAW_CROP
    for start in BRACKETS.values():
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


def load_frames() -> dict[tuple[str, int], core.Frame]:
    frames: dict[tuple[str, int], core.Frame] = {}
    for bracket, start in BRACKETS.items():
        for position in range(1, 8):
            number = start + position - 1
            path = FULL_LINEAR_DIR / f"IMG_{number}.tiff"
            level = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
            if level is None or level.dtype != np.uint16:
                raise RuntimeError(f"Unexpected or unreadable TIFF: {path}")
            level_f = level.astype(np.float32)
            background, noise = core.estimate_background(level_f)
            signal = np.maximum(level_f - background.reshape(1, 1, 3), 0.0)
            frames[(bracket, position)] = core.Frame(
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


def estimate_bracket_shifts(
    frames: dict[tuple[str, int], core.Frame]
) -> tuple[dict[str, np.ndarray], list[dict[str, float | int | str]]]:
    shifts = {CENTRAL_BRACKET: np.zeros(2, dtype=np.float64)}
    records: list[dict[str, float | int | str]] = []
    reliable_positions = (1, 2, 3, 4, 5, 6, 7)
    for bracket in BRACKETS:
        if bracket == CENTRAL_BRACKET:
            continue
        candidates = []
        for position in reliable_positions:
            shift, response = core.phase_shift(
                frames[(CENTRAL_BRACKET, position)].signal,
                frames[(bracket, position)].signal,
            )
            candidates.append((shift, max(response, 0.01)))
            records.append(
                {
                    "bracket": bracket,
                    "position": position,
                    "dx_target_vs_B114": float(shift[0]),
                    "dy_target_vs_B114": float(shift[1]),
                    "response": response,
                }
            )
        dx = core.weighted_median(
            (item[0][0] for item in candidates),
            (item[1] for item in candidates),
        )
        dy = core.weighted_median(
            (item[0][1] for item in candidates),
            (item[1] for item in candidates),
        )
        shifts[bracket] = np.array((dx, dy), dtype=np.float64)
    return shifts, records


def build_temporal_inputs(
    frames: dict[tuple[str, int], core.Frame],
    bracket_shifts: dict[str, np.ndarray],
) -> tuple[
    dict[int, np.ndarray],
    dict[int, np.ndarray],
    dict[int, np.ndarray],
    dict[int, np.ndarray],
]:
    central_signals: dict[int, np.ndarray] = {}
    central_levels: dict[int, np.ndarray] = {}
    median_signals: dict[int, np.ndarray] = {}
    median_levels: dict[int, np.ndarray] = {}
    for position in range(1, 8):
        central = frames[(CENTRAL_BRACKET, position)]
        central_signals[position] = central.signal
        central_levels[position] = central.level
        signals = []
        levels = []
        for bracket in BRACKETS:
            frame = frames[(bracket, position)]
            signals.append(
                core.warp_translation(frame.signal, bracket_shifts[bracket])
            )
            levels.append(
                core.warp_translation(frame.level, bracket_shifts[bracket])
            )
        median_signals[position] = np.median(np.stack(signals), axis=0).astype(
            np.float32
        )
        median_levels[position] = np.median(np.stack(levels), axis=0).astype(
            np.float32
        )
    return central_signals, central_levels, median_signals, median_levels


def homogeneous(matrix_2x3: np.ndarray) -> np.ndarray:
    matrix = np.eye(3, dtype=np.float64)
    matrix[:2] = matrix_2x3
    return matrix


def phase_alignment_matrix(
    reference: np.ndarray,
    target: np.ndarray,
    label: str,
    records: list[dict[str, object]],
) -> np.ndarray:
    shift, response = core.phase_shift(reference, target)
    matrix = np.array(
        [[1.0, 0.0, -shift[0]], [0.0, 1.0, -shift[1]]],
        dtype=np.float64,
    )
    records.append(
        {
            "pair": label,
            "method": "phase_translation",
            "phase_dx": float(shift[0]),
            "phase_dy": float(shift[1]),
            "response": response,
            "target_to_reference_matrix": matrix.tolist(),
        }
    )
    return homogeneous(matrix)


def feature_view(
    signal: np.ndarray, level: np.ndarray, noise_y: float
) -> tuple[np.ndarray, np.ndarray]:
    gray = core.luminance(signal)
    scale = max(float(np.percentile(gray, 99.5)), 1.0)
    compressed = np.log1p(gray * (50.0 / scale)) / math.log(51.0)
    low, high = np.percentile(compressed, (1.0, 99.8))
    view = np.uint8(np.clip((compressed - low) / max(high - low, 1e-8), 0, 1) * 255)
    view = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(view)
    mask = (
        (gray > 8.0 * noise_y)
        & (np.max(level, axis=2) < 0.80 * 65535.0)
    ).astype(np.uint8)
    mask = cv2.erode(mask, np.ones((3, 3), dtype=np.uint8)) * 255
    return view, mask


def sift_alignment_matrix(
    reference_signal: np.ndarray,
    reference_level: np.ndarray,
    reference_noise: float,
    target_signal: np.ndarray,
    target_level: np.ndarray,
    target_noise: float,
    label: str,
    records: list[dict[str, object]],
) -> np.ndarray:
    reference_view, reference_mask = feature_view(
        reference_signal, reference_level, reference_noise
    )
    target_view, target_mask = feature_view(
        target_signal, target_level, target_noise
    )
    sift = cv2.SIFT_create(
        nfeatures=7000, contrastThreshold=0.005, edgeThreshold=15
    )
    reference_keys, reference_desc = sift.detectAndCompute(
        reference_view, reference_mask
    )
    target_keys, target_desc = sift.detectAndCompute(target_view, target_mask)
    if reference_desc is None or target_desc is None:
        raise RuntimeError(f"No SIFT descriptors for {label}")
    matches = cv2.BFMatcher().knnMatch(target_desc, reference_desc, k=2)
    good = [first for first, second in matches if first.distance < 0.75 * second.distance]
    if len(good) < 8:
        raise RuntimeError(f"Too few SIFT matches for {label}: {len(good)}")
    source_points = np.float32(
        [target_keys[match.queryIdx].pt for match in good]
    )
    destination_points = np.float32(
        [reference_keys[match.trainIdx].pt for match in good]
    )
    matrix, inliers = cv2.estimateAffinePartial2D(
        source_points,
        destination_points,
        method=cv2.RANSAC,
        ransacReprojThreshold=2.0,
        maxIters=5000,
        confidence=0.999,
    )
    if matrix is None or inliers is None:
        raise RuntimeError(f"SIFT transform failed for {label}")
    inlier_count = int(np.sum(inliers))
    scale = math.hypot(float(matrix[0, 0]), float(matrix[1, 0]))
    rotation_degrees = math.degrees(
        math.atan2(float(matrix[1, 0]), float(matrix[0, 0]))
    )
    if inlier_count < 20 or not (0.995 <= scale <= 1.005):
        raise RuntimeError(
            f"Unreliable SIFT transform for {label}: {inlier_count} inliers, scale {scale}"
        )
    records.append(
        {
            "pair": label,
            "method": "SIFT_affine_partial_RANSAC",
            "keypoints_reference": len(reference_keys),
            "keypoints_target": len(target_keys),
            "ratio_test_matches": len(good),
            "inliers": inlier_count,
            "scale": scale,
            "rotation_degrees": rotation_degrees,
            "target_to_reference_matrix": matrix.tolist(),
        }
    )
    return homogeneous(matrix)


def estimate_cross_exposure_transforms(
    signals: dict[int, np.ndarray],
    levels: dict[int, np.ndarray],
    frame_noise: dict[int, float],
) -> tuple[dict[int, np.ndarray], list[dict[str, object]]]:
    """Align the exposure ladder to position 3 (1/640 s)."""

    records: list[dict[str, object]] = []
    transforms: dict[int, np.ndarray] = {3: np.eye(3, dtype=np.float64)}

    matrix_3_from_4 = sift_alignment_matrix(
        signals[3],
        levels[3],
        frame_noise[3],
        signals[4],
        levels[4],
        frame_noise[4],
        "pos3_from_pos4",
        records,
    )
    transforms[4] = matrix_3_from_4

    matrix_4_from_1 = phase_alignment_matrix(
        signals[4], signals[1], "pos4_from_pos1", records
    )
    transforms[1] = transforms[4] @ matrix_4_from_1

    matrix_1_from_5 = phase_alignment_matrix(
        signals[1], signals[5], "pos1_from_pos5", records
    )
    transforms[5] = transforms[1] @ matrix_1_from_5

    matrix_5_from_6 = sift_alignment_matrix(
        signals[5],
        levels[5],
        frame_noise[5],
        signals[6],
        levels[6],
        frame_noise[6],
        "pos5_from_pos6",
        records,
    )
    transforms[6] = transforms[5] @ matrix_5_from_6

    matrix_6_from_7 = sift_alignment_matrix(
        signals[6],
        levels[6],
        frame_noise[6],
        signals[7],
        levels[7],
        frame_noise[7],
        "pos6_from_pos7",
        records,
    )
    transforms[7] = transforms[6] @ matrix_6_from_7
    return transforms, records


def warp_affine(image: np.ndarray, transform: np.ndarray) -> np.ndarray:
    height, width = image.shape[:2]
    return cv2.warpAffine(
        image,
        transform[:2].astype(np.float32),
        (width, height),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=0,
    )


def align_exposures(
    signals: dict[int, np.ndarray],
    levels: dict[int, np.ndarray],
    transforms: dict[int, np.ndarray],
) -> tuple[dict[int, np.ndarray], dict[int, np.ndarray]]:
    aligned_signals = {
        position: warp_affine(signals[position], transforms[position])
        for position in MERGE_POSITIONS
    }
    aligned_levels = {
        position: warp_affine(levels[position], transforms[position])
        for position in MERGE_POSITIONS
    }
    return aligned_signals, aligned_levels


def detect_lunar_circle(position3_signal: np.ndarray) -> tuple[float, float, float]:
    gray = core.luminance(position3_signal)
    scale = max(float(np.percentile(gray, 99.7)), 1.0)
    compressed = np.log1p(gray * (50.0 / scale)) / math.log(51.0)
    view = np.uint8(np.clip(compressed, 0, 1) * 255)
    view = cv2.GaussianBlur(view, (0, 0), 2.0)
    circles = cv2.HoughCircles(
        view,
        cv2.HOUGH_GRADIENT,
        dp=1.2,
        minDist=200,
        param1=80,
        param2=30,
        minRadius=370,
        maxRadius=440,
    )
    if circles is None:
        raise RuntimeError("Could not detect the lunar limb")
    center = np.array((view.shape[1] / 2, view.shape[0] / 2))
    candidates = sorted(
        circles[0],
        key=lambda circle: float(np.linalg.norm(circle[:2] - center)),
    )
    center_x, center_y, radius = (float(value) for value in candidates[0])
    return center_x, center_y, radius


def lunar_support(
    shape: tuple[int, int], center_x: float, center_y: float, radius: float
) -> np.ndarray:
    yy, xx = np.indices(shape, dtype=np.float32)
    distance = np.hypot(xx - center_x, yy - center_y)
    inner = radius + 2.0
    outer = radius + 4.0
    transition = np.clip((distance - inner) / (outer - inner), 0.0, 1.0)
    return (1.0 - transition * transition * (3.0 - 2.0 * transition)).astype(
        np.float32
    )


def exposure_ratio(
    short_position: int,
    long_position: int,
    signals: dict[int, np.ndarray],
    levels: dict[int, np.ndarray],
    frame_noise: dict[int, float],
    mask: np.ndarray,
) -> tuple[float, int]:
    expected = EXPOSURES[long_position][0] / EXPOSURES[short_position][0]
    short_y = core.luminance(signals[short_position])
    long_y = core.luminance(signals[long_position])
    valid = (
        (mask > 0.99)
        & (short_y > 15.0 * frame_noise[short_position])
        & (long_y > 15.0 * frame_noise[long_position])
        & (np.max(levels[short_position], axis=2) < 0.55 * 65535.0)
        & (np.max(levels[long_position], axis=2) < 0.55 * 65535.0)
    )
    ratios = long_y[valid] / np.maximum(short_y[valid], 1e-8)
    ratios = ratios[(ratios > 0.6 * expected) & (ratios < 1.4 * expected)]
    if ratios.size < 500:
        return expected, int(ratios.size)
    measured = float(np.median(ratios))
    return float(np.clip(measured, 0.85 * expected, 1.15 * expected)), int(
        ratios.size
    )


def calibrate_times(
    signals: dict[int, np.ndarray],
    levels: dict[int, np.ndarray],
    frame_noise: dict[int, float],
    mask: np.ndarray,
) -> tuple[dict[int, float], list[dict[str, float | int]]]:
    times = {position: EXPOSURES[position][0] for position in MERGE_POSITIONS}
    times[3] = EXPOSURES[3][0]
    records: list[dict[str, float | int]] = []
    for short_position, long_position in zip(MERGE_POSITIONS, MERGE_POSITIONS[1:]):
        ratio, count = exposure_ratio(
            short_position,
            long_position,
            signals,
            levels,
            frame_noise,
            mask,
        )
        if short_position == 3:
            times[long_position] = times[3] * ratio
        else:
            times[long_position] = times[short_position] * ratio
        records.append(
            {
                "short_position": short_position,
                "long_position": long_position,
                "nominal_ratio": EXPOSURES[long_position][0]
                / EXPOSURES[short_position][0],
                "used_ratio": ratio,
                "sample_count": count,
            }
        )
    return times, records


def merge_radiance(
    positions: tuple[int, ...],
    signals: dict[int, np.ndarray],
    levels: dict[int, np.ndarray],
    effective_times: dict[int, float],
    frame_noise: dict[int, float],
    support: np.ndarray,
    exposure_power: float,
    drift_px_per_second: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[int, float]]:
    weighted = np.zeros_like(next(iter(signals.values())), dtype=np.float64)
    total = np.zeros(support.shape, dtype=np.float64)
    weights = []
    mean_weights: dict[int, float] = {}
    for position in positions:
        signal = np.maximum(signals[position], 0.0)
        level = levels[position]
        gray = core.luminance(signal)
        noise = max(frame_noise[position], 1.0)
        low_weight = core.smoothstep((gray - 5.0 * noise) / (20.0 * noise))
        maximum_level = np.max(level, axis=2)
        high_weight = 1.0 - core.smoothstep(
            (maximum_level - 0.50 * 65535.0) / (0.35 * 65535.0)
        )
        rejection_radius = int(
            math.ceil(
                3.0 + drift_px_per_second * effective_times[position]
            )
        )
        saturated = (maximum_level >= 0.85 * 65535.0).astype(np.uint8)
        if np.any(saturated):
            saturated = cv2.dilate(
                saturated,
                cv2.getStructuringElement(
                    cv2.MORPH_ELLIPSE,
                    (2 * rejection_radius + 1, 2 * rejection_radius + 1),
                ),
            )
        high_weight *= 1.0 - saturated.astype(np.float32)
        weight = (
            low_weight
            * high_weight
            * (effective_times[position] ** exposure_power)
            * support
        )
        radiance = signal / max(effective_times[position], 1e-9)
        weighted += radiance.astype(np.float64) * weight[..., None]
        total += weight
        weights.append(weight)
        mean_weights[position] = float(np.mean(weight[support > 0.99]))

    fallback = np.maximum(signals[3], 0.0) / effective_times[3]
    hdr = np.where(
        total[..., None] > 1e-8,
        weighted / np.maximum(total[..., None], 1e-8),
        fallback,
    ).astype(np.float32)
    hdr = np.maximum(hdr, 0.0) * support[..., None]
    dominant_index = np.argmax(np.stack(weights), axis=0)
    dominant = np.take(np.asarray(positions), dominant_index).astype(np.uint8)
    dominant[support < 0.02] = 0
    return hdr, total.astype(np.float32), dominant, mean_weights


def transfer_sharp_detail(
    base_hdr: np.ndarray,
    sharp_hdr: np.ndarray,
    base_weight: np.ndarray,
    sharp_weight: np.ndarray,
    support: np.ndarray,
) -> np.ndarray:
    base_y = core.luminance(base_hdr)
    sharp_y = core.luminance(sharp_hdr)
    positive = base_y[support > 0.99]
    epsilon = max(float(np.percentile(positive, 1.0)) * 0.05, 1e-6)
    log_base = np.log(base_y + epsilon)
    log_sharp = np.log(sharp_y + epsilon)
    base_high = log_base - cv2.GaussianBlur(log_base, (0, 0), 3.5)
    sharp_high = log_sharp - cv2.GaussianBlur(log_sharp, (0, 0), 3.5)
    replacement = np.clip(sharp_high - base_high, -0.30, 0.30)
    confidence = np.clip(
        sharp_weight / np.maximum(base_weight, 1e-8) / 0.55,
        0.0,
        1.0,
    )
    confidence = cv2.GaussianBlur(confidence.astype(np.float32), (0, 0), 2.0)
    final_y = np.exp(log_base + 0.85 * confidence * replacement) - epsilon
    final_y = np.maximum(final_y, 0.0)
    result = base_hdr * (
        final_y / np.maximum(base_y, epsilon)
    )[..., None]
    return np.maximum(result, 0.0).astype(np.float32) * support[..., None]


def tone_map(
    hdr: np.ndarray,
    support: np.ndarray,
    white_level: float,
    strength: float,
    saturation: float = 1.06,
) -> np.ndarray:
    scene = np.maximum(hdr / max(white_level, 1e-9), 0.0)
    scene_y = core.luminance(scene)
    mapped_y = np.log1p(strength * scene_y) / math.log1p(strength)
    mapped_y = np.clip(mapped_y, 0.0, 1.0)
    blurred = cv2.GaussianBlur(mapped_y, (0, 0), 1.15)
    mapped_y = np.clip(mapped_y + 0.15 * (mapped_y - blurred), 0.0, 1.0)
    mapped = scene * (mapped_y / np.maximum(scene_y, 1e-8))[..., None]
    gray = core.luminance(mapped)[..., None]
    mapped = gray + saturation * (mapped - gray)
    maximum = np.maximum(np.max(mapped, axis=2, keepdims=True), 1.0)
    mapped = mapped / maximum * support[..., None]
    return core.srgb_encode(mapped).astype(np.float32)


def balanced_local_tone_map(
    hdr: np.ndarray,
    support: np.ndarray,
    white_level: float,
    base_compression: float,
    detail_gain: float,
    saturation: float = 1.06,
) -> np.ndarray:
    """Compress broad illumination while preserving recorded lunar texture.

    An edge-aware guided filter is used for the broad log-luminance layer so
    neither black sky nor the eclipse transition creates a local-tone halo.
    This is a deterministic display transform: it neither synthesizes texture
    nor changes the scene-linear master.
    """

    scene = np.maximum(hdr / max(white_level, 1e-9), 0.0)
    scene_y = core.luminance(scene)
    disk = support > 0.99
    positive = scene_y[disk]
    epsilon = max(float(np.percentile(positive, 0.2)) * 0.10, 1e-8)
    log_y = np.log(scene_y + epsilon)

    # The lunar radius is about 403 px in the working crop.  A 58 px radius
    # separates broad illumination from crater/mare texture.  A 0.4-log-unit
    # regularization smooths surface contrast but preserves the much larger
    # log-luminance steps at the lunar limb and umbral transition.
    broad = cv2.ximgproc.guidedFilter(
        log_y.astype(np.float32),
        log_y.astype(np.float32),
        radius=58,
        eps=0.16,
        dDepth=-1,
    )
    detail = log_y - broad

    pivot = float(np.median(broad[disk]))
    compressed_log = (
        pivot
        + base_compression * (broad - pivot)
        + detail_gain * detail
    )
    # Keep essentially the full recorded disk range.  Wider percentile cuts
    # turn legitimate dark maria into flat black patches after base-layer
    # compression; these limits clip only a few extreme pixels.
    low, high = np.percentile(compressed_log[disk], (0.005, 99.995))
    normalized = np.clip(
        (compressed_log - low) / max(float(high - low), 1e-8), 0.0, 1.0
    )
    # A mild toe keeps the darkest umbral pixels visible without making the
    # sky or the antialiased limb gray.
    mapped_y = np.power(normalized, 0.92)
    mapped = scene * (mapped_y / np.maximum(scene_y, epsilon))[..., None]
    gray = core.luminance(mapped)[..., None]
    mapped = gray + saturation * (mapped - gray)
    maximum = np.maximum(np.max(mapped, axis=2, keepdims=True), 1.0)
    mapped = mapped / maximum * support[..., None]
    return core.srgb_encode(mapped).astype(np.float32)


def dominant_map(dominant: np.ndarray) -> np.ndarray:
    colors = {
        0: (0.0, 0.0, 0.0),
        3: (0.15, 0.85, 0.95),
        4: (0.95, 0.35, 0.20),
        1: (0.10, 0.85, 0.30),
        5: (0.20, 0.85, 0.25),
        6: (0.90, 0.25, 0.90),
        7: (0.95, 0.75, 0.15),
    }
    image = np.zeros((*dominant.shape, 3), dtype=np.float32)
    for position, color in colors.items():
        image[dominant == position] = color
    return image


def build_variant(
    name: str,
    signals: dict[int, np.ndarray],
    levels: dict[int, np.ndarray],
    frames: dict[tuple[str, int], core.Frame],
    drift_px_per_second: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, tuple[float, float, float], dict[str, object]]:
    frame_noise = {
        position: core.noise_luminance(
            frames[(CENTRAL_BRACKET, position)].noise
        )
        for position in MERGE_POSITIONS
    }
    transforms, alignment_records = estimate_cross_exposure_transforms(
        signals, levels, frame_noise
    )
    aligned_signals, aligned_levels = align_exposures(signals, levels, transforms)
    circle = detect_lunar_circle(aligned_signals[3])
    support = lunar_support(aligned_signals[3].shape[:2], *circle)
    effective_times, calibration_records = calibrate_times(
        aligned_signals, aligned_levels, frame_noise, support
    )
    base_hdr, base_weight, dominant, base_mean_weights = merge_radiance(
        MERGE_POSITIONS,
        aligned_signals,
        aligned_levels,
        effective_times,
        frame_noise,
        support,
        exposure_power=0.50,
        drift_px_per_second=drift_px_per_second,
    )
    sharp_hdr, sharp_weight, _, sharp_mean_weights = merge_radiance(
        SHARP_POSITIONS,
        aligned_signals,
        aligned_levels,
        effective_times,
        frame_noise,
        support,
        exposure_power=0.35,
        drift_px_per_second=drift_px_per_second,
    )
    hdr = transfer_sharp_detail(
        base_hdr, sharp_hdr, base_weight, sharp_weight, support
    )
    report = {
        "name": name,
        "cross_exposure_alignment": alignment_records,
        "cumulative_target_to_position3_transforms": {
            str(position): transforms[position].tolist()
            for position in transforms
        },
        "effective_exposure_seconds": {
            str(position): float(value)
            for position, value in effective_times.items()
        },
        "exposure_calibration": calibration_records,
        "base_mean_weights": {
            str(position): value for position, value in base_mean_weights.items()
        },
        "sharp_mean_weights": {
            str(position): value for position, value in sharp_mean_weights.items()
        },
    }
    return hdr, support, dominant, circle, report


def source_preview(signal: np.ndarray, support: np.ndarray) -> np.ndarray:
    gray = core.luminance(signal)
    white = max(float(np.percentile(gray[support > 0.99], 99.5)), 1.0)
    scene = np.maximum(signal / white, 0.0)
    scene_y = core.luminance(scene)
    mapped_y = np.log1p(80.0 * scene_y) / math.log1p(80.0)
    mapped = scene * (mapped_y / np.maximum(scene_y, 1e-8))[..., None]
    maximum = np.maximum(np.max(mapped, axis=2, keepdims=True), 1.0)
    return core.srgb_encode(mapped / maximum * support[..., None])


def save_quality_table(
    frames: dict[tuple[str, int], core.Frame],
    bracket_shifts: dict[str, np.ndarray],
    support: np.ndarray,
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for bracket, start in BRACKETS.items():
        for position in range(1, 8):
            frame = frames[(bracket, position)]
            signal = core.warp_translation(frame.signal, bracket_shifts[bracket])
            level = core.warp_translation(frame.level, bracket_shifts[bracket])
            score = core.sharpness_score(
                signal,
                level,
                core.noise_luminance(frame.noise),
                support,
            )
            rows.append(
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
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    parser.add_argument("--force-develop", action="store_true")
    args = parser.parse_args()

    DIAGNOSTICS_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    develop_raws(args.raw_dir, force=args.force_develop)
    frames = load_frames()
    bracket_shifts, bracket_records = estimate_bracket_shifts(frames)
    displacement = 0.5 * (
        np.linalg.norm(bracket_shifts["B113"])
        + np.linalg.norm(bracket_shifts["B115"])
    )
    drift_px_per_second = float(displacement / 30.0)
    central_signals, central_levels, median_signals, median_levels = (
        build_temporal_inputs(frames, bracket_shifts)
    )

    median_hdr, median_support, median_dominant, circle, median_report = (
        build_variant(
            "B113_B114_B115_temporal_median",
            median_signals,
            median_levels,
            frames,
            drift_px_per_second,
        )
    )
    single_hdr, single_support, _, single_circle, single_report = build_variant(
        "B114_single_bracket",
        central_signals,
        central_levels,
        frames,
        drift_px_per_second,
    )

    bounds = core.crop_bounds(*circle[:2], FINAL_SIZE, median_support.shape)
    disk_values = core.luminance(median_hdr)[median_support > 0.99]
    white_level = float(np.percentile(disk_values, 99.5))
    comparison_items: list[tuple[str, np.ndarray]] = []
    tone_variants = (
        (
            "natural",
            "global log curve",
            tone_map(median_hdr, median_support, white_level, 900.0),
        ),
        (
            "balanced",
            "local base 0.34, detail 1.10",
            balanced_local_tone_map(
                median_hdr,
                median_support,
                white_level,
                base_compression=0.34,
                detail_gain=1.10,
            ),
        ),
        (
            "shadow_detail",
            "local base 0.24, detail 1.16",
            balanced_local_tone_map(
                median_hdr,
                median_support,
                white_level,
                base_compression=0.24,
                detail_gain=1.16,
            ),
        ),
    )
    for label, description, rendered in tone_variants:
        cropped = core.crop_array(rendered, bounds)
        core.write_png16(
            OUTPUT_DIR
            / f"half_shadow_50pct_ingress_{label}_2026-08-28.png",
            cropped,
        )
        comparison_items.append(
            (f"{label} — {description}", cropped)
        )

    single_white = float(
        np.percentile(
            core.luminance(single_hdr)[single_support > 0.99], 99.5
        )
    )
    single_rendered = balanced_local_tone_map(
        single_hdr,
        single_support,
        single_white,
        base_compression=0.34,
        detail_gain=1.10,
    )
    single_bounds = core.crop_bounds(
        *single_circle[:2], FINAL_SIZE, single_support.shape
    )
    core.write_png16(
        OUTPUT_DIR
        / "half_shadow_50pct_ingress_single_bracket_2026-08-28.png",
        core.crop_array(single_rendered, single_bounds),
    )

    linear_master = core.crop_array(
        median_hdr / max(white_level, 1e-9), bounds
    ).astype(np.float32)
    cv2.imwrite(
        str(
            OUTPUT_DIR
            / "half_shadow_50pct_ingress_scene_linear_2026-08-28.tiff"
        ),
        linear_master,
        [cv2.IMWRITE_TIFF_COMPRESSION, 1],
    )
    core.make_contact_sheet(
        comparison_items,
        OUTPUT_DIR
        / "half_shadow_50pct_ingress_tone_comparison_2026-08-28.png",
        columns=3,
        tile_size=600,
    )

    source_items: list[tuple[str, np.ndarray]] = []
    for position in range(1, 8):
        preview = source_preview(
            core.crop_array(central_signals[position], bounds),
            core.crop_array(median_support, bounds),
        )
        number = BRACKETS[CENTRAL_BRACKET] + position - 1
        source_items.append(
            (
                f"IMG_{number}.CR2 — pos {position}, {EXPOSURES[position][1]}",
                preview,
            )
        )
    core.make_contact_sheet(
        source_items,
        OUTPUT_DIR
        / "half_shadow_50pct_ingress_source_contact_2026-08-28.png",
        columns=4,
        tile_size=420,
    )

    core.write_png16(
        DIAGNOSTICS_DIR / "dominant_exposure.png",
        core.crop_array(dominant_map(median_dominant), bounds),
    )
    quality_rows = save_quality_table(
        frames, bracket_shifts, median_support
    )
    report = {
        "method": "deterministic balanced 50-percent umbral HDR",
        "target_ingress_brt": TARGET_INGRESS_BRT,
        "other_50_percent_crossing_egress_brt": TARGET_EGRESS_BRT,
        "selected_bracket": CENTRAL_BRACKET,
        "selected_files": "IMG_4339.CR2-IMG_4345.CR2",
        "camera_clock_correction_hours": -5,
        "raw_crop_xywh": list(RAW_CROP),
        "final_crop_ltrb": list(bounds),
        "lunar_circle": {
            "center_x": circle[0],
            "center_y": circle[1],
            "radius": circle[2],
        },
        "single_bracket_circle": {
            "center_x": single_circle[0],
            "center_y": single_circle[1],
            "radius": single_circle[2],
        },
        "bracket_shifts_target_vs_B114": {
            bracket: [float(value) for value in shift]
            for bracket, shift in bracket_shifts.items()
        },
        "measured_drift_px_per_second": drift_px_per_second,
        "same_exposure_alignment": bracket_records,
        "median_three_brackets": median_report,
        "single_bracket": single_report,
        "white_level_linear_radiance": white_level,
        "display_transforms": {
            "natural": {"method": "global_log", "strength": 900.0},
            "balanced": {
                "method": "guided_filter_multiscale_log_luminance",
                "guided_filter_radius_px": 58,
                "guided_filter_regularization": 0.16,
                "base_compression": 0.34,
                "detail_gain": 1.10,
            },
            "shadow_detail": {
                "method": "guided_filter_multiscale_log_luminance",
                "guided_filter_radius_px": 58,
                "guided_filter_regularization": 0.16,
                "base_compression": 0.24,
                "detail_gain": 1.16,
            },
        },
        "quality_metrics": quality_rows,
    }
    (DIAGNOSTICS_DIR / "processing_report.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )

    print(
        f"50% ingress disk: center=({circle[0]:.2f}, {circle[1]:.2f}), "
        f"radius={circle[2]:.2f}px"
    )
    print(f"Measured drift: {drift_px_per_second:.3f}px/s")
    print(f"Scene-referred white level: {white_level:.3f}")
    print(f"Outputs written to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
