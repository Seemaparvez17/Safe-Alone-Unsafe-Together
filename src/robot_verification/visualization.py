
from pathlib import Path
from xml.sax.saxutils import escape


def save_scenario_chart(scenarios, output_path):
    """Creates an SVG comparison of unsafe schedules per configuration."""

    width = 1000
    row_height = 42
    top = 100
    height = top + len(scenarios) * row_height + 70

    chart_x = 220
    chart_width = 600
    max_value = 12
    scale = chart_width / max_value

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="40" y="42" font-size="25" '
        'font-family="Arial" font-weight="bold" fill="#222">'
        'Unsafe Schedules by Configuration</text>',
        '<text x="40" y="70" font-size="14" '
        'font-family="Arial" fill="#555">'
        'Number of unsafe schedules out of 12</text>',
    ]

    for value in range(0, max_value + 1, 2):
        x = chart_x + value * scale
        parts.append(
            f'<line x1="{x}" y1="{top - 10}" '
            f'x2="{x}" y2="{height - 45}" '
            'stroke="#dddddd" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{x}" y="{height - 20}" '
            'text-anchor="middle" font-size="12" '
            'font-family="Arial" fill="#555">'
            f'{value}</text>'
        )

    for index, item in enumerate(scenarios):
        y = top + index * row_height
        label = f"{item['heading']} / {item['camera_direction']}"

        parts.append(
            f'<text x="40" y="{y + 18}" font-size="14" '
            f'font-family="Arial" fill="#222">'
            f'{escape(label)}</text>'
        )

        baseline = item["baseline_unsafe"]
        repaired = item["repaired_unsafe"]

        parts.append(
            f'<rect x="{chart_x}" y="{y}" '
            f'width="{baseline * scale}" height="14" '
            'fill="#d97757" rx="3"/>'
        )
        parts.append(
            f'<rect x="{chart_x}" y="{y + 18}" '
            f'width="{repaired * scale}" height="14" '
            'fill="#39866b" rx="3"/>'
        )

        parts.append(
            f'<text x="{chart_x + baseline * scale + 8}" '
            f'y="{y + 12}" font-size="12" '
            'font-family="Arial" fill="#222">'
            f'{baseline}</text>'
        )
        parts.append(
            f'<text x="{chart_x + repaired * scale + 8}" '
            f'y="{y + 30}" font-size="12" '
            'font-family="Arial" fill="#222">'
            f'{repaired}</text>'
        )

    legend_y = height - 48
    parts.extend([
        f'<rect x="40" y="{legend_y}" width="14" height="14" '
        'fill="#d97757" rx="2"/>',
        f'<text x="62" y="{legend_y + 12}" font-size="13" '
        'font-family="Arial" fill="#222">Baseline</text>',
        f'<rect x="160" y="{legend_y}" width="14" height="14" '
        'fill="#39866b" rx="2"/>',
        f'<text x="182" y="{legend_y + 12}" font-size="13" '
        'font-family="Arial" fill="#222">Repaired</text>',
        '</svg>',
    ])

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(parts), encoding="utf-8")

    return output_path
