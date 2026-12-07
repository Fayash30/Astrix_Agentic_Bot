from app.core.sources import source_filename


cases = [
    (
        r"D:\project\Astrix\data\company_it_handbook.md",
        "company_it_handbook.md",
    ),
    (
        "/opt/render/project/data/handbook.md",
        "handbook.md",
    ),
    (
        "data/sample_kb/service_desk_runbook.md",
        "service_desk_runbook.md",
    ),
    (
        "handbook.md",
        "handbook.md",
    ),
    (None, "Private KB"),
    ("", "Private KB"),
]

for source, expected in cases:

    actual = source_filename(source)

    assert actual == expected, (
        f"Expected {expected}, got {actual}"
    )

    print(f"PASS: {actual}")

print("\nALL 6 SOURCE NORMALIZATION TESTS PASSED")