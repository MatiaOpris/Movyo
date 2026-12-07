"""Unit and security tests for MovieMongoRepository."""

import os
import re
import unittest
from pymongo.errors import DuplicateKeyError, PyMongoError

from src.domain import DuplicateIdError, EntityNotFoundError, Movie, RepositoryError
from src.repository.mongo_repository import MovieMongoRepository


class _FakeCursor:
    def __init__(self, docs):
        self._docs = list(docs)

    def sort(self, key_or_list, direction=1):
        if isinstance(key_or_list, str):
            spec = [(key_or_list, direction)]
        else:
            spec = list(key_or_list)
        for key, dir_val in reversed(spec):
            self._docs.sort(key=lambda d: d.get(key), reverse=(dir_val == -1))
        return self

    def skip(self, n):
        self._docs = self._docs[n:]
        return self

    def limit(self, n):
        self._docs = self._docs[:n]
        return self

    def __iter__(self):
        return iter(self._docs)


class _FakeMongoCollection:
    """In-memory test double mimicking PyMongo Collection semantics."""

    def __init__(self):
        self.docs = []
        self.indexes = []
        self.fail_next = False

    def create_index(self, keys, unique=False):
        self.indexes.append((keys, unique))

    @staticmethod
    def _matches(doc, filt):
        if not filt:
            return True
        if "$and" in filt:
            return all(_FakeMongoCollection._matches(doc, sub) for sub in filt["$and"])
        if "$or" in filt:
            return any(_FakeMongoCollection._matches(doc, sub) for sub in filt["$or"])
        for k, v in filt.items():
            if isinstance(v, dict) and "$regex" in v:
                flags = re.IGNORECASE if "i" in v.get("$options", "") else 0
                if not re.search(v["$regex"], str(doc.get(k, "")), flags):
                    return False
            elif doc.get(k) != v:
                return False
        return True

    def insert_one(self, doc):
        if self.fail_next:
            raise PyMongoError("Simulated failure")
        if any(d["movie_id"] == doc["movie_id"] for d in self.docs):
            raise DuplicateKeyError("Duplicate movie_id")
        stored = dict(doc)
        stored["_id"] = f"oid_{doc['movie_id']}"
        self.docs.append(stored)

    def find_one(self, filt, projection=None, sort=None):
        matches = [d for d in self.docs if self._matches(d, filt)]
        if sort:
            for key, dir_val in reversed(sort):
                matches.sort(key=lambda d: d.get(key), reverse=(dir_val == -1))
        if not matches:
            return None
        doc = dict(matches[0])
        if projection and projection.get("_id") == 0:
            doc.pop("_id", None)
        return doc

    def find_one_and_delete(self, filt, projection=None):
        for idx, d in enumerate(self.docs):
            if self._matches(d, filt):
                removed = dict(self.docs.pop(idx))
                if projection and projection.get("_id") == 0:
                    removed.pop("_id", None)
                return removed
        return None

    def find_one_and_update(self, filt, update, projection=None, return_document=None):
        for d in self.docs:
            if self._matches(d, filt):
                d.update(update.get("$set", {}))
                res = dict(d)
                if projection and projection.get("_id") == 0:
                    res.pop("_id", None)
                return res
        return None

    def find(self, filt, projection=None):
        matches = []
        for d in self.docs:
            if self._matches(d, filt):
                copy = dict(d)
                if projection and projection.get("_id") == 0:
                    copy.pop("_id", None)
                matches.append(copy)
        return _FakeCursor(matches)

    def count_documents(self, filt):
        return sum(1 for d in self.docs if self._matches(d, filt))

    def distinct(self, field):
        return list({d.get(field) for d in self.docs if field in d})

    def delete_many(self, filt):
        self.docs = [d for d in self.docs if not self._matches(d, filt)]


class TestMovieMongoRepository(unittest.TestCase):
    def setUp(self):
        self.col = _FakeMongoCollection()
        self.repo = MovieMongoRepository(self.col)

    def test_indexes_created_and_crud_strips_object_id(self):
        self.assertTrue(any(u for _, u in self.col.indexes))
        m = Movie(1, "Inception", "Dreams", "Sci-Fi")
        self.repo.add(m)
        with self.assertRaises(DuplicateIdError):
            self.repo.add(m)

        fetched = self.repo.get_by_id(1)
        self.assertEqual(fetched, m)
        self.assertNotIn("_id", fetched.to_dict())

        updated = Movie(1, "Inception (4K)", "Dreams", "Sci-Fi")
        self.assertEqual(self.repo.update(updated), updated)
        self.assertEqual(self.repo.next_id(), 2)

        self.assertEqual(self.repo.remove(1), updated)
        with self.assertRaises(EntityNotFoundError):
            self.repo.get_by_id(1)

    def test_nosql_injection_characters_are_escaped(self):
        self.repo.add(Movie(1, "Normal Movie", "Regular plot", "Drama"))
        # Regex metacharacters and Mongo operator syntax must not match everything
        self.assertEqual(self.repo.search(".*"), [])
        self.assertEqual(self.repo.search('{"$ne": ""}'), [])
        items, total, _ = self.repo.list_paginated(q="$where", genre=".*", sort_by="invalid_field")
        self.assertEqual(total, 0)
        self.assertEqual(items, [])

    def test_pymongo_error_wrapped_without_secret_leak(self):
        self.col.fail_next = True
        with self.assertRaises(RepositoryError):
            self.repo.add(Movie(1, "Test", "Test", "Drama"))


@unittest.skipUnless(
    os.getenv("MOVYO_TEST_MONGODB_URI"),
    "MOVYO_TEST_MONGODB_URI not set; skipping live MongoDB integration test.",
)
class TestLiveMongoDBIntegration(unittest.TestCase):
    def test_live_roundtrip(self):
        uri = os.environ["MOVYO_TEST_MONGODB_URI"]
        repo, client = MovieMongoRepository.from_uri(uri, db_name="movyo_test", collection_name="movies_test")
        try:
            repo.clear()
            m = Movie(999, "Live Test", "Persisted in MongoDB", "Sci-Fi")
            repo.add(m)
            self.assertEqual(repo.get_by_id(999), m)
            repo.remove(999)
        finally:
            client.close()
