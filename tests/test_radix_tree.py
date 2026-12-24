import itertools
import random

from radix_tree_compressed import RadixTree


class TestRadixTree:
    def test_insert_and_search(self):
        tree = RadixTree()
        words = ["romane", "romanus", "romulus", "rubens", "ruber", "rubicon"]
        for word in words:
            tree.insert(word)
        for word in words:
            assert tree.search(word)

    def test_search_does_not_match_a_non_word_prefix(self):
        tree = RadixTree()
        tree.insert("romane")
        assert not tree.search("rom")

    def test_starts_with_matches_any_inserted_word_with_that_prefix(self):
        tree = RadixTree()
        tree.insert("romane")
        tree.insert("romulus")
        assert tree.starts_with("rom")
        assert tree.starts_with("romu")
        assert not tree.starts_with("xyz")

    def test_an_empty_prefix_always_matches_a_non_empty_tree(self):
        tree = RadixTree()
        tree.insert("anything")
        assert tree.starts_with("")

    def test_the_empty_string_can_be_inserted_and_searched(self):
        tree = RadixTree()
        tree.insert("")
        assert tree.search("")
        assert len(tree) == 1

    def test_delete_removes_a_word_without_affecting_others(self):
        tree = RadixTree()
        tree.insert("romane")
        tree.insert("romanus")
        assert tree.delete("romane")
        assert not tree.search("romane")
        assert tree.search("romanus")

    def test_delete_of_a_missing_word_returns_false(self):
        tree = RadixTree()
        tree.insert("romane")
        assert not tree.delete("nonexistent")

    def test_len_tracks_the_number_of_words(self):
        tree = RadixTree()
        tree.insert("a")
        tree.insert("ab")
        tree.insert("a")
        assert len(tree) == 2

    def test_inserting_a_shared_prefix_splits_the_edge_correctly(self):
        """Exercises the edge-splitting case directly: 'rom' is a
        prefix of an already-inserted 'romane', so inserting it
        must create a new word-ending node mid-edge rather than
        either failing or duplicating the branch."""
        tree = RadixTree()
        tree.insert("romane")
        tree.insert("rom")
        assert tree.search("rom")
        assert tree.search("romane")
        assert not tree.search("roma")


class TestRandomStressAgainstSet:
    def test_many_random_operations_match_a_set(self):
        """The core correctness property: search, delete, and
        prefix-matching results must all match an independent
        Python set, across many random sequences of
        insert/delete/search operations over a small alphabet
        (which forces frequent shared prefixes and edge splits/
        merges) - exercising insertion's edge-splitting and
        deletion's edge-merging together."""
        rng = random.Random(1)
        alphabet = "ab"
        for _ in range(30):
            tree = RadixTree()
            reference = set()

            for _ in range(100):
                length = rng.randint(0, 6)
                key = "".join(rng.choice(alphabet) for _ in range(length))
                choice = rng.random()

                if choice < 0.6:
                    tree.insert(key)
                    reference.add(key)
                elif choice < 0.9:
                    existed = key in reference
                    assert tree.delete(key) == existed
                    reference.discard(key)
                else:
                    assert tree.search(key) == (key in reference)

            for key in reference:
                assert tree.search(key)
            assert len(tree) == len(reference)

            for prefix_length in range(4):
                for prefix in ("".join(c) for c in itertools.product(alphabet, repeat=prefix_length)):
                    expected = any(key.startswith(prefix) for key in reference)
                    assert tree.starts_with(prefix) == expected
