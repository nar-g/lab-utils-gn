from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any, cast

import numpy as np
from PIL import Image, ImageDraw
import tifffile

try:
    import nd2
except ImportError:  # pragma: no cover - optional dependency
    nd2 = None


SUPPORTED_EXTENSIONS = {".tif", ".tiff", ".nd2", ".ps", ".eps"}
DEFAULT_CONFIG_FILENAMES = ("microscopy_publish.json", "publish_config.json")


def default_config() -> dict[str, Any]:
    return {
        "output_dir": None,
        "target_width_cm": 8.0,
        "target_height_cm": None,
        "bar_length_um": None,
        "bar_lengths": {},
        "bar_color": "white",
        "bar_thickness_ratio": 0.015,
        "margin_ratio": 0.04,
        "fallback_pixel_size_um": None,
        "recursive": False,
    }


def config_template() -> str:
    return json.dumps(
        {
            "input_dir": "example_images",
            "output_dir": "example_output",
            "target_width_cm": 8.0,
            "target_height_cm": None,
            "bar_length_um": 8.0,
            "bar_lengths": {
                "pre6-z7.tif": 10.0,
                "pre2-z7-insetRGB-2.tif": 5.0,
            },
            "bar_color": "white",
            "bar_thickness_ratio": 0.015,
            "margin_ratio": 0.04,
            "fallback_pixel_size_um": None,
            "recursive": False,
        },
        indent=2,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Format microscopy images for publication by standardizing physical size and adding a scale bar."
    )
    parser.add_argument("input_dir", type=Path, help="Folder containing source images.")
    parser.add_argument(
        "output_dir",
        type=Path,
        nargs="?",
        default=None,
        help="Optional folder where processed TIFFs will be written.",
    )
    parser.add_argument(
        "--output-dir",
        dest="output_dir_flag",
        type=Path,
        default=None,
        help="Explicit output folder that overrides the positional value and config file.",
    )
    parser.add_argument(
        "--target-width-cm",
        type=float,
        default=None,
        help="Target printed width in centimeters used to set output DPI.",
    )
    parser.add_argument(
        "--target-height-cm",
        type=float,
        default=None,
        help="Optional target printed height in centimeters used to set output DPI.",
    )
    parser.add_argument(
        "--bar-length-um",
        type=float,
        default=None,
        help="Default scale bar length in micrometers for all images.",
    )
    parser.add_argument(
        "--bar-lengths-json",
        type=Path,
        default=None,
        help="Optional JSON file mapping image names to scale bar lengths in micrometers.",
    )
    parser.add_argument(
        "--bar-color",
        choices={"white", "black"},
        default=None,
        help="Scale bar color.",
    )
    parser.add_argument(
        "--bar-thickness-ratio",
        type=float,
        default=None,
        help="Scale bar thickness as a fraction of image height.",
    )
    parser.add_argument(
        "--margin-ratio",
        type=float,
        default=None,
        help="Margin from the image border as a fraction of image height.",
    )
    parser.add_argument(
        "--fallback-pixel-size-um",
        type=float,
        default=None,
        help="Pixel size in micrometers used when metadata does not contain a conversion.",
    )
    parser.add_argument(
        "--recursive",
        action="store_true",
        default=None,
        help="Process images recursively below the input directory.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Optional JSON config file with the same parameters as the CLI flags.",
    )
    parser.add_argument(
        "--print-config-template",
        action="store_true",
        help="Print a starter JSON config and exit.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Resolve settings and list planned outputs without writing files.",
    )
    return parser.parse_args()


def load_bar_lengths(path: Path | None) -> dict[str, float]:
    if path is None:
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("--bar-lengths-json must contain a JSON object mapping names to lengths.")
    parsed: dict[str, float] = {}
    for key, value in data.items():
        parsed[str(key)] = float(value)
    return parsed


