# factory-demo usage

    python3 -m factory_demo.cli slug "Hello, World"        # hello-world
    python3 -m factory_demo.cli pages 25 --per-page 10      # 3
    python3 -m factory_demo.cli days 2026-12-01 2026-12-15  # 14
    python3 -m factory_demo.cli days 2026-12-01 2026-12-15 --json  # {"first": "2026-12-01", "second": "2026-12-15", "days": 14}
