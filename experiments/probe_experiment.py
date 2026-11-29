"""Compare separate chaining and linear probing search costs."""

import argparse
import csv
import random
from dataclasses import dataclass
from pathlib import Path

from src.hash_table import HashTable
from src.linear_probing import LinearProbingHashTable

CAPACITY = 4093
LOAD_FACTORS = tuple(step / 10 for step in range(1, 10))
DEFAULT_SEED = 2026


@dataclass(frozen=True)
class Measurement:
    method: str
    target_load_factor: float
    load_factor: float
    item_count: int
    success_average: float
    success_theory: float
    failure_average: float
    failure_theory: float


def _random_urls(rng: random.Random, count: int, host: str) -> list[str]:
    return [
        f"https://{host}/url-{index}-{rng.getrandbits(128):032x}"
        for index in range(count)
    ]


def _measure(
    method: str,
    table: HashTable[int] | LinearProbingHashTable[int],
    target_load_factor: float,
    urls: list[str],
    failed_urls: list[str],
) -> Measurement:
    item_count = round(target_load_factor * CAPACITY)
    for index, url in enumerate(urls[:item_count]):
        table.put(url, index)

    successful_probes = 0
    for url in urls[:item_count]:
        found, _, probes = table.search(url)
        if not found:
            raise RuntimeError(f"inserted URL was not found: {url}")
        successful_probes += probes

    failed_probes = 0
    for url in failed_urls[:item_count]:
        found, _, probes = table.search(url)
        if found:
            raise RuntimeError(f"failure probe unexpectedly matched: {url}")
        failed_probes += probes

    load_factor = table.load_factor
    if method == "separate_chaining":
        success_theory = 1 + load_factor / 2
        failure_theory = load_factor
    else:
        success_theory = (1 + 1 / (1 - load_factor)) / 2
        failure_theory = (1 + 1 / (1 - load_factor) ** 2) / 2

    return Measurement(
        method=method,
        target_load_factor=target_load_factor,
        load_factor=load_factor,
        item_count=item_count,
        success_average=successful_probes / item_count,
        success_theory=success_theory,
        failure_average=failed_probes / item_count,
        failure_theory=failure_theory,
    )


def run_experiment(seed: int = DEFAULT_SEED) -> list[Measurement]:
    """Measure both methods using identical keys, capacity, and query keys."""
    rng = random.Random(seed)
    max_count = round(LOAD_FACTORS[-1] * CAPACITY)
    urls = _random_urls(rng, max_count, "example.com")
    failed_urls = _random_urls(rng, max_count, "not-present.example")
    measurements = []

    for target in LOAD_FACTORS:
        tables = (
            (
                "separate_chaining",
                HashTable[int](capacity=CAPACITY, max_load=None),
            ),
            (
                "linear_probing",
                LinearProbingHashTable[int](capacity=CAPACITY, max_load=None),
            ),
        )
        for method, table in tables:
            measurements.append(
                _measure(method, table, target, urls, failed_urls)
            )
    return measurements


def write_csv(measurements: list[Measurement], path: Path) -> None:
    """Write measured averages and theoretical expectations as CSV."""
    fieldnames = (
        "target_load_factor",
        "load_factor",
        "items",
        "capacity",
        "method",
        "success_average",
        "success_theory",
        "failure_average",
        "failure_theory",
    )
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for result in measurements:
            writer.writerow(
                {
                    "target_load_factor": f"{result.target_load_factor:.1f}",
                    "load_factor": f"{result.load_factor:.6f}",
                    "items": result.item_count,
                    "capacity": CAPACITY,
                    "method": result.method,
                    "success_average": f"{result.success_average:.6f}",
                    "success_theory": f"{result.success_theory:.6f}",
                    "failure_average": f"{result.failure_average:.6f}",
                    "failure_theory": f"{result.failure_theory:.6f}",
                }
            )


