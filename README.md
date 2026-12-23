# my-ingots

Reusable Fe ingots for native application development. This repository contains
libraries and their tests. Application source stays in the consuming projects.

The APIs are experimental. The workspace passes its native tests with
[Fe 26.7.0 at `38e20cfba`](https://github.com/argotorg/fe/tree/38e20cfbafc74267a8f70cc9e07e2cb1d4dfeffc)
built with the native Cranelift backend. Put that compiler on your `PATH` as
`fe`. Each ingot has its own `fe.toml` and can be used through a relative
path dependency.

| Ingot | Purpose |
| --- | --- |
| [`units`](units/) | Format a `u256` with a runtime decimal scale, exactly. |
| [`playback`](playback/) | Advance a bounded timeline at a selectable rate. |
| [`evm_history`](evm_history/) | Select mainnet rules and run native FeVM from Cancun through Osaka BPO2. |

A consuming ingot can declare a path dependency in `fe.toml` as follows.

```toml
[dependencies]
units = { path = "../my-ingots/units" }
```

Prepare the [pinned FeVM source](evm_history/README.md) before workspace
checks. Scope formatting to the library directories to leave the upstream
dependency unchanged.

```sh
python3 evm_history/prepare.py
for ingot in units playback evm_history; do fe fmt --check "$ingot"; done
fe check --backend native .
fe test --backend native .
```

`units::format_units(value, decimals)` accepts a `u256` and up to 78 decimal
places. It returns `None` for a larger scale and does not use floating-point
arithmetic. For decimal text input, use `core::text::parse_uint` first.

```fe
use core::text
use units::format_units

let raw = text::parse_uint("123400").unwrap()
let shown = format_units(raw, 5).unwrap() // "1.234"
```

`playback::Transport` stores a timeline cursor and playback state. A caller
supplies the current monotonic time in milliseconds and the current item count.
Its `tick` method returns whether the cursor advanced. Time moving backward
resynchronizes the clock. A shrinking or empty timeline clamps the cursor.

The repository is licensed under [Apache-2.0](LICENSE).
