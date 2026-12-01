# Pruebas ejecutadas — Linux, 2026-12-01

Python 3.12.16, venv con requirements.txt. No webcam ni Windows.

```text
test_closed_eye_calibration_refused (test_engine.CalibrationTests.test_closed_eye_calibration_refused) ... ok
test_median_rejects_outliers_and_unreliable_frames (test_engine.CalibrationTests.test_median_rejects_outliers_and_unreliable_frames) ... ok
test_requires_sufficient_samples_and_duration (test_engine.CalibrationTests.test_requires_sufficient_samples_and_duration) ... ok
test_capture_gap_resets_evidence (test_engine.EngineTests.test_capture_gap_resets_evidence) ... ok
test_event_expiration (test_engine.EngineTests.test_event_expiration) ... ok
test_exact_five_states (test_engine.EngineTests.test_exact_five_states) ... ok
test_invalid_config_rejected (test_engine.EngineTests.test_invalid_config_rejected) ... ok
test_long_closure_escalates_without_waiting_for_reopen (test_engine.EngineTests.test_long_closure_escalates_without_waiting_for_reopen) ... ok
test_nod_counted_once_per_episode (test_engine.EngineTests.test_nod_counted_once_per_episode) ... ok
test_nonfinite_or_unphysical_metrics_are_unreliable (test_engine.EngineTests.test_nonfinite_or_unphysical_metrics_are_unreliable) ... ok
test_nonmonotonic_time_rejected (test_engine.EngineTests.test_nonmonotonic_time_rejected) ... ok
test_normal_and_blink (test_engine.EngineTests.test_normal_and_blink) ... ok
test_perclos_uses_time_and_triggers_with_observation (test_engine.EngineTests.test_perclos_uses_time_and_triggers_with_observation) ... ok
test_personal_eye_baseline_changes_threshold (test_engine.EngineTests.test_personal_eye_baseline_changes_threshold) ... ok
test_recovery_requires_stable_observation (test_engine.EngineTests.test_recovery_requires_stable_observation) ... ok
test_sensitivity_changes_prolonged_closure_threshold (test_engine.EngineTests.test_sensitivity_changes_prolonged_closure_threshold) ... ok
test_short_blink_does_not_cause_perclos_alarm_at_start (test_engine.EngineTests.test_short_blink_does_not_cause_perclos_alarm_at_start) ... ok
test_signal_loss_cannot_accumulate_closed_duration (test_engine.EngineTests.test_signal_loss_cannot_accumulate_closed_duration) ... ok
test_yawn_counted_once_until_mouth_closes (test_engine.EngineTests.test_yawn_counted_once_until_mouth_closes) ... ok
test_yawns_and_nods_combined_escalate (test_engine.EngineTests.test_yawns_and_nods_combined_escalate) ... ok
test_downward_tilt_positive_and_upward_negative (test_pose_dependencies.PoseIntegrationTests.test_downward_tilt_positive_and_upward_negative) ... ok
test_neutral_pitch (test_pose_dependencies.PoseIntegrationTests.test_neutral_pitch) ... ok
test_bad_calibration_cannot_reach_engine (test_settings_schema.SettingsSchemaTests.test_bad_calibration_cannot_reach_engine) ... ok
test_invalid_component_discards_entire_calibration (test_settings_schema.SettingsSchemaTests.test_invalid_component_discards_entire_calibration) ... ok
test_invalid_top_level_and_unknown_keys (test_settings_schema.SettingsSchemaTests.test_invalid_top_level_and_unknown_keys) ... ok
test_only_recognized_numeric_baselines_survive (test_settings_schema.SettingsSchemaTests.test_only_recognized_numeric_baselines_survive) ... ok
test_wrong_boolean_and_sensitivity_types_rejected (test_settings_schema.SettingsSchemaTests.test_wrong_boolean_and_sensitivity_types_rejected) ... ok
test_degenerate_eye_width_is_rejected_as_zero (test_settings_vision.LandmarkGeometryTests.test_degenerate_eye_width_is_rejected_as_zero) ... ok
test_distance_is_euclidean (test_settings_vision.LandmarkGeometryTests.test_distance_is_euclidean) ... ok
test_eye_ratio_matches_known_geometry (test_settings_vision.LandmarkGeometryTests.test_eye_ratio_matches_known_geometry) ... ok
test_ratio_invariant_to_image_scaling_and_translation (test_settings_vision.LandmarkGeometryTests.test_ratio_invariant_to_image_scaling_and_translation) ... ok
test_autostart_cannot_silently_succeed_on_non_windows (test_settings_vision.SettingsTests.test_autostart_cannot_silently_succeed_on_non_windows) ... ok
test_missing_or_broken_settings_fall_back (test_settings_vision.SettingsTests.test_missing_or_broken_settings_fall_back) ... ok
test_replacing_settings_leaves_no_temporary_file (test_settings_vision.SettingsTests.test_replacing_settings_leaves_no_temporary_file) ... ok
test_round_trip_does_not_write_images_or_frames (test_settings_vision.SettingsTests.test_round_trip_does_not_write_images_or_frames) ... ok

----------------------------------------------------------------------
Ran 35 tests in 0.130s

OK
```

`compileall` completó sin errores y `pip check` devolvió `No broken requirements found.`

MediaPipe 0.10.21 inicializó FaceMesh real y procesó una imagen negra de 640x480 en memoria: cero rostros. Los dos ensayos de pose usan OpenCV real con proyecciones sintéticas; no constituyen precisión medida con rostros reales.
