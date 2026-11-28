"""Tests for src/map3d.py (AI-generated, Claude Code, 2026-11-22). Synthetic fixtures only."""
import pytest

from src.map3d import (select_buildings, distance_m, ring_centre, site_parcel,
                       station_points, street_code_map)


def sq(lon, lat, d=0.0001):
    return [[lon, lat], [lon + d, lat], [lon + d, lat + d], [lon, lat + d], [lon, lat]]


def fp(blk, code, lon, lat):
    return {"properties": {"BLK_NO": blk, "ST_COD": code},
            "geometry": {"type": "Polygon", "coordinates": [sq(lon, lat)]}}


PROP = [
    {"blk_no": "1", "street": "ALPHA RD", "max_floor_lvl": "12", "year_completed": "1980"},
    {"blk_no": "2", "street": "ALPHA RD", "max_floor_lvl": "25", "year_completed": "2010"},
    {"blk_no": "3", "street": "ALPHA RD", "max_floor_lvl": "4", "year_completed": "1975"},
    {"blk_no": "1", "street": "BETA AVE", "max_floor_lvl": "9", "year_completed": "1979"},
]


def test_distance_one_millidegree_lat_is_about_110m():
    assert distance_m((103.9, 1.30), (103.9, 1.301)) == pytest.approx(110.6, abs=0.5)


def test_ring_centre_drops_closing_vertex():
    assert ring_centre(sq(0, 0, 2)) == (1.0, 1.0)


def test_station_points_average_exits():
    ex = {"features": [
        {"properties": {"STATION_NA": "X MRT STATION"}, "geometry": {"coordinates": [1.0, 2.0]}},
        {"properties": {"STATION_NA": "X MRT STATION"}, "geometry": {"coordinates": [3.0, 4.0]}}]}
    (s,) = station_points(ex)
    assert (s["lon"], s["lat"], s["n_exits"], s["name"]) == (2.0, 3.0, 2, "X MRT Station")


def test_street_code_map_majority_and_ties():
    fps = [fp("1", "AL1", 0, 0), fp("2", "AL1", 0, 0), fp("3", "AL1", 0, 0),
           fp("1", "AMB", 0, 0)]  # block "1" alone is on both streets: a tie, left unmapped
    assert street_code_map(fps, PROP) == {"AL1": "ALPHA RD"}


def test_select_buildings_radius_any_centre_and_include_keys():
    fps = [fp("1", "AL1", 103.9, 1.3), fp("2", "AL1", 103.9, 1.3),
           fp("3", "AL1", 103.95, 1.3),   # ~5.5 km away, but a benchmark block
           fp("1", "BT1", 104.1, 1.3)]    # far and not included
    recs, stats = select_buildings(fps, PROP, [(103.9, 1.3), (104.0, 1.3)], 500, 3.0,
                                   include_keys={("3", "ALPHA RD")})
    assert {r["blk_no"]: r["height_m"] for r in recs} == {"1": 36.0, "2": 75.0, "3": 12.0}
    assert stats == {"matched": 3, "unmatched": 0}


def test_unmatched_block_kept_flat():
    recs, stats = select_buildings([fp("99", "ZZZ", 0, 0)], PROP, [(0, 0)], 100, 3.0)
    assert recs[0]["floors"] is None and recs[0]["height_m"] == 0.0
    assert stats["unmatched"] == 1


def test_site_parcel_nearest_matching_gpr_and_override():
    def lu(oid, gpr, lon, desc="RESIDENTIAL"):
        return {"properties": {"OBJECTID": oid, "LU_DESC": desc, "GPR": gpr, "SHAPE.AREA": 1},
                "geometry": {"type": "Polygon", "coordinates": [sq(lon, 1.3)]}}
    land = {"features": [lu(1, "3.5", 103.9010), lu(2, "3.5", 103.9001),
                         lu(3, "2.8", 103.9000), lu(4, "3.5", 103.9000, "PARK")]}
    assert site_parcel(land, (103.9, 1.3), "3.5")["objectid"] == 2
    assert site_parcel(land, (103.9, 1.3), "3.5", objectid=1)["objectid"] == 1
    with pytest.raises(ValueError):
        site_parcel(land, (103.9, 1.3), "9.9")


def test_candidate_parcels_sorted_by_distance():
    from src.map3d import candidate_parcels
    def lu(oid, lon):
        return {"properties": {"OBJECTID": oid, "LU_DESC": "RESIDENTIAL", "GPR": "3.5"},
                "geometry": {"type": "Polygon", "coordinates": [sq(lon, 1.3)]}}
    land = {"features": [lu(1, 103.9020), lu(2, 103.9001), lu(3, 103.95)]}
    assert [c["objectid"] for c in candidate_parcels(land, (103.9, 1.3), "3.5")] == [2, 1]


def test_tag_buildings_per_project_and_missing_count():
    from src.map3d import tag_buildings
    bs = [{"blk_no": "1", "street": "ALPHA RD"}, {"blk_no": "2", "street": "BETA AVE"},
          {"blk_no": "3", "street": "ALPHA RD"}]
    cov = tag_buildings(bs, {"P1": {("1", "ALPHA RD"): 4, ("9", "ALPHA RD"): 3},
                             "P2": {("2", "BETA AVE"): 6}})
    assert [(b["benchmark_project"], b["n_sales"]) for b in bs] == [("P1", 4), ("P2", 6), (None, 0)]
    assert cov == {"P1": {"blocks_on_map": 1, "blocks_missing": 1, "sales_missing": 3},
                   "P2": {"blocks_on_map": 1, "blocks_missing": 0, "sales_missing": 0}}


@pytest.mark.parametrize("pid", ["BDK01", "SBW01"])
def test_benchmark_blocks_matches_household_benchmark(pid):
    """The overlay's median and n equal the lease-matched benchmark that prices the BTO."""
    from src.benchmark import benchmark
    from src.comparables import load_resales
    from src.household import load_projects
    from src.map3d import benchmark_blocks
    counts, summary = benchmark_blocks(pid, "4 ROOM")
    row = next(p for p in load_projects() if p["project_id"] == pid and p["flat_type"] == "4 ROOM")
    pair = benchmark(load_resales(), row["town"], "4 ROOM", float(row["floor_area_sqm_assumed"]),
                     streets=[s for s in row["nearby_streets"].split(";") if s] or None)
    assert summary["median"] == pair.lease_matched.median
    assert sum(counts.values()) == summary["n"] == pair.lease_matched.n


def test_check_hashes_detects_changed_file(tmp_path):
    from src.map3d import check_hashes, sha256_of
    f = tmp_path / "a.csv"
    f.write_text("x")
    check_hashes({"a": f}, {"a": sha256_of(f)})   # same file passes
    with pytest.raises(ValueError, match="differs"):
        check_hashes({"a": f}, {"a": "0" * 64})
