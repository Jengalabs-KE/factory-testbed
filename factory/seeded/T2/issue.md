# T2: `paginate` drops the last item of every page

`factory_demo.paging.paginate(items, page, per_page)` returns one item too few: with seven items and
three per page, page 1 should be `[1, 2, 3]` but is `[1, 2]`. Fix the off-by-one so every page holds
`per_page` items (the last page holds what is left) and add a test that would have caught it.

Hidden-Check: T2
