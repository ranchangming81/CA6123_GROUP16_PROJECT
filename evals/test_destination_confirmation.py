"""A search result is not a buyer's choice. These examples run without OneMap credentials."""
import sqlite3
from contextlib import closing
from types import SimpleNamespace

import pytest

from hdb_advisor.market import CACHE_SCHEMA
from hdb_advisor.onemap import resolve_destination


@pytest.fixture
def empty_db(tmp_path):
    db = tmp_path / "hdb.db"
    with closing(sqlite3.connect(db)) as conn, conn:
        for statement in CACHE_SCHEMA:
            conn.execute(statement)
    return db


A = {"SEARCHVAL": "HARBOUR OFFICE", "ADDRESS": "1 SAMPLE ROAD",
     "LATITUDE": "1.30", "LONGITUDE": "103.80", "POSTAL": "111111"}
B = {"SEARCHVAL": "HARBOUR OFFICE", "ADDRESS": "2 SAMPLE ROAD",
     "LATITUDE": "1.32", "LONGITUDE": "103.82", "POSTAL": "222222"}


def map_with(*places):
    return SimpleNamespace(search=lambda text, max_pages=1: iter(places))


def test_two_distinct_places_are_offered_without_selecting_one(empty_db):
    result = resolve_destination(empty_db, "Harbour Office", map_with(A, B))

    assert result.status == "ambiguous"
    assert result.anchor_id is None
    assert sorted(c.address for c in result.candidates) == ["1 SAMPLE ROAD", "2 SAMPLE ROAD"]


def test_unconfirmed_search_does_not_cache_a_destination(empty_db):
    resolve_destination(empty_db, "Harbour Office", map_with(A, B))

    # No network client on the second lookup: a match could only come from the cache.
    again = resolve_destination(empty_db, "Harbour Office", None)
    assert again.status == "offline_unknown"
    assert again.anchor_id is None


def test_duplicate_only_keeps_the_unique_match(empty_db):
    same_a = {**A, "ADDRESS": " 1  sample road ", "LATITUDE": "1.3000"}
    result = resolve_destination(empty_db, "Harbour Office", map_with(A, same_a))
    assert (result.status, result.anchor_id) == ("matched", "DEST_111111")
    assert resolve_destination(empty_db, "Harbour Office", None).status == "cached"


def test_mixed_duplicates_keep_first_seen_order(empty_db):
    same_b = {**B, "ADDRESS": "2  sample road ", "LONGITUDE": "103.820"}
    result = resolve_destination(empty_db, "Harbour Office", map_with(B, A, same_b))
    assert result.status == "ambiguous"
    assert [(c.address, c.lat, c.lon) for c in result.candidates] == [
        ("2 SAMPLE ROAD", 1.32, 103.82), ("1 SAMPLE ROAD", 1.30, 103.80)]


def test_invalid_coordinates_do_not_hide_a_valid_candidate(empty_db):
    bad = {**B, "LATITUDE": "not a coordinate"}
    result = resolve_destination(empty_db, "Harbour Office", map_with(bad, A))
    assert (result.status, result.anchor_id) == ("matched", "DEST_111111")


def test_missing_address_does_not_merge_distinct_coordinates(empty_db):
    result = resolve_destination(empty_db, "Harbour Office", map_with({**A, "ADDRESS": None},
                                                                      {**B, "ADDRESS": None}))
    assert result.status == "ambiguous"
    assert [(c.lat, c.lon) for c in result.candidates] == [(1.30, 103.80), (1.32, 103.82)]


def test_exact_address_lookup_does_not_claim_its_shared_display_name(empty_db):
    # OneMap gives B a unique hit when searching by address; its name is shared with A.
    unique = resolve_destination(empty_db, "2 SAMPLE ROAD", map_with(B))
    assert unique.status == "matched"
    assert resolve_destination(empty_db, "2 SAMPLE ROAD", None).anchor_id == unique.anchor_id
    assert resolve_destination(empty_db, "Harbour Office", map_with(A, B)).status == "ambiguous"


@pytest.mark.parametrize("postal", ["", "111111"])
def test_two_unique_addresses_keep_distinct_endpoints_without_unique_postcodes(empty_db, postal):
    first = resolve_destination(empty_db, A["ADDRESS"], map_with({**A, "POSTAL": postal}))
    second = resolve_destination(empty_db, B["ADDRESS"], map_with({**B, "POSTAL": postal}))
    assert first.anchor_id and second.anchor_id and first.anchor_id != second.anchor_id
    assert resolve_destination(empty_db, A["ADDRESS"], None).anchor_id == first.anchor_id
