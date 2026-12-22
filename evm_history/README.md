# evm_history

Use one native FeVM instance across mainnet blocks from Cancun through Osaka
BPO2. The timestamp selects both the EVM rules and the blob parameters.
A replay can cross either kind of transition without discarding its world state.

## Setup

From the repository root, run `python3 evm_history/prepare.py`. For offline
setup with a clone containing the pinned revision, use
`python3 evm_history/prepare.py --repo /path/to/fevm`. Git and Python 3 are
needed for setup. All runtime logic is Fe.

The script takes [FeVM cd560c0](https://github.com/fe-lang/fevm/tree/cd560c0baf8b02faab49af7c2118cfa7d9d50c4c),
applies [the historical rules](fevm.patch), verifies the resulting Git tree
`5e3853889bc13e03de6b99124d9024893b2ef429` and writes it to
`target/fevm`. Repeating setup checks the existing files. A changed tree is
preserved and reported. Move it aside before preparing an updated version.
The FeVM source and patch are licensed under Apache-2.0.

A native consumer needs one trusted dependency. Adjust the relative path from
the consumer's manifest. FeVM and its precompiles use unsafe native code.

```toml
[dependencies]
evm_history = { path = "../my-ingots/evm_history", allow_unsafe = true }
```

Use the re-exported `evm_history::fevm` and `evm_history::fevm_chain` so the
engine, witness adapter and transaction types all come from this source tree.

```fe
use evm_history::{Evm, WorldState, mainnet_config, for_block}
use evm_history::fevm::default_block_env

var evm = Evm::new(WorldState::empty(), mainnet_config(1_746_612_311).unwrap())
var block = default_block_env()
block.chainid = 1
block.timestamp = 1_764_798_551
evm.set_config(for_block(block).unwrap())
```

The example only switches rules. For actual replay supply the recorded state,
block context and transactions. Handle missing inputs and unsupported times
before executing. Use `Evm::over` with a strict `StateSource` for partial state.
When replaying a block from its parent, call `Block::begin` with the parent
hash and parent beacon block root before the first transaction. An isolated
call against post-block state already includes the block-start transitions.

## Selection

| Mainnet activation in Unix seconds | Fork | Target / maximum blobs | Fee update fraction |
| ---: | --- | ---: | ---: |
| 1710338135 | Cancun | 3 / 6 | 3338477 |
| 1746612311 | Prague | 6 / 9 | 5007716 |
| 1764798551 | Osaka | 6 / 9 | 5007716 |
| 1765290071 | Osaka BPO1 | 10 / 15 | 8346193 |
| 1767747671 | Osaka BPO2 | 14 / 21 | 11684671 |

The table follows Geth's [mainnet activations](https://github.com/ethereum/go-ethereum/blob/v1.16.8/params/config.go#L57-L61)
and [blob schedules](https://github.com/ethereum/go-ethereum/blob/v1.16.8/params/config.go#L359-L387).
The first second of each interval uses its new rules.

- `mainnet_config(timestamp)` returns `None` before Cancun. BPO2 remains
  selected for later timestamps. Restrict use to the documented fork range.
- `for_block(block)` also checks the chain ID and timestamp width. It leaves
  the caller's block values, including the supplied blob base fee, unchanged.
- `for_header(header)` derives both `Config` and `BlockEnv`, computing the
  blob base fee from excess blob gas. The caller supplies a verified mainnet header.
- `schedule_from(timestamp)` builds a forward schedule for a chain starting at
  the given snapshot. Use `fevm_chain::decode_block_on` for fork-aware RLP limits.
- For explicit fork selection, use `Config::cancun()`, `Config::prague()` or
  `Config::osaka()`. The Osaka constructor selects its initial blob schedule.

## Validation

Run `fe-exp test --backend native --ingot evm_history .` at the repository root.
The workspace README records the compiler version. To run the engine suites,
change to `target/fevm` and run the following commands.

```sh
for ingot in fevm fevm_precompiles fevm_chain; do
  fe-exp test --backend native -O 0 --grouped --jobs 1 --ingot "$ingot" .
done
```

Historical support is experimental. The tests exercise fork differences and
selected transitions. Complete Ethereum execution-spec conformance for these
earlier forks remains unverified.
