# テストケース一覧（台帳）

実行: `bash scripts/run_tests.sh`（全テスト自動実行）。CI用に `.github/workflows/test.yml` も置いてある。


## test_battle.py

- `test_diminishing_returns`
- `test_reaction_frame_diminishes_harder`
- `test_shatter_consumes_freeze`
- `test_status_buildup_threshold`
- `test_explosion_hits_all_enemies`
- `test_turn_order_and_enemy_ai`
- `test_defend_persists_until_next_action`
- `test_swap_row_keeps_one_front`
- `test_predict_reaction`
- `test_reaction_uses_all_three_frames`
- `test_buildup_decays_on_own_turn_end`
- `test_resistance_slows_buildup`
- `test_cooldown_one_waits_one_opportunity`

## test_board.py

- `test_board_has_six_slots`
- `test_frames_sum_prefix_bonuses`
- `test_items_are_sideways_same_budget`
- `test_generation_is_seeded_and_reproducible`
- `test_suffix_connects_to_reaction`

## test_core_purity.py

- `test_core_does_not_import_pygame`
- `test_simulation_smoke_is_deterministic`

## test_expedition.py

- `test_route_shape_and_seed_reproducibility`
- `test_return_confirms_everything`
- `test_emergency_return_halves`
- `test_wipe_loses_unconfirmed`
- `test_return_home_only_at_boundary`
- `test_emergency_only_mid_floor`
- `test_choose_validates_index_and_finished`
- `test_history_is_recorded`
- `test_route_is_connected_graph`
