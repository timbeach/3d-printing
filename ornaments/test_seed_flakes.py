from seed_flakes import bytes_to_params, params_to_args, read_entropy
import pytest


def test_all_zero_seed_maps_to_low_endpoints():
    p = bytes_to_params(bytes(16))
    assert p["arm_l"] == 33.0 and p["branch_ang"] == 38.0 and p["n_branch"] == 2
    assert all(x == 0.22 for x in p["branch_pos"])


def test_all_ff_seed_maps_to_high_endpoints():
    p = bytes_to_params(bytes([0xFF] * 16))
    assert p["arm_l"] == 37.5 and p["branch_ang"] == 66.0
    assert max(p["branch_pos"]) == 0.78  # loop clearance bound


def test_mapping_is_deterministic_and_sorted():
    seed = bytes(range(16))
    p1, p2 = bytes_to_params(seed), bytes_to_params(seed)
    assert p1 == p2
    assert p1["branch_pos"] == sorted(p1["branch_pos"])


def test_wrong_seed_length_rejected():
    with pytest.raises(ValueError):
        bytes_to_params(b"short")


def test_args_render_lists_in_scad_syntax():
    args = params_to_args(bytes_to_params(bytes(16)))
    assert "-D" in args
    assert any(a.startswith("branch_pos=[") for a in args)


def test_missing_entropy_source_exits_nonzero():
    with pytest.raises(SystemExit):
        read_entropy("/nonexistent/device", 16)
