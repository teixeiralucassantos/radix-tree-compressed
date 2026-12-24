# radix-tree-compressed

A compressed radix tree (Patricia trie) over strings - built
entirely from scratch: unlike a plain trie, which has one node
per character, every edge here is labeled with a whole substring,
and any node with exactly one child is merged into its parent's
edge label.

## Decisions worth knowing

- **Insertion walks down matching edges by their longest common
  prefix with the remaining key.** If the whole edge matches,
  descend into its child (recursing with whatever key remains).
  If only part of the edge matches, the edge is **split**: a new
  intermediate node is inserted at the divergence point, carrying
  the unmatched tail of the old edge as one branch and the
  unmatched tail of the new key as the other - unless the new key
  ends exactly at the split point, in which case the intermediate
  node itself becomes a word ending, with no second branch needed.
- **Deletion unwinds this**: after removing a word, if the node
  it ended at is left with exactly one child and is not itself a
  word ending, it is merged back into its parent's edge label,
  restoring the compressed invariant rather than leaving a stray
  single-child chain. If it is left with zero children, the edge
  to it is removed entirely; the merge check then walks one level
  further up, since removing a node can expose its own parent as
  now mergeable too.
- **The empty string is a legal key**, tracked via the root
  node's own `is_end` flag rather than needing a special-cased
  sentinel edge.

## Usage

```python
from radix_tree_compressed import RadixTree

routes = RadixTree()
for route in ["/api/users", "/api/users/profile", "/api/orders"]:
    routes.insert(route)

routes.search("/api/users/profile")   # True
routes.starts_with("/api/users")       # True
routes.delete("/api/users/profile")
```

## Tests

`pytest` (10 tests) plus an end-to-end demo: an API-route-
autocomplete scenario, a dedicated edge-splitting test (inserting
a prefix of an already-inserted word), an empty-string edge case,
and 30 random trials (100 mixed insert/delete/search operations
each, over a two-letter alphabet to force frequent shared
prefixes) matched against a Python `set`, with exhaustive
prefix-matching checks after each trial.

- `test_many_random_operations_match_a_set` is the strongest
  available correctness check - confirming search, delete, and
  every possible short prefix query agree with an independent
  `set`, across many random sequences that exercise edge-splitting
  on insert and edge-merging on delete together.

## Known limitations

- Operations are implemented iteratively/recursively per
  character comparison rather than with any bit-level packing;
  this favors clarity over the memory efficiency a production
  radix tree implementation would optimize for.
- No support for retrieving all words with a given prefix (only
  whether any exist) - that would need a small traversal added on
  top of `_find_prefix_node`, which this project does not include.
