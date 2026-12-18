# P07 — デプロイ前の独立検証

**日付：** 2026-12-18。**検証担当：** ChatGPT（実装担当Claudeから独立）。
**選定ソース：** `47efe6bb0c44e93de39e62f495a589a3ff87fd47`。**選定イメージ：** `ghcr.io/unnameddimka/noroshi@sha256:cec8d0f532f2378c7bbf0d1cee73c6e1da641d09ce6a55d2d6b858943dc89f67`（linux/amd64、linux/arm64。実行証拠はamd64のみ）。
**判定：** P07の実環境不要条件を満たした。開発者は管理下のP08デプロイを明示承認した。P08稼働開始検証は未完了であり、デプロイ作業開始前に011の具体的なカタログ差分の承認が必要。A26はP09のみ。

## 証拠と制限

- 候補のソース・テスト・ビルドファイル85件を取得し、Git blobの識別情報を候補のツリーと独立照合した。Python 3.12.16、SQLite 3.55.0、固定依存関係でコンテナ以外の662件合格。ruffの整形・検査、mypy strict合格。CI [50299438659](https://github.com/unnameddimka/noroshi/actions/runs/50299438659) のログを独立確認：コンテナ以外662件、コンテナ6件、イメージ公開成功。CIのコンテナ結果は独立ローカル実行ではない。
- レビュー001（REV-001〜005）、A46、レビュー002（REV-006〜011）の証拠を保持。全指摘を独立Verifiedとした。候補の実アプリケーション、一時SQLite、合成Discord代替による追加の決定的独立試験4件合格。再確認は[レビュー002](002-candidate-1c6ff93.md)参照。実Discord操作は再現していない。
- 承認済みインテント・仕様書・計画、R07〜R10、マイグレーション・リセット・検索・時系列一覧、英日ガイド、R06の範囲を確認。受け入れ基準IDと作業割り当てを保持。契約変更・デプロイ前の新たな阻害指摘なし。カタログ運用は実装と別で、実データをGitに置かない。
- セキュリティ・再現性：ベース/uvのdigest固定、uv lock固定、実行環境に開発依存なし、Actionのcommit固定、GitHub既定権限は読み取り専用、checkout認証情報を保持せず、package書き込みはmain pushの公開に限定。2026-12-17の27固定バージョンOSV照会で既知脆弱性なし、uv.lock blobは同一。Hetznerで選定digestのamd64を独立取得し、OCI source/revision、UID/GID 10001、ネットワークなしのCLI起動、SQLite 3.46.1を確認。実行環境の更新：libc6/libc-bin 2.41-12+deb13u6、libssl3t64/openssl 3.5.10-1~deb13u1、libzstd1 1.5.7+dfsg-1+deb13u1、passwd 1:4.17.5-0+deb13u1。2026-12-18に実イメージの61ソースパッケージとDebian trixie security trackerを再照合：インストール済みより新しい修正版のある解決済み項目0件、未解決unimportant 30件、未割当73件。脆弱性ゼロの主張ではない。apt間接依存の完全なスナップショット固定なし。定期監視継続。
- A36の独立リハーサル：実デプロイ済みの基準 `ghcr.io/unnameddimka/noroshi@sha256:95d5e022b033b62558c0d1bc97cb5427de558d3c461589b2d3d7521672fcb4a3`（スキーマ2）と選定候補を隔離Composeプロジェクト・ボリューム、合成ギルド・トークン、ネットワークなし、ガイドのガードで実行。旧版正常、合成ロール設定4242と整合性をスキーマ2→4で保持。移行前バックアップのスキーマ2と整合性を独立確認し、別パスへ復元して整合性確認。旧版はスキーマ4を拒否。停止し隔離元パスへ移行前バックアップを復元、旧版正常・ロール保持、2回目更新も正常・ロール保持・スキーマ4。隔離プロジェクト・ボリュームの削除をガードで確認。実DB・Discord認証情報は使用せず。実プレイヤー履歴の保持はローカル移行試験で確認するもので、ロールのみの合成リハーサルではない。実環境の更新、バックアップ、再起動はP08の証拠が必要。
- 対象ホスト読み取り専用の事前確認：amd64、Docker/Compose利用可、時刻同期、十分なディスク/RAM、既存単一インスタンスとデータパス、上限付きリソース・ログ設定、公開ポートなし。リハーサルで実インスタンスを変更せず、新たな正常バックアップと移行確認を要する。実認証情報・カタログ詳細はリポジトリに記載しない。

## 受け入れ証拠の対応

下表の代表的な実テスト識別子は`tests/`からの相対パス。合格済みの実環境不要の適用試験と計画第5節の範囲を示し、全バリエーションの列挙ではない。コンテナは確認済みCI証拠と上記の独立対象リハーサル・検査を指す。P08の項目は計画第5節の実環境・対象ホスト確認を要し、ここでは合格扱いしない。

| ID | 代表的証拠 | 残る範囲 |
|---|---|---|
| A01 | `contract/test_app.py::test_a01_a25_start_work_and_stop_gracefully`; `contract/test_commands.py::test_a01_empty_server`; `unit/test_config.py::test_a01_defaults_match_the_specification` | P08 実環境確認待ち |
| A02 | `integration/test_tracking.py::test_a02_registration_is_durable`; `unit/test_names_and_intervals.py::test_a02_fractional_hours_resolve_to_whole_seconds`; `unit/test_timeinput.py::test_a02_display_is_jst_to_the_minute` | P08 実環境確認待ち |
| A03 | `integration/test_tracking.py::test_a03_normalized_duplicate_is_rejected_without_mutation`; `unit/test_names_and_intervals.py::test_a03_invalid_interval_is_rejected`; `unit/test_names_and_intervals.py::test_a03_invalid_name_is_rejected` | P07 非実環境 |
| A04 | `contract/test_commands.py::test_a04_autocomplete_reaches_every_boss`; `contract/test_panel.py::test_a04_a21_crowded_panel_reaches_every_boss_privately`; `unit/test_names_and_intervals.py::test_a04_search_ranks_exact_then_prefix_then_substring` | P07 非実環境 |
| A05 | `contract/test_commands.py::test_a05_a32_next_boss_skips_unresolved_and_labels_probable` | P07 非実環境 |
| A06 | `contract/test_panel.py::test_a06_defeat_now_from_the_panel`; `integration/test_tracking.py::test_a06_defeat_now`; `unit/test_schedule.py::test_a06_a07_next_estimate_is_defeat_plus_interval` | P08 実環境確認待ち |
| A07 | `contract/test_commands.py::test_a07_a39_defeat_by_command`; `integration/test_tracking.py::test_a07_past_defeat_uses_the_entered_time`; `unit/test_schedule.py::test_a06_a07_next_estimate_is_defeat_plus_interval` | P08 実環境確認待ち |
| A08 | `integration/test_tracking.py::test_a08_a27_assumed_defeat_is_exact_and_kept_apart_from_reports`; `integration/test_workers.py::test_a08_a11_a27_unattended_night_stays_on_schedule`; `unit/test_schedule.py::test_a08_a27_no_advance_before_the_deadline` | P07 非実環境 |
| A09 | `integration/test_outbox.py::test_a09_non_appearance_leaves_no_alert`; `integration/test_tracking.py::test_a09_non_appearance_before_advancement`; `integration/test_tracking.py::test_a09_non_appearance_after_advancement_targets_the_elapsed_one` | P08 実環境確認待ち |
| A10 | `integration/test_tracking.py::test_a10_recovery_by_defeat_or_estimate`; `integration/test_warning_reuse.py::test_a46_a10_recovered_timer_is_warned_about_again` | P08 実環境確認待ち |
| A11 | `integration/test_outbox.py::test_a11_alerts_of_other_bosses_are_independent`; `integration/test_tracking.py::test_a11_probable_flag_survives_consecutive_cycles_per_boss`; `integration/test_workers.py::test_a08_a11_a27_unattended_night_stays_on_schedule` | P07 非実環境 |
| A12 | `integration/test_tracking.py::test_a12_edit_keeps_the_estimate_and_applies_later` | P07 非実環境 |
| A13 | `contract/test_commands.py::test_a13_every_admin_command_is_checked_by_the_server`; `integration/test_tracking.py::test_a13_only_administrators_change_definitions_and_settings`; `integration/test_tracking.py::test_a13_permission_is_rechecked_when_confirming` | P08 実環境確認待ち |
| A14 | `contract/test_panel.py::test_a14_controls_belong_to_one_person`; `contract/test_panel.py::test_a14_correction_dialog_confirms_old_and_new_time`; `integration/test_tracking.py::test_a14_cancel_and_expiry_change_nothing` | P07 非実環境 |
| A15 | `contract/test_aliases.py::test_a45_a15_the_same_interaction_counts_once`; `contract/test_commands.py::test_a15_slow_work_is_deferred_and_answered_once`; `contract/test_commands.py::test_a15_repeated_delivery_of_an_interaction` | P07 非実環境 |
| A16 | `contract/test_gateway.py::test_a16_alert_text_and_role_mention`; `contract/test_gateway.py::test_a16_probable_label_and_recalculated_countdown`; `integration/test_outbox.py::test_a16_alert_is_due_from_five_minutes_before` | P08 実環境確認待ち |
| A17 | `contract/test_commands.py::test_a17_role_configuration`; `contract/test_gateway.py::test_a17_alert_without_a_usable_role_mentions_nobody`; `contract/test_gateway.py::test_a17_unmentionable_role_is_left_out` | P08 実環境確認待ち |
| A18 | `integration/test_outbox.py::test_a18_sent_alert_is_never_repeated_after_restart`; `integration/test_outbox.py::test_a18_unfinished_alert_is_retried_after_restart_within_the_window`; `integration/test_outbox.py::test_a18_missed_window_is_recorded_and_not_replayed` | P08 実環境確認待ち |
| A19 | `contract/test_gateway.py::test_a19_failures_are_classified`; `contract/test_gateway.py::test_a19_long_rate_limit_is_passed_on`; `contract/test_panel.py::test_a19_rev002_failed_check_degrades_and_recovers` | P07 非実環境 |
| A20 | `integration/test_outbox.py::test_a20_correction_cancels_the_pending_alert`; `integration/test_outbox.py::test_a20_removal_and_defeat_cancel_the_alert`; `integration/test_outbox.py::test_a20_rev004_correction_made_while_waiting_wins` | P07 非実環境 |
| A21 | `contract/test_app.py::test_a21_a22_a24_everything_survives_a_restart`; `contract/test_panel.py::test_a21_panel_is_created_pinned_and_recorded`; `contract/test_panel.py::test_a04_a21_crowded_panel_reaches_every_boss_privately` | P08 実環境確認待ち |
| A22 | `contract/test_app.py::test_a21_a22_a24_everything_survives_a_restart`; `contract/test_panel.py::test_a22_restart_edits_the_same_message_and_pins_it_again`; `contract/test_panel.py::test_a22_deleted_panel_is_recreated_once` | P08 実環境確認待ち |
| A23 | `contract/test_commands.py::test_a23_commands_elsewhere_reveal_nothing`; `contract/test_commands.py::test_a23_names_cannot_mention_or_format`; `contract/test_gateway.py::test_a23_alert_neutralizes_hostile_names` | P08 実環境確認待ち |
| A24 | `container/test_image.py::test_a24_a25_lifecycle_under_compose_restrictions`; `container/test_image.py::test_a24_a35_compose_deployment`; `contract/test_app.py::test_a21_a22_a24_everything_survives_a_restart` | P08 実環境確認待ち |
| A25 | `container/test_image.py::test_a24_a25_lifecycle_under_compose_restrictions`; `container/test_image.py::test_a25_failed_start_exits_nonzero_after_a_pause`; `contract/test_app.py::test_a01_a25_start_work_and_stop_gracefully` | P08 実環境確認待ち |
| A26 | 自動試験なし。イリナの確認待ち。 | P09 |
| A27 | `integration/test_tracking.py::test_a08_a27_assumed_defeat_is_exact_and_kept_apart_from_reports`; `integration/test_workers.py::test_a08_a11_a27_unattended_night_stays_on_schedule`; `unit/test_schedule.py::test_a08_a27_no_advance_before_the_deadline` | P07 非実環境 |
| A28 | `integration/test_tracking.py::test_a28_delay_override_applies_to_new_cycles_only`; `integration/test_tracking.py::test_a28_changed_global_default_keeps_the_running_deadline`; `integration/test_tracking.py::test_a28_invalid_edits_are_rejected` | P07 非実環境 |
| A29 | `integration/test_tracking.py::test_a29_a34_long_downtime_is_compact_and_stays_reportable`; `unit/test_schedule.py::test_a29_deadline_equality_advances_every_time`; `unit/test_schedule.py::test_a28_a29_first_cycle_keeps_its_own_delay` | P07 非実環境 |
| A30 | `integration/test_tracking.py::test_a30_late_report_replaces_the_provisional_estimate`; `integration/test_tracking.py::test_a30_backdated_report_still_needs_confirmation`; `unit/test_schedule.py::test_a30_a40_confirmation_conditions` | P08 実環境確認待ち |
| A31 | `integration/test_tracking.py::test_a31_equal_estimate_resets_only_probable_or_suspended`; `integration/test_tracking.py::test_a31_past_correction_catches_up`; `integration/test_warning_reuse.py::test_a46_a31_confirmed_estimate_is_warned_about_again` | P08 実環境確認待ち |
| A32 | `contract/test_commands.py::test_a05_a32_next_boss_skips_unresolved_and_labels_probable`; `contract/test_gateway.py::test_a16_probable_label_and_recalculated_countdown` | P08 実環境確認待ち |
| A33 | `integration/test_pending_actions.py::test_a33_report_before_the_deadline_prevents_the_advance`; `integration/test_pending_actions.py::test_a15_a33_concurrent_reports_and_worker_commit_exactly_one`; `integration/test_workers.py::test_a33_advancement_precedes_alerts` | P07 非実環境 |
| A34 | `integration/test_tracking.py::test_a29_a34_long_downtime_is_compact_and_stays_reportable`; `unit/test_schedule.py::test_a34_long_gap_with_the_shortest_cycle_is_exact`; `unit/test_schedule.py::test_a03_a34_overflow_is_rejected` | P07 非実環境 |
| A35 | `container/test_image.py::test_a35_image_contents_and_metadata`; `container/test_image.py::test_a35_compose_definition`; `container/test_image.py::test_a24_a35_compose_deployment` | P08 実環境確認待ち |
| A36 | 下記の独立隔離 Compose リハーサル（復元先分離を含む）。 | P08 実環境確認待ち |
| A37 | `contract/test_commands.py::test_a37_rev001_button_keeps_the_occurrence_of_its_card`; `contract/test_panel.py::test_a37_controls_opened_before_the_fight_work_after_the_advance`; `integration/test_pending_actions.py::test_a37_selection_made_before_the_fight_survives_the_advance` | P08 実環境確認待ち |
| A38 | `contract/test_panel.py::test_a38_outdated_control_shows_the_current_state`; `integration/test_pending_actions.py::test_a38_intervening_human_change_invalidates`; `integration/test_pending_actions.py::test_a38_unchanged_edit_is_not_an_intervening_change` | P07 非実環境 |
| A39 | `contract/test_commands.py::test_a07_a39_defeat_by_command`; `unit/test_timeinput.py::test_a39_input_resolves_to_the_specified_instant`; `unit/test_timeinput.py::test_a03_a39_malformed_time_is_rejected` | P08 実環境確認待ち |
| A40 | `unit/test_schedule.py::test_a30_a40_confirmation_conditions` | P07 非実環境 |
| A41 | `contract/test_panel.py::test_a41_feedback_is_temporary_only_in_the_panel_channel`; `contract/test_panel.py::test_a41_only_player_results_disappear`; `contract/test_panel.py::test_a41_rev005_panel_stays_until_feedback_is_posted` | P08 実環境確認待ち |
| A42 | `contract/test_gateway.py::test_a42_deletion_reports_failures_and_accepts_missing_messages`; `contract/test_panel.py::test_a42_recorded_deletion_is_not_retargeted_by_relocation`; `integration/test_storage.py::test_a42_upgrade_keeps_deletions_recorded_by_the_first_version` | P08 実環境確認待ち |
| A43 | `unit/test_config.py::test_a43_feedback_lifetime_default_and_boundaries` | P08 実環境確認待ち |
| A44 | `contract/test_commands.py::test_a44_command_catalogue_matches_the_specification`; `contract/test_commands.py::test_a44_help_lists_both_names_in_japanese` | P08 実環境確認待ち |
| A45 | `contract/test_aliases.py::test_a45_every_operation_has_the_same_effect`; `contract/test_aliases.py::test_a45_invalid_input_is_refused_alike`; `contract/test_aliases.py::test_a45_access_is_the_same` | P08 実環境確認待ち |
| A46 | `integration/test_warning_reuse.py::test_a46_hidden_seconds_reuse_the_sent_warning`; `integration/test_warning_reuse.py::test_a46_repeated_small_corrections_still_reuse_it`; `integration/test_warning_reuse.py::test_a46_another_minute_is_warned_about_again` | P08 実環境確認待ち |
| A47 | `contract/test_reset_and_list.py::test_a47_a50_add_shows_zero_and_unknown_initial_delays`; `contract/test_reset_and_list.py::test_a47_reset_by_command_previews_then_announces`; `contract/test_reset_and_list.py::test_a47_cancel_and_permissions` | P08 実環境確認待ち |
| A48 | `contract/test_reset_and_list.py::test_a48_unresolved_card_and_recovery_by_edit`; `integration/test_maintenance_reset.py::test_a48_reinitialized_timers_follow_the_ordinary_rules`; `integration/test_maintenance_reset.py::test_a48_unresolved_never_advances_or_warns` | P07 非実環境 |
| A49 | `contract/test_reset_and_list.py::test_a49_changed_state_gives_a_fresh_preview`; `integration/test_maintenance_reset.py::test_a49_older_anchor_is_refused`; `integration/test_maintenance_reset.py::test_a49_same_anchor_again_is_a_no_op_even_after_restart` | P07 非実環境 |
| A50 | `contract/test_reset_and_list.py::test_a47_a50_add_shows_zero_and_unknown_initial_delays`; `contract/test_reset_and_list.py::test_a50_edit_sets_and_clears_the_new_settings`; `integration/test_maintenance_reset.py::test_a50_edits_never_move_a_valid_estimate`; `integration/test_reset_migration.py` | P08 実環境確認待ち |
| A51 | `contract/test_reset_and_list.py::test_a51_chronological_panel_and_list`; `contract/test_reset_and_list.py::test_a51_crowded_panel_keeps_counts_and_list_reaches_everyone`; `contract/test_reset_and_list.py::test_a51_personal_list_pages_do_not_touch_the_panel` | P08 実環境確認待ち |
| A52 | `contract/test_direct_search.py::test_a52_exact_match_opens_the_same_private_view`; `contract/test_direct_search.py::test_a52_exact_match_wins_over_longer_names`; `contract/test_direct_search.py::test_a52_unambiguous_partial_and_too_short_partial` | P08 実環境確認待ち |
| A53 | `contract/test_direct_search.py::test_a53_selected_query_and_reply_are_deleted_and_nothing_else`; `contract/test_direct_search.py::test_a53_unselected_reply_expires_and_the_query_stays`; `contract/test_direct_search.py::test_a53_superseded_reply_goes_and_its_query_stays` | P08 実環境確認待ち |
| A54 | `contract/test_app.py::test_a54_refused_message_content_intent_turns_only_search_off`; `contract/test_app.py::test_a54_refused_intent_without_search_ends_the_process`; `contract/test_direct_search.py::test_a54_intents_follow_the_switch` | P08 実環境確認待ち |
| A55 | `integration/test_maintenance_reset.py::test_a55_warning_eligibility_after_a_reset`; `integration/test_maintenance_reset.py::test_a55_pending_warning_of_the_old_cycle_is_superseded` | P08 実環境確認待ち |

## 判定

P07合格。デプロイ前の未解決指摘なし。開発者がデプロイを承認したが、出典を考慮した具体的カタログ差分の別途承認、保護された移行前・適用前バックアップ、実データのリセットなし、実際のP08稼働開始検証が必要。Message Content有効化・パネル限定Manage Messages、英日実環境スモーク、バックアップ・健全性・監査、011適用、A26ユーザー受け入れは本報告から合格と推定しない。OBS-005は人間のトリアージ待ちで阻害しない。