def load_config_file(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Config file must contain a JSON object: {path}")
    return data


def find_config_file(input_dir: Path, explicit_config: Path | None) -> Path | None:
    if explicit_config is not None:
        return explicit_config
    for name in DEFAULT_CONFIG_FILENAMES:
        candidate = input_dir / name
        if candidate.is_file():
            return candidate
    return None


def resolve_settings(args: argparse.Namespace) -> dict[str, Any]:
    resolved = default_config()
    config_path = find_config_file(args.input_dir, args.config)
    config_dir = config_path.parent if config_path is not None else args.input_dir
    config_data: dict[str, Any] = {}
    if config_path is not None:
        config_data = load_config_file(config_path)
        resolved.update(config_data)

    cli_overrides = {
        "output_dir": args.output_dir_flag or args.output_dir,
        "target_width_cm": args.target_width_cm,
        "target_height_cm": args.target_height_cm,
        "bar_length_um": args.bar_length_um,
        "bar_lengths": load_bar_lengths(args.bar_lengths_json),
        "bar_color": args.bar_color,
        "bar_thickness_ratio": args.bar_thickness_ratio,
        "margin_ratio": args.margin_ratio,
        "fallback_pixel_size_um": args.fallback_pixel_size_um,
        "recursive": args.recursive,
    }

    if "bar_lengths" in config_data and isinstance(config_data["bar_lengths"], dict):
        resolved["bar_lengths"] = {str(k): float(v) for k, v in config_data["bar_lengths"].items()}

    for key, value in cli_overrides.items():
        if key == "bar_lengths":
            if value:
                resolved[key] = value
            continue
        if value is not None:
            resolved[key] = value

    cli_output_dir = args.output_dir_flag or args.output_dir
    output_dir = cli_output_dir if cli_output_dir is not None else resolved.get("output_dir")
    if output_dir is not None:
        output_path = Path(output_dir)
        if not output_path.is_absolute():
            if cli_output_dir is not None:
                output_path = output_path.resolve()
            elif config_path is not None:
                output_path = (config_dir / output_path).resolve()
            else:
                output_path = (args.input_dir / output_path).resolve()
        resolved["output_dir"] = output_path

    if resolved.get("output_dir") is None:
        resolved["output_dir"] = (args.input_dir / "example_output").resolve()

    return resolved


def iter_input_files(input_dir: Path, recursive: bool) -> list[Path]:
    iterator = input_dir.rglob("*") if recursive else input_dir.iterdir()
    return sorted(path for path in iterator if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS)


def resolution_to_float(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, tuple) and len(value) == 2:
        numerator, denominator = value
        return float(numerator) / float(denominator)
    try:
        return float(cast(Any, value))
    except (TypeError, ValueError):
        return None


def unit_to_um_factor(unit: str | None) -> float | None:
    if not unit:
        return None
    normalized = unit.strip().lower()
    if normalized in {"um", "micron", "micrometer", "micrometre", "microns"}:
        return 1.0
    if normalized in {"nm", "nanometer", "nanometre", "nanometers", "nanometres"}:
        return 0.001
    if normalized in {"mm", "millimeter", "millimetre", "millimeters", "millimetres"}:
        return 1000.0
    if normalized in {"cm", "centimeter", "centimetre", "centimeters", "centimetres"}:
        return 10000.0
    if normalized in {"m", "meter", "metre", "meters", "metres"}:
        return 1_000_000.0
    return None


def infer_pixel_size_um_from_tiff(tiff_file: tifffile.TiffFile) -> float | None:
    ome_metadata = getattr(tiff_file, "ome_metadata", None)
    if isinstance(ome_metadata, str) and ome_metadata:
        match = re.search(r'PhysicalSizeX="([0-9eE.+-]+)"[^>]*PhysicalSizeXUnit="([^"]+)"', ome_metadata)
        if match:
            value = float(match.group(1))
            factor = unit_to_um_factor(match.group(2))
            if factor is not None:
                return value * factor

    imagej_metadata = getattr(tiff_file, "imagej_metadata", None)
    page: Any = tiff_file.pages[0]
    tags: Any = page.tags
    x_resolution_tag = tags.get("XResolution") if tags is not None else None
    resolution_unit_tag = tags.get("ResolutionUnit") if tags is not None else None
    x_resolution = resolution_to_float(getattr(x_resolution_tag, "value", None))
    resolution_unit = getattr(resolution_unit_tag, "value", None)

    if imagej_metadata is not None:
        unit = None
        if isinstance(imagej_metadata, dict):
            unit = imagej_metadata.get("unit")
        unit_factor = unit_to_um_factor(str(unit) if unit is not None else None)
        if x_resolution is not None and unit_factor is not None:
            return 1.0 / x_resolution * unit_factor

    if x_resolution is None:
        return None
    if resolution_unit == 2:
        return 25400.0 / x_resolution
    if resolution_unit == 3:
        return 10000.0 / x_resolution
    return None


def infer_pixel_size_um_from_nd2(path: Path) -> float | None:
    if nd2 is None:
        return None
    try:
        with nd2.ND2File(path) as reader:
            voxel_size = reader.voxel_size()
    except Exception:
        return None
    for attribute in ("x", "X"):
        value = getattr(voxel_size, attribute, None)
        if value is not None:
            return float(value)
    try:
        return float(voxel_size[0])
    except Exception:
        return None


def infer_pixel_size_um_from_pillow(image: Image.Image) -> float | None:
    dpi = image.info.get("dpi")
    if dpi and len(dpi) >= 1 and dpi[0]:
        return 25400.0 / float(dpi[0])
    return None


def percentile_scale(array: np.ndarray, lower: float = 0.5, upper: float = 99.5) -> np.ndarray:
    array = np.asarray(array)
    if array.size == 0:
        return np.zeros_like(array, dtype=np.uint8)
    finite = np.isfinite(array)
    if not finite.any():
        return np.zeros(array.shape, dtype=np.uint8)
    values = array[finite].astype(np.float32)
    low, high = np.percentile(values, [lower, upper])
    if not math.isfinite(low) or not math.isfinite(high) or high <= low:
        low = float(values.min())
        high = float(values.max())
        if high <= low:
            return np.zeros(array.shape, dtype=np.uint8)
    scaled = (array.astype(np.float32) - low) / (high - low)
    scaled = np.clip(scaled, 0.0, 1.0)
    return (scaled * 255.0 + 0.5).astype(np.uint8)


def ensure_channels_last(array: np.ndarray) -> np.ndarray:
    array = np.asarray(array)
    array = np.squeeze(array)
    if array.ndim <= 2:
        return array
    if array.ndim > 3:
        while array.ndim > 3:
            array = array[0]
        array = np.squeeze(array)
    if array.ndim == 3 and array.shape[-1] not in {1, 2, 3, 4} and array.shape[0] in {1, 2, 3, 4}:
        array = np.moveaxis(array, 0, -1)
    return array


def to_rgb_image(array: np.ndarray) -> Image.Image:
    array = ensure_channels_last(array)

    if array.ndim == 2:
        gray = percentile_scale(array)
        rgb = np.repeat(gray[:, :, None], 3, axis=2)
        return Image.fromarray(rgb)

    if array.ndim != 3:
        raise ValueError(f"Unsupported image shape after normalization: {array.shape}")

    if array.shape[-1] == 4:
        array = array[:, :, :3]
    elif array.shape[0] in {3, 4} and array.shape[-1] not in {3, 4}:
        array = np.moveaxis(array, 0, -1)
        if array.shape[-1] == 4:
            array = array[:, :, :3]

    if array.shape[-1] == 3:
        if array.dtype != np.uint8:
            channels = [percentile_scale(array[:, :, index]) for index in range(3)]
            array = np.stack(channels, axis=2)
        else:
            array = np.ascontiguousarray(array)
        return Image.fromarray(array)

    if array.shape[-1] == 1:
        gray = percentile_scale(array[:, :, 0])
        rgb = np.repeat(gray[:, :, None], 3, axis=2)
        return Image.fromarray(rgb)

    if array.shape[0] not in {3, 4} and array.shape[-1] not in {3, 4}:
        gray = percentile_scale(array.max(axis=0))
        rgb = np.repeat(gray[:, :, None], 3, axis=2)
        return Image.fromarray(rgb)

    raise ValueError(f"Unsupported image shape for RGB conversion: {array.shape}")


def load_image(path: Path) -> tuple[np.ndarray, float | None]:
    suffix = path.suffix.lower()
    if suffix in {".tif", ".tiff"}:
        with tifffile.TiffFile(path) as tiff_file:
            array = tiff_file.asarray()
            pixel_size_um = infer_pixel_size_um_from_tiff(tiff_file)
        return array, pixel_size_um

    if suffix == ".nd2":
        if nd2 is None:
            raise RuntimeError("The nd2 package is not available in this environment.")
        array = nd2.imread(path)
        pixel_size_um = infer_pixel_size_um_from_nd2(path)
        return array, pixel_size_um

    if suffix in {".ps", ".eps"}:
        with Image.open(path) as image:
            array = np.array(image.convert("RGB" if image.mode not in {"L", "I;16", "I", "F"} else image.mode))
            pixel_size_um = infer_pixel_size_um_from_pillow(image)
        return array, pixel_size_um

    raise ValueError(f"Unsupported file type: {path.name}")


def lookup_bar_length(path: Path, mapping: dict[str, float], default_length: float | None) -> float | None:
    candidates = [path.name, path.stem, str(path)]
    for candidate in candidates:
        if candidate in mapping:
            return mapping[candidate]
    return default_length


def add_scale_bar(
    image: Image.Image,
    pixel_size_um: float,
    bar_length_um: float,
    color: str,
    thickness_ratio: float,
    margin_ratio: float,
) -> Image.Image:
    width, height = image.size
    bar_width_px = int(round(bar_length_um / pixel_size_um))
    bar_width_px = max(bar_width_px, 1)
    bar_height_px = max(1, int(round(height * thickness_ratio)))
    margin_px = max(1, int(round(height * margin_ratio)))

    if bar_width_px + 2 * margin_px > width:
        raise ValueError(
            f"Scale bar of {bar_length_um} um does not fit in image {width}x{height} px at {pixel_size_um} um/px."
        )

    bar_color = (255, 255, 255) if color == "white" else (0, 0, 0)
    annotated = image.copy()
    draw = ImageDraw.Draw(annotated)
    x0 = width - margin_px - bar_width_px
    y0 = height - margin_px - bar_height_px
    draw.rectangle([x0, y0, x0 + bar_width_px, y0 + bar_height_px], fill=bar_color)
    return annotated


def dpi_for_target_size(pixel_count: int, target_cm: float | None, fallback_dpi: float = 300.0) -> float:
    if target_cm is None:
        return fallback_dpi
    return float(pixel_count) / (float(target_cm) / 2.54)


def process_file(
    path: Path,
    output_dir: Path,
    bar_lengths: dict[str, float],
    default_bar_length_um: float | None,
    target_width_cm: float,
    target_height_cm: float | None,
    bar_color: str,
    bar_thickness_ratio: float,
    margin_ratio: float,
    fallback_pixel_size_um: float | None,
) -> Path:
    array, pixel_size_um = load_image(path)
    rgb_image = to_rgb_image(array)
    pixel_size_um = pixel_size_um if pixel_size_um is not None else fallback_pixel_size_um
    if pixel_size_um is None:
        raise ValueError(f"Could not infer pixel size for {path.name}. Provide --fallback-pixel-size-um.")

    bar_length_um = lookup_bar_length(path, bar_lengths, default_bar_length_um)
    if bar_length_um is not None:
        rgb_image = add_scale_bar(
            rgb_image,
            pixel_size_um=pixel_size_um,
            bar_length_um=bar_length_um,
            color=bar_color,
            thickness_ratio=bar_thickness_ratio,
            margin_ratio=margin_ratio,
        )

    dpi_x = dpi_for_target_size(rgb_image.size[0], target_width_cm)
    dpi_y = dpi_for_target_size(rgb_image.size[1], target_height_cm, fallback_dpi=dpi_x)

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{path.stem}.tif"
    rgb_image.save(
        output_path,
        format="TIFF",
        compression="tiff_deflate",
        dpi=(dpi_x, dpi_y),
    )
    return output_path


def print_preview(input_files: list[Path], output_dir: Path, settings: dict[str, Any]) -> None:
    print("Resolved settings:")
    print(json.dumps(settings, indent=2, sort_keys=True, default=str))
    print("Planned outputs:")
    for path in input_files:
        print(f"  {path.name} -> {(output_dir / f'{path.stem}.tif').name}")


def run_publish(
    input_dir: str | Path,
    output_dir: str | Path | None = None,
    target_width_cm: float | None = None,
    target_height_cm: float | None = None,
    bar_length_um: float | None = None,
    bar_lengths_json: str | Path | None = None,
    bar_color: str | None = None,
    bar_thickness_ratio: float | None = None,
    margin_ratio: float | None = None,
    fallback_pixel_size_um: float | None = None,
    recursive: bool | None = None,
    config: str | Path | None = None,
    print_config_template: bool = False,
    dry_run: bool = False,
) -> None:
    args = argparse.Namespace(
        input_dir=Path(input_dir),
        output_dir=Path(output_dir) if output_dir is not None else None,
        output_dir_flag=None,
        target_width_cm=target_width_cm,
        target_height_cm=target_height_cm,
        bar_length_um=bar_length_um,
        bar_lengths_json=Path(bar_lengths_json) if bar_lengths_json is not None else None,
        bar_color=bar_color,
        bar_thickness_ratio=bar_thickness_ratio,
        margin_ratio=margin_ratio,
        fallback_pixel_size_um=fallback_pixel_size_um,
        recursive=recursive,
        config=Path(config) if config is not None else None,
        print_config_template=print_config_template,
        dry_run=dry_run,
    )

    if args.print_config_template:
        print(config_template())
        return

    if not args.input_dir.is_dir():
        raise NotADirectoryError(f"Input directory not found: {args.input_dir}")

    settings = resolve_settings(args)
    bar_lengths = settings["bar_lengths"]
    output_dir_path = Path(settings["output_dir"])
    output_dir_path.mkdir(parents=True, exist_ok=True)
    input_files = iter_input_files(args.input_dir, settings["recursive"])
    if not input_files:
        raise FileNotFoundError(f"No supported images found in {args.input_dir}")

    if args.dry_run:
        print_preview(input_files, output_dir_path, settings)
        return

    processed: list[Path] = []
    for path in input_files:
        output_path = process_file(
            path=path,
            output_dir=output_dir_path,
            bar_lengths=bar_lengths,
            default_bar_length_um=settings["bar_length_um"],
            target_width_cm=settings["target_width_cm"],
            target_height_cm=settings["target_height_cm"],
            bar_color=settings["bar_color"],
            bar_thickness_ratio=settings["bar_thickness_ratio"],
            margin_ratio=settings["margin_ratio"],
            fallback_pixel_size_um=settings["fallback_pixel_size_um"],
        )
        processed.append(output_path)
        print(f"{path.name} -> {output_path.name}")

    print(f"Processed {len(processed)} image(s) into {output_dir_path}")


def main() -> None:
    args = parse_args()
    run_publish(
        input_dir=args.input_dir,
        output_dir=args.output_dir_flag or args.output_dir,
        target_width_cm=args.target_width_cm,
        target_height_cm=args.target_height_cm,
        bar_length_um=args.bar_length_um,
        bar_lengths_json=args.bar_lengths_json,
        bar_color=args.bar_color,
        bar_thickness_ratio=args.bar_thickness_ratio,
        margin_ratio=args.margin_ratio,
        fallback_pixel_size_um=args.fallback_pixel_size_um,
        recursive=args.recursive,
        config=args.config,
        print_config_template=args.print_config_template,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()
