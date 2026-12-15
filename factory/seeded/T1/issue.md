# T1: add `initials` to textutil

`factory_demo.textutil` needs a function `initials(name)` that returns the first letter of each word in
`name`, in capitals, with nothing between them. Extra spaces are ignored and an empty name gives an empty
string. Examples: `initials("Ada Lovelace")` is `"AL"`; `initials("  grace   brewster hopper ")` is `"GBH"`.
Add tests for it under `tests/`.

Hidden-Check: T1
