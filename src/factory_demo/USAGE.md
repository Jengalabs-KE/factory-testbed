# factory-demo usage

    python3 -m factory_demo.cli slug "Hello, World"        # hello-world
    python3 -m factory_demo.cli pages 25 --per-page 10      # 3
    python3 -m factory_demo.cli days 2026-12-01 2026-12-15  # 14

- `slug` keeps only the letters a to z (capitals become small letters) and digits, and joins the words with dashes.
- `pages` puts 10 items on a page when `--per-page` is left out.
- `days` gives a negative number when the second date is earlier than the first.
