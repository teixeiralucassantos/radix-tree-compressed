"""A compressed radix tree (Patricia trie) over strings - built
from scratch: unlike a plain trie, which has one node per
character, every edge here is labeled with a whole substring, and
any node with exactly one child is merged into its parent's edge
label - so a chain of single-child nodes never accumulates in the
first place.

Insertion walks down matching edges by their longest common
prefix with the remaining key. Three cases follow from how much
of an edge matches:

- the whole edge matches and the whole key remains - keep
  descending into that edge's child;
- the whole edge matches but part of the key remains - recurse
  into the child with the leftover suffix;
- only part of the edge matches - the edge is **split**: a new
  intermediate node is inserted at the point where the key and
  the existing edge diverge, carrying the unmatched tail of the
  old edge as one branch and the unmatched tail of the new key as
  the other (unless the key ended exactly at the split point, in
  which case the intermediate node itself becomes the end of a
  word, with no second branch needed).

Deletion unwinds this: removing a word may leave a node with only
one child and that is not itself a word ending, in which case it
is merged back into its parent's edge label, restoring the
"compressed" invariant rather than leaving a stray single-child
chain behind.
"""

from __future__ import annotations

__all__ = ["RadixTree"]


def _common_prefix_length(a: str, b: str) -> int:
    length = min(len(a), len(b))
    i = 0
    while i < length and a[i] == b[i]:
        i += 1
    return i


class _Node:
    __slots__ = ("is_end", "children")

    def __init__(self, is_end: bool = False) -> None:
        self.is_end = is_end
        self.children: dict[str, tuple[str, "_Node"]] = {}


class RadixTree:
    """A set of strings stored as a compressed radix tree."""

    def __init__(self) -> None:
        self._root = _Node()
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def insert(self, key: str) -> None:
        if not key:
            if not self._root.is_end:
                self._root.is_end = True
                self._size += 1
            return

        node = self._root
        remaining = key

        while True:
            first_char = remaining[0]
            if first_char not in node.children:
                node.children[first_char] = (remaining, _Node(is_end=True))
                self._size += 1
                return

            edge_label, child = node.children[first_char]
            match_length = _common_prefix_length(remaining, edge_label)

            if match_length == len(edge_label):
                if match_length == len(remaining):
                    if not child.is_end:
                        child.is_end = True
                        self._size += 1
                    return
                remaining = remaining[match_length:]
                node = child
                continue

            edge_suffix = edge_label[match_length:]
            key_suffix = remaining[match_length:]

            split_node = _Node(is_end=(key_suffix == ""))
            split_node.children[edge_suffix[0]] = (edge_suffix, child)

            if key_suffix:
                split_node.children[key_suffix[0]] = (key_suffix, _Node(is_end=True))

            node.children[first_char] = (edge_label[:match_length], split_node)
            self._size += 1
            return

    def search(self, key: str) -> bool:
        """Returns whether `key` was inserted."""
        node = self._find_node(key)
        return node is not None and node.is_end

    def starts_with(self, prefix: str) -> bool:
        """Returns whether any inserted key begins with
        `prefix`."""
        if not prefix:
            return True
        return self._find_prefix_node(prefix) is not None

    def _find_node(self, key: str) -> "_Node | None":
        if not key:
            return self._root

        node = self._root
        remaining = key

        while remaining:
            first_char = remaining[0]
            if first_char not in node.children:
                return None
            edge_label, child = node.children[first_char]
            if not remaining.startswith(edge_label):
                return None
            remaining = remaining[len(edge_label):]
            node = child

        return node

    def _find_prefix_node(self, prefix: str) -> "_Node | None":
        """Like `_find_node`, but succeeds even if `prefix` ends
        partway through an edge label."""
        node = self._root
        remaining = prefix

        while remaining:
            first_char = remaining[0]
            if first_char not in node.children:
                return None
            edge_label, child = node.children[first_char]
            match_length = _common_prefix_length(remaining, edge_label)

            if match_length == len(remaining):
                return child
            if match_length < len(edge_label):
                return None

            remaining = remaining[match_length:]
            node = child

        return node

    def delete(self, key: str) -> bool:
        """Deletes `key` if present, returning whether it was
        found. Merges any resulting single-child, non-word node
        back into its parent's edge."""
        if not key:
            if self._root.is_end:
                self._root.is_end = False
                self._size -= 1
                return True
            return False

        path: list[tuple[_Node, str]] = []
        node = self._root
        remaining = key

        while remaining:
            first_char = remaining[0]
            if first_char not in node.children:
                return False
            edge_label, child = node.children[first_char]
            if not remaining.startswith(edge_label):
                return False
            path.append((node, first_char))
            remaining = remaining[len(edge_label):]
            node = child

        if not node.is_end:
            return False

        node.is_end = False
        self._size -= 1

        for parent, first_char in reversed(path):
            edge_label, child = parent.children[first_char]

            if child.is_end or len(child.children) > 1:
                break

            if len(child.children) == 1:
                (grandchild_char, (grandchild_label, grandchild)) = next(
                    iter(child.children.items())
                )
                parent.children[first_char] = (edge_label + grandchild_label, grandchild)
                continue

            del parent.children[first_char]

        return True