def write_svg(measurements: list[Measurement], path: Path) -> None:
    """Draw all measured and theoretical costs in a single SVG."""
    width, height = 1000, 620
    left, right, top, bottom = 82, 28, 54, 105
    chart_width = width - left - right
    chart_height = height - top - bottom
    max_alpha = max(result.load_factor for result in measurements)
    max_cost = max(
        max(result.failure_average, result.failure_theory)
        for result in measurements
    ) * 1.08

    def point(alpha: float, cost: float) -> tuple[float, float]:
        x = left + alpha / max_alpha * chart_width
        y = top + chart_height - cost / max_cost * chart_height
        return x, y

    series = []
    for method, color, label in (
        ("separate_chaining", "#1769aa", "Separate chaining"),
        ("linear_probing", "#c43b32", "Linear probing"),
    ):
        results = [result for result in measurements if result.method == method]
        for kind, title in (
            ("success", "successful"),
            ("failure", "unsuccessful"),
        ):
            for source, suffix, dashed in (
                ("average", "measured", False),
                ("theory", "theory", True),
            ):
                series.append(
                    (
                        f"{label} {title} {suffix}",
                        color,
                        dashed,
                        [
                            (
                                result.load_factor,
                                getattr(result, f"{kind}_{source}"),
                            )
                            for result in results
                        ],
                    )
                )

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img">',
        "<title>Hash-table search cost comparison</title>",
        "<desc>Measured and theoretical successful and unsuccessful probe counts "
        "for separate chaining and linear probing.</desc>",
        '<rect width="100%" height="100%" fill="white"/>',
        f'<text x="{width / 2}" y="28" text-anchor="middle" font-size="18">'
        "Hash-table search cost vs. load factor</text>",
    ]

    for tick in range(6):
        cost = max_cost * tick / 5
        y = top + chart_height - chart_height * tick / 5
        svg.append(
            f'<line x1="{left}" y1="{y:.2f}" x2="{left + chart_width}" '
            f'y2="{y:.2f}" stroke="#dddddd"/>'
        )
        svg.append(
            f'<text x="{left - 12}" y="{y + 4:.2f}" text-anchor="end" '
            f'font-size="12">{cost:.1f}</text>'
        )

    svg.extend(
        [
            f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + chart_height}" '
            'stroke="#333333"/>',
            f'<line x1="{left}" y1="{top + chart_height}" '
            f'x2="{left + chart_width}" y2="{top + chart_height}" stroke="#333333"/>',
        ]
    )
    for tick in range(10):
        alpha = max_alpha * tick / 9
        x = left + chart_width * tick / 9
        svg.append(
            f'<text x="{x:.2f}" y="{top + chart_height + 22}" text-anchor="middle" '
            f'font-size="12">{alpha:.1f}</text>'
        )
    svg.extend(
        [
            f'<text x="{left + chart_width / 2:.2f}" y="{height - 12}" '
            'text-anchor="middle" font-size="14">Load factor (α)</text>',
            f'<text x="20" y="{top + chart_height / 2:.2f}" '
            f'transform="rotate(-90 20 {top + chart_height / 2:.2f})" '
            'text-anchor="middle" font-size="14">Average probes</text>',
        ]
    )

    for _, color, dashed, values in series:
        points = " ".join(
            f"{point(alpha, cost)[0]:.2f},{point(alpha, cost)[1]:.2f}"
            for alpha, cost in values
        )
        dash = ' stroke-dasharray="7 5"' if dashed else ""
        svg.append(
            f'<polyline points="{points}" fill="none" stroke="{color}" '
            f'stroke-width="2.2"{dash}/>'
        )
        if not dashed:
            for alpha, cost in values:
                x, y = point(alpha, cost)
                svg.append(
                    f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3" fill="{color}"/>'
                )

    for index, (label, color, dashed, _) in enumerate(series):
        x = left + (index % 2) * 440
        y = height - 76 + (index // 2) * 17
        dash = ' stroke-dasharray="7 5"' if dashed else ""
        svg.append(
            f'<line x1="{x}" y1="{y}" x2="{x + 28}" y2="{y}" stroke="{color}" '
            f'stroke-width="2.2"{dash}/>'
        )
        svg.append(f'<text x="{x + 36}" y="{y + 4}" font-size="11">{label}</text>')
    svg.append("</svg>")
    path.write_text("\n".join(svg) + "\n", encoding="utf-8")


def print_table(measurements: list[Measurement]) -> None:
    """Print measured averages alongside their theoretical values."""
    print(
        " method             | alpha | success measured/theory | "
        "failure measured/theory"
    )
    for result in measurements:
        print(
            f" {result.method:19} | {result.load_factor:5.2f} | "
            f"{result.success_average:7.3f}/{result.success_theory:7.3f} | "
            f"{result.failure_average:7.3f}/{result.failure_theory:7.3f}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args()

    measurements = run_experiment(args.seed)
    output_directory = Path(__file__).resolve().parent
    csv_path = output_directory / "results.csv"
    svg_path = output_directory / "results.svg"
    write_csv(measurements, csv_path)
    write_svg(measurements, svg_path)
    print_table(measurements)
    print(f"\nWrote {csv_path} and {svg_path}")


if __name__ == "__main__":
    main()
