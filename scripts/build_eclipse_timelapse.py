#!/usr/bin/env python3
"""Build a stabilized, single-exposure lunar-eclipse time lapse.

One recorded CR2 exposure is used for each of the 367 verified seven-file
brackets.  Exposure changes are fixed in advance from RAW clipping/SNR audits;
no HDR merge, generative image synthesis, or interpolated image frame is used.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

import cv2
import numpy as np

import build_maximum_hdr as core


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RAW_DIR = Path("/media/gmautner/3239-6131/DCIM/100CANON")
WORK_DIR = PROJECT_ROOT / "work" / "eclipse_timelapse"
LINEAR_DIR = WORK_DIR / "linear"
FRAME_DIR = WORK_DIR / "frames"
DIAGNOSTICS_DIR = WORK_DIR / "diagnostics"
OUTPUT_DIR = PROJECT_ROOT / "output"

FIRST_BRACKET = 1
LAST_BRACKET = 367
FIRST_FILE = 3548
BRACKET_SIZE = 7
RAW_DEVELOP_SIZE = 1280
OUTPUT_SIZE = 1152
VIDEO_FPS = 24
REAL_SECONDS_PER_VIDEO_SECOND = 360.0
CAMERA_TO_BRT = timedelta(hours=-5)

FIXED_WB = core.FIXED_WB
EXPOSURES = core.EXPOSURES

# Longest audited exposure that keeps essentially all illuminated-detail
# pixels below RAW clipping.  The reverse schedule is intentionally symmetric
# around maximum apart from the observed cadence of the actual brackets.
EXPOSURE_SCHEDULE = (
    (1, 144, 3),    # 1/640 s
    (145, 199, 4),  # 1/125 s
    (200, 259, 1),  # 1/25 s
    (260, 316, 4),  # 1/125 s
    (317, 367, 3),  # 1/640 s
)

# LibRaw exposes a 5496 x 3670 developed raster for this camera while the
# embedded camera preview contains the 5472 x 3648 active image.
RAW_SIZE = (5496, 3670)
PREVIEW_TO_RAW_OFFSET = np.array((12.0, 11.0), dtype=np.float64)


def selected_position(bracket: int) -> int:
    for first, last, position in EXPOSURE_SCHEDULE:
        if first <= bracket <= last:
            return position
    raise ValueError(f"Bracket outside verified series: {bracket}")


def source_number(bracket: int, position: int) -> int:
    return FIRST_FILE + BRACKET_SIZE * (bracket - 1) + position - 1


def source_records(raw_dir: Path) -> list[dict[str, object]]:
    records: list[dict[str, object]] = []
    for bracket in range(FIRST_BRACKET, LAST_BRACKET + 1):
        position = selected_position(bracket)
        number = source_number(bracket, position)
        path = raw_dir / f"IMG_{number}.CR2"
        if not path.exists():
            raise FileNotFoundError(path)
        records.append(
            {
                "bracket": bracket,
                "position": position,
                "file_number": number,
                "source_file": str(path),
                "exposure_seconds": EXPOSURES[position][0],
                "exposure_label": EXPOSURES[position][1],
            }
        )
    return records


def exif_metadata(records: list[dict[str, object]]) -> dict[str, dict[str, object]]:
    command = [
        "exiftool",
        "-j",
        "-n",
        "-PreviewImageStart",
        "-PreviewImageLength",
        "-DateTimeOriginal",
        "-SubSecTimeOriginal",
        *(str(record["source_file"]) for record in records),
    ]
    result = subprocess.run(
        command, check=True, stdout=subprocess.PIPE, text=True
    )
    items = json.loads(result.stdout)
    return {str(Path(item["SourceFile"]).resolve()): item for item in items}


def parse_capture_time(item: dict[str, object]) -> datetime:
    base = datetime.strptime(str(item["DateTimeOriginal"]), "%Y:%m:%d %H:%M:%S")
    subsecond = str(item.get("SubSecTimeOriginal", "0"))
    digits = "".join(character for character in subsecond if character.isdigit())
    fraction = int((digits + "000000")[:6]) if digits else 0
    return base.replace(microsecond=fraction)


def read_embedded_preview(path: Path, item: dict[str, object]) -> np.ndarray:
    offset = int(item["PreviewImageStart"])
    length = int(item["PreviewImageLength"])
    with path.open("rb") as handle:
        handle.seek(offset)
        encoded = handle.read(length)
    preview = cv2.imdecode(np.frombuffer(encoded, dtype=np.uint8), cv2.IMREAD_COLOR)
    if preview is None:
        raise RuntimeError(f"Could not decode embedded preview from {path}")
    return preview


def circle_edge_score(
    gradient: np.ndarray, circle: np.ndarray, origin: tuple[int, int]
) -> float:
    center_x = float(circle[0]) + origin[0]
    center_y = float(circle[1]) + origin[1]
    radius = float(circle[2])
    angles = np.linspace(0.0, 2.0 * math.pi, 360, endpoint=False)
    radii = radius + np.arange(-3.0, 4.0, dtype=np.float32)[:, None]
    sample_x = center_x + radii * np.cos(angles)[None, :]
    sample_y = center_y + radii * np.sin(angles)[None, :]
    sampled = cv2.remap(
        gradient,
        sample_x.astype(np.float32),
        sample_y.astype(np.float32),
        cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=0,
    )
    radial_maximum = np.max(sampled, axis=0)
    return float(np.mean(np.sort(radial_maximum)[-180:]))


def weighted_circle_fit(
    points_x: np.ndarray, points_y: np.ndarray, weights: np.ndarray
) -> tuple[float, float, float]:
    matrix = np.column_stack(
        (2.0 * points_x, 2.0 * points_y, np.ones_like(points_x))
    )
    target = points_x * points_x + points_y * points_y
    root_weight = np.sqrt(np.maximum(weights, 1e-8))
    solution, *_ = np.linalg.lstsq(
        matrix * root_weight[:, None], target * root_weight, rcond=None
    )
    center_x, center_y, constant = solution
    radius_squared = constant + center_x * center_x + center_y * center_y
    return float(center_x), float(center_y), math.sqrt(max(float(radius_squared), 1.0))


def refine_circle_from_gradient(
    view: np.ndarray, initial: tuple[float, float, float]
) -> tuple[float, float, float]:
    center_x, center_y, radius = initial
    blurred = cv2.GaussianBlur(view, (0, 0), 1.2)
    gradient_x = cv2.Sobel(blurred, cv2.CV_32F, 1, 0, ksize=3)
    gradient_y = cv2.Sobel(blurred, cv2.CV_32F, 0, 1, ksize=3)
    gradient = cv2.magnitude(gradient_x, gradient_y)
    angles = np.linspace(0.0, 2.0 * math.pi, 1080, endpoint=False)
    radial_offsets = np.arange(-9.0, 10.0, dtype=np.float32)
    radii = radius + radial_offsets[:, None]
    sample_x = center_x + radii * np.cos(angles)[None, :]
    sample_y = center_y + radii * np.sin(angles)[None, :]
    sampled = cv2.remap(
        gradient,
        sample_x.astype(np.float32),
        sample_y.astype(np.float32),
        cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=0,
    )
    best_indices = np.argmax(sampled, axis=0)
    strengths = sampled[best_indices, np.arange(sampled.shape[1])]
    best_radii = radius + radial_offsets[best_indices]
    points_x = center_x + best_radii * np.cos(angles)
    points_y = center_y + best_radii * np.sin(angles)
    keep = strengths >= np.percentile(strengths, 45.0)
    points_x = points_x[keep]
    points_y = points_y[keep]
    strengths = strengths[keep]
    fitted = (center_x, center_y, radius)
    for _ in range(4):
        fitted = weighted_circle_fit(points_x, points_y, strengths)
        distances = np.hypot(points_x - fitted[0], points_y - fitted[1])
        residual = np.abs(distances - fitted[2])
        cutoff = max(1.5, float(np.percentile(residual, 70.0)))
        valid = residual <= cutoff
        points_x = points_x[valid]
        points_y = points_y[valid]
        strengths = strengths[valid]
    if (
        math.hypot(fitted[0] - center_x, fitted[1] - center_y) > 7.0
        or abs(fitted[2] - radius) > 7.0
    ):
        return initial
    return fitted


def find_preview_circle(
    preview: np.ndarray,
    prediction: np.ndarray | None,
) -> tuple[float, float, float, float]:
    half = cv2.resize(preview, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(half, cv2.COLOR_BGR2GRAY)
    height, width = gray.shape
    if prediction is None:
        left, top, right, bottom = 0, 0, width, height
    else:
        half_prediction = prediction * 0.5
        margin = 500
        left = max(0, int(round(half_prediction[0])) - margin)
        top = max(0, int(round(half_prediction[1])) - margin)
        right = min(width, int(round(half_prediction[0])) + margin)
        bottom = min(height, int(round(half_prediction[1])) + margin)
    roi = gray[top:bottom, left:right]
    high = max(float(np.percentile(roi, 99.9)), 8.0)
    normalized = np.uint8(np.clip(roi.astype(np.float32) / high, 0.0, 1.0) * 255)
    normalized = cv2.GaussianBlur(normalized, (0, 0), 1.4)
    gradient_x = cv2.Sobel(normalized, cv2.CV_32F, 1, 0, ksize=3)
    gradient_y = cv2.Sobel(normalized, cv2.CV_32F, 0, 1, ksize=3)
    gradient = cv2.magnitude(gradient_x, gradient_y)

    candidates = None
    for threshold in (25, 21, 18):
        candidates = cv2.HoughCircles(
            normalized,
            cv2.HOUGH_GRADIENT,
            dp=1.2,
            minDist=120,
            param1=65,
            param2=threshold,
            minRadius=193,
            maxRadius=207,
        )
        if candidates is not None:
            break
    if candidates is None and prediction is not None:
        return find_preview_circle(preview, None)
    if candidates is None:
        raise RuntimeError("Could not locate lunar disk in embedded preview")

    scored: list[tuple[float, np.ndarray, float]] = []
    for candidate in candidates[0]:
        edge_score = circle_edge_score(gradient, candidate, (0, 0))
        full_center = 2.0 * np.array(
            (candidate[0] + left, candidate[1] + top), dtype=np.float64
        )
        distance_penalty = 0.0
        if prediction is not None:
            distance_penalty = 0.004 * float(
                np.linalg.norm(full_center - prediction)
            )
        score = edge_score - distance_penalty - 0.1 * abs(float(candidate[2]) - 200.0)
        scored.append((score, candidate, edge_score))
    _, selected, edge_score = max(scored, key=lambda item: item[0])
    # A manual camera recenter can move the Moon outside the local search ROI.
    # A weak local circle is then more dangerous than no circle at all, so
    # reacquire globally instead of accepting a convenient sky/noise arc.
    if prediction is not None and edge_score < 120.0:
        return find_preview_circle(preview, None)
    initial_half = (
        float(selected[0] + left),
        float(selected[1] + top),
        float(selected[2]),
    )
    refined_half = refine_circle_from_gradient(gray.astype(np.float32), initial_half)
    if prediction is not None and not (193.0 <= refined_half[2] <= 207.0):
        return find_preview_circle(preview, None)
    return (
        2.0 * refined_half[0],
        2.0 * refined_half[1],
        2.0 * refined_half[2],
        edge_score,
    )


def locate_sources(
    records: list[dict[str, object]], force: bool = False
) -> list[dict[str, object]]:
    cache_path = DIAGNOSTICS_DIR / "source_locations.json"
    if cache_path.exists() and not force:
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
        expected = [record["source_file"] for record in records]
        if [record["source_file"] for record in cached] == expected:
            return cached

    metadata = exif_metadata(records)
    located: list[dict[str, object]] = []
    centers: list[np.ndarray] = []
    for index, source_record in enumerate(records):
        record = dict(source_record)
        source_path = Path(str(record["source_file"])).resolve()
        item = metadata[str(source_path)]
        camera_time = parse_capture_time(item)
        brt_time = camera_time + CAMERA_TO_BRT

        prediction = None
        if centers:
            prediction = centers[-1].copy()
            if len(centers) >= 3:
                recent_velocity = np.median(
                    np.diff(np.stack(centers[-3:]), axis=0), axis=0
                )
                prediction += np.clip(recent_velocity, -80.0, 80.0)
        preview = read_embedded_preview(source_path, item)
        center_x, center_y, radius, edge_score = find_preview_circle(
            preview, prediction
        )
        center = np.array((center_x, center_y), dtype=np.float64)
        centers.append(center)
        raw_center = center + PREVIEW_TO_RAW_OFFSET
        crop_left = int(round(raw_center[0] - RAW_DEVELOP_SIZE / 2))
        crop_top = int(round(raw_center[1] - RAW_DEVELOP_SIZE / 2))
        crop_left = min(max(crop_left, 0), RAW_SIZE[0] - RAW_DEVELOP_SIZE)
        crop_top = min(max(crop_top, 0), RAW_SIZE[1] - RAW_DEVELOP_SIZE)
        record.update(
            {
                "camera_time": camera_time.isoformat(timespec="milliseconds"),
                "brt_time": brt_time.isoformat(timespec="milliseconds"),
                "preview_center_x": center_x,
                "preview_center_y": center_y,
                "preview_radius": radius,
                "preview_edge_score": edge_score,
                "raw_center_x": float(raw_center[0]),
                "raw_center_y": float(raw_center[1]),
                "raw_crop_left": crop_left,
                "raw_crop_top": crop_top,
            }
        )
        located.append(record)
        if (index + 1) % 25 == 0 or index == 0 or index + 1 == len(records):
            print(f"Located {index + 1}/{len(records)} source moons", flush=True)

    cache_path.write_text(
        json.dumps(located, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return located


def linear_path(record: dict[str, object]) -> Path:
    return LINEAR_DIR / (
        f"B{int(record['bracket']):03d}_pos{int(record['position'])}_"
        f"IMG_{int(record['file_number'])}.tiff"
    )


def frame_path(record: dict[str, object]) -> Path:
    return FRAME_DIR / f"frame_{int(record['bracket']):04d}.png"


def develop_sources(records: list[dict[str, object]], force: bool = False) -> None:
    LINEAR_DIR.mkdir(parents=True, exist_ok=True)
    for index, record in enumerate(records):
        target = linear_path(record)
        if target.exists() and not force:
            continue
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
            str(int(record["raw_crop_left"])),
            str(int(record["raw_crop_top"])),
            str(RAW_DEVELOP_SIZE),
            str(RAW_DEVELOP_SIZE),
            "-Z",
            str(target),
            str(record["source_file"]),
        ]
        subprocess.run(
            command,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if (index + 1) % 25 == 0 or index == 0 or index + 1 == len(records):
            print(f"Developed through bracket {index + 1}/{len(records)}", flush=True)


def lunar_support(
    shape: tuple[int, int], center_x: float, center_y: float, radius: float
) -> np.ndarray:
    yy, xx = np.indices(shape, dtype=np.float32)
    distance = np.hypot(xx - center_x, yy - center_y)
    inner = radius + 1.0
    outer = radius + 4.0
    transition = np.clip((distance - inner) / (outer - inner), 0.0, 1.0)
    return (1.0 - transition * transition * (3.0 - 2.0 * transition)).astype(
        np.float32
    )


def tone_lit_surface(
    signal: np.ndarray,
    support: np.ndarray,
    center_x: float,
    center_y: float,
    radius: float,
) -> tuple[np.ndarray, float, float]:
    luminance = core.luminance(signal)
    yy, xx = np.indices(luminance.shape, dtype=np.float32)
    disk = np.hypot(xx - center_x, yy - center_y) < radius - 5.0
    white_level = max(float(np.percentile(luminance[disk], 99.5)), 1.0)
    scene = np.maximum(signal / white_level, 0.0)
    scene_y = core.luminance(scene)

    # Only the directly/penumbrally illuminated surface is a rendering goal.
    # The toe deliberately leaves the deep umbra black instead of attempting
    # any shadow recovery.
    toe = 0.012
    positive = np.maximum((scene_y - toe) / (1.0 - toe), 0.0)
    shoulder_white = 1.40
    shoulder_scale = shoulder_white / (1.0 + shoulder_white)
    mapped_y = (positive / (1.0 + positive)) / shoulder_scale
    mapped_y = np.clip(mapped_y, 0.0, 1.0)
    blurred = cv2.GaussianBlur(mapped_y, (0, 0), 1.0)
    mapped_y = np.clip(mapped_y + 0.12 * (mapped_y - blurred), 0.0, 1.0)

    mapped = scene * (mapped_y / np.maximum(scene_y, 1e-8))[..., None]
    gray = core.luminance(mapped)[..., None]
    mapped = gray + 0.98 * (mapped - gray)
    maximum = np.maximum(np.max(mapped, axis=2, keepdims=True), 1.0)
    mapped = mapped / maximum
    mapped *= support[..., None]
    rendered = core.srgb_encode(mapped).astype(np.float32)

    maximum_level = np.max(signal, axis=2)
    clipping_fraction = float(np.mean(maximum_level[disk] >= 0.98 * 65535.0))
    return rendered, white_level, clipping_fraction


def render_frames(
    records: list[dict[str, object]], force: bool = False
) -> list[dict[str, object]]:
    FRAME_DIR.mkdir(parents=True, exist_ok=True)
    metrics: list[dict[str, object]] = []
    crop_margin = (RAW_DEVELOP_SIZE - OUTPUT_SIZE) // 2
    for index, record in enumerate(records):
        target = frame_path(record)
        linear = cv2.imread(str(linear_path(record)), cv2.IMREAD_UNCHANGED)
        if linear is None or linear.dtype != np.uint16:
            raise RuntimeError(f"Unreadable linear TIFF: {linear_path(record)}")
        level = linear.astype(np.float32)
        background, noise = core.estimate_background(level)
        signal = np.maximum(level - background.reshape(1, 1, 3), 0.0)
        initial_center_x = float(record["raw_center_x"]) - int(
            record["raw_crop_left"]
        )
        initial_center_y = float(record["raw_center_y"]) - int(
            record["raw_crop_top"]
        )
        initial_radius = float(record["preview_radius"])

        gray = core.luminance(signal)
        scale = max(float(np.percentile(gray, 99.8)), 1.0)
        view = np.log1p(gray * (80.0 / scale)) / math.log(81.0)
        center_x, center_y, radius = refine_circle_from_gradient(
            view.astype(np.float32),
            (initial_center_x, initial_center_y, initial_radius),
        )
        support = lunar_support(gray.shape, center_x, center_y, radius)
        rendered, white_level, clipping_fraction = tone_lit_surface(
            signal, support, center_x, center_y, radius
        )

        translation = np.array(
            [
                [1.0, 0.0, RAW_DEVELOP_SIZE / 2 - center_x],
                [0.0, 1.0, RAW_DEVELOP_SIZE / 2 - center_y],
            ],
            dtype=np.float32,
        )
        stabilized = cv2.warpAffine(
            rendered,
            translation,
            (RAW_DEVELOP_SIZE, RAW_DEVELOP_SIZE),
            flags=cv2.INTER_LANCZOS4,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=0,
        )
        final = stabilized[
            crop_margin : crop_margin + OUTPUT_SIZE,
            crop_margin : crop_margin + OUTPUT_SIZE,
        ]
        if force or not target.exists():
            core.write_png16(target, final)

        metric = dict(record)
        metric.update(
            {
                "refined_center_x_in_raw_crop": center_x,
                "refined_center_y_in_raw_crop": center_y,
                "refined_radius": radius,
                "background_bgr": [float(value) for value in background],
                "noise_bgr": [float(value) for value in noise],
                "white_level_linear": white_level,
                "disk_clipping_fraction": clipping_fraction,
            }
        )
        metrics.append(metric)
        if (index + 1) % 25 == 0 or index == 0 or index + 1 == len(records):
            print(f"Rendered {index + 1}/{len(records)} frames", flush=True)
    return metrics


def make_contact_sheet(records: list[dict[str, object]]) -> Path:
    selected_brackets = (
        1,
        40,
        73,
        101,
        114,
        128,
        143,
        161,
        172,
        186,
        200,
        210,
        232,
        255,
        262,
        277,
        290,
        301,
        317,
        335,
        348,
        362,
        367,
    )
    items: list[tuple[str, np.ndarray]] = []
    by_bracket = {int(record["bracket"]): record for record in records}
    for bracket in selected_brackets:
        record = by_bracket[bracket]
        image = cv2.imread(str(frame_path(record)), cv2.IMREAD_UNCHANGED)
        if image is None:
            raise RuntimeError(frame_path(record))
        items.append(
            (
                f"B{bracket:03d}  {record['brt_time'][11:16]}  "
                f"{record['exposure_label']}",
                image.astype(np.float32) / 65535.0,
            )
        )
    target = OUTPUT_DIR / "eclipse_lit_timelapse_contact_2026-08-27_28.png"
    core.make_contact_sheet(items, target, columns=5, tile_size=300)
    return target


def write_metrics(records: list[dict[str, object]]) -> None:
    csv_path = DIAGNOSTICS_DIR / "frame_metrics.csv"
    fieldnames = [
        "bracket",
        "position",
        "file_number",
        "exposure_label",
        "camera_time",
        "brt_time",
        "preview_center_x",
        "preview_center_y",
        "preview_radius",
        "refined_center_x_in_raw_crop",
        "refined_center_y_in_raw_crop",
        "refined_radius",
        "white_level_linear",
        "disk_clipping_fraction",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)
    (DIAGNOSTICS_DIR / "processing_report.json").write_text(
        json.dumps(
            {
                "method": "deterministic single-exposure illuminated-surface timelapse",
                "camera_clock_correction_hours": -5,
                "verified_brackets": [FIRST_BRACKET, LAST_BRACKET],
                "verified_series_file_range": [
                    FIRST_FILE,
                    FIRST_FILE + BRACKET_SIZE * LAST_BRACKET - 1,
                ],
                "selected_source_file_range": [
                    int(records[0]["file_number"]),
                    int(records[-1]["file_number"]),
                ],
                "exposure_schedule": [
                    {
                        "first_bracket": first,
                        "last_bracket": last,
                        "position": position,
                        "exposure": EXPOSURES[position][1],
                    }
                    for first, last, position in EXPOSURE_SCHEDULE
                ],
                "output_size": [OUTPUT_SIZE, OUTPUT_SIZE],
                "video_fps": VIDEO_FPS,
                "real_seconds_per_video_second": REAL_SECONDS_PER_VIDEO_SECOND,
                "raw_white_balance": list(FIXED_WB),
                "tone_map": {
                    "per_frame_lit_white_percentile": 99.5,
                    "black_toe": 0.012,
                    "reinhard_shoulder_white": 1.40,
                    "luminance_unsharp_amount": 0.12,
                    "saturation": 0.98,
                },
                "frames": records,
            },
            indent=2,
            allow_nan=False,
        )
        + "\n",
        encoding="utf-8",
    )


def encode_video(records: list[dict[str, object]]) -> Path:
    concat_path = DIAGNOSTICS_DIR / "frames.ffconcat"
    lines = ["ffconcat version 1.0"]
    for index, record in enumerate(records):
        path = frame_path(record).resolve()
        if index + 1 < len(records):
            current = datetime.fromisoformat(str(record["brt_time"]))
            following = datetime.fromisoformat(str(records[index + 1]["brt_time"]))
            real_duration = (following - current).total_seconds()
        else:
            real_duration = 30.0
        video_duration = max(real_duration / REAL_SECONDS_PER_VIDEO_SECOND, 1 / VIDEO_FPS)
        escaped = str(path).replace("'", "'\\''")
        lines.append(f"file '{escaped}'")
        lines.append(f"duration {video_duration:.9f}")
    final_path = frame_path(records[-1]).resolve()
    lines.append(f"file '{str(final_path).replace(chr(39), chr(39) + chr(92) + chr(39) + chr(39))}'")
    concat_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    output = OUTPUT_DIR / "eclipse_lit_timelapse_2026-08-27_28.mp4"
    command = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "warning",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_path),
        "-fps_mode",
        "cfr",
        "-r",
        str(VIDEO_FPS),
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-crf",
        "14",
        "-pix_fmt",
        "yuv420p",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
        "-movflags",
        "+faststart",
        "-metadata",
        "title=2026-08-27/28 partial lunar eclipse — illuminated surface",
        "-metadata",
        "comment=One recorded exposure per verified bracket; no HDR or generated frames",
        str(output),
    ]
    subprocess.run(command, check=True)
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    parser.add_argument("--force-locate", action="store_true")
    parser.add_argument("--force-develop", action="store_true")
    parser.add_argument("--force-render", action="store_true")
    parser.add_argument("--locate-only", action="store_true")
    args = parser.parse_args()

    DIAGNOSTICS_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    records = source_records(args.raw_dir)
    records = locate_sources(records, force=args.force_locate)
    if args.locate_only:
        print(f"Location audit written to {DIAGNOSTICS_DIR}")
        return
    develop_sources(records, force=args.force_develop)
    metrics = render_frames(records, force=args.force_render)
    write_metrics(metrics)
    contact = make_contact_sheet(metrics)
    video = encode_video(metrics)
    print(f"Contact sheet: {contact}")
    print(f"Video: {video}")


if __name__ == "__main__":
    main()
