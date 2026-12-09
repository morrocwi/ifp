# Claims register

Every claim of `README.md`, of the abstract in `CITATION.cff`, of `CHANGELOG.md`
(each bullet) and of the module docstrings in `src/ifp/`, one row each, and the
fully qualified name of every Coq theorem and lemma.
`tests/test_claims_register.py` checks that each place exists and contains the
quoted words, that each evidence file and each named test exists, that every
bullet of the changelog and every module has a row, and that every Coq name
listed here is a closed statement in `coq/`.

Columns:

- Claim: what is said, with the quoted words.
- Where it appears: file and line numbers.
- Evidence: a test (`file::test`) or an output or source file.
- Tier: `exact` (computed exactly in the rationals, or an exhaustive check of a
  finite set), `finite_diagnostic` (a tested or sampled check, not a proof),
  `comparator` (printed beside our numbers or a labelled approximation, never
  decides pass or fail), `PROPOSAL` (provisional, or not derived from the root).
- Status: `tested`, `open`, `not shipped`, `known limit`, `declared choice` or
  `cited, not checked here`.

The number of generated cases comes from `outputs/property_stats.json`, which
`make reproduce` regenerates from the Hypothesis statistics of the run and
compares byte for byte.

| Claim | Where it appears | Evidence | Tier | Status |
|---|---|---|---|---|
| "Python 3.11 or later, no runtime dependencies" | `README.md:29` | `pyproject.toml`; `outputs/tests.txt` | finite_diagnostic | tested |
| "checks units on every operation" | `README.md:3-4` | `tests/test_unit_core_messages.py::test_peer_guard_messages`; `tests/test_quantity_props.py::test_add_requires_equal_dimension_and_reader`; `tests/test_unit_sweep.py::test_every_unit_bearing_callable_returns_its_exact_unit` | finite_diagnostic | tested |
| "Every value carries a native unit, a reader (clock) identity and a role." | `README.md:4-5` | `tests/test_quantity.py::test_construct_and_views`; `tests/test_unit_core_messages.py::test_quantity_init_messages_and_str` | exact | tested |
| "mixing units or readers is refused with a typed `Hold`" | `README.md:5-6` | `tests/test_quantity_props.py::test_mixed_dim_error_names_both_units`; `tests/test_quantity_props.py::test_clocks_never_mix`; `tests/test_unit_semantics.py::test_equality_across_readers_and_roles_raises_and_membership_follows` | finite_diagnostic | tested |
| "a bare number where a unit is required is refused with a `TypeError`" | `README.md:6-7` | `tests/test_bare_reflected.py::test_reflected_add_sub_div_name_the_operation_and_the_unit`; `tests/test_bare_reflected.py::test_sum_is_refused_including_the_bare_zero_start`; `tests/test_bare_reflected.py::test_power_with_a_quantity_exponent_is_refused`; `tests/test_unit_core_messages.py::test_scalar_and_bare_number_refusals`; `tests/test_quantity_props.py::test_bare_numbers_refused` | finite_diagnostic | tested |
| "a tested finite diagnostic, not a guarantee" | `README.md:7-8` | `tests/test_docs_claims.py::test_the_unit_claim_is_a_tested_finite_diagnostic_with_counts` | finite_diagnostic | tested |
| "all 729 ordered pairs of native dimensions" | `README.md:8-9` | `tests/test_quantity_props.py::test_exhaustive_dimension_pairs`; `tests/test_unit_semantics.py::test_equality_exhaustive_over_native_dimension_pairs`; `tests/test_units_never_wrong.py::test_a_set_or_dict_lookup_across_dimensions_always_raises` | exact | tested |
| "42 Hypothesis properties that generate 245,545 cases per run" | `README.md:9-10` | `outputs/property_stats.json`; `scripts/property_stats.py`; `tests/test_docs_claims.py::test_the_readme_quotes_the_measured_case_count_from_the_stats_file`; `tests/test_docs_claims.py::test_the_stats_file_lists_every_property_of_the_tests_and_sums_correctly` | finite_diagnostic | tested |
| "Two of the properties are exhaustive" | `README.md:11-12` | `outputs/property_stats.json`; `tests/test_docs_claims.py::test_two_properties_are_exhaustive_at_729_and_16_cases` | exact | tested |
| "not checked against the values" | `README.md:13-14` | `tests/test_units_never_wrong.py::test_laplacian_labels_a_difference_as_a_duration_and_carries_its_reader`; `tests/test_messages_rest.py::test_laplacian_text_and_values` | finite_diagnostic | known limit |
| "The public API may change before 1.0." | `README.md:14` | `pyproject.toml`; `CHANGELOG.md` | PROPOSAL | declared choice |
| "Tick and RD are registered, the other native units are PROPOSAL." | `README.md:22-23` | `src/ifp/quantity.py`; `tests/test_quantity.py::test_labels` | PROPOSAL | cited, not checked here |
| "Output: `1 1 [PREDICTION, EXACT]`" | `README.md:47` | `outputs/quickstart.txt`; `examples/quickstart.py` | exact | tested |
| "A Hop value added to a Tick value raises `Hold DIMENSION_MISMATCH`" | `README.md:48` | `tests/test_unit_core_messages.py::test_peer_guard_messages`; `tests/test_cone.py::test_dimension_mismatch` | exact | tested |
| "A float input would give `~1 1 [PREDICTION, FLOAT_APPROX]`" | `README.md:49-50` | `tests/test_unit_semantics.py::test_in_cone_float_input_is_never_labelled_exact` | comparator | tested |
| "count of distinct retained records" | `README.md:69` | `tests/test_quantity.py::test_units_helpers`; `tests/test_unit_core_messages.py::test_units_messages` | exact | tested |
| "count of update steps" | `README.md:70` | `tests/test_unit_semantics.py::test_tick_count_example_from_the_audit`; `outputs/recurrence.txt` | exact | tested |
| "x^2 <= v^2 t^2" | `README.md:71` | `tests/test_cone.py::test_exact_inside_outside`; `tests/test_cone.py::test_prop_cone_matches_fraction_arithmetic`; `tests/test_cone.py::test_rational_v2_no_sqrt` | exact | tested |
| "v^2 t^2 - x^2" | `README.md:72` | `tests/test_cone.py::test_prop_membership_iff_product_nonneg`; `tests/test_cone.py::test_prop_boundary_point` | finite_diagnostic | tested |
| "integer certificate" | `README.md:73` | `tests/test_idm_core.py::test_root_certificate_failure_is_refused`; `tests/test_idm_core.py::test_quantity_unit_is_halved` | exact | tested |
| "multiplicative scale (a product, no offset), per reader" | `README.md:74` | `tests/test_quantity_props.py::test_scale_convert_encloses`; `tests/test_quantity_props.py::test_scale_convert_refuses_other_reader`; `tests/test_quantity_props.py::test_scale_convert_anchor_is_calibration` | finite_diagnostic | tested |
| "Berlekamp-Massey over Q" | `README.md:75` | `tests/test_signal.py::test_a_geometric_order1`; `tests/test_signal.py::test_prop_bm_recovers_random_recurrence`; `tests/test_signal.py::test_c_pell_exact_not_sqrt` | exact | tested |
| "is a declared choice, not a derived value" | `README.md:77-80` | `tests/test_signal.py::test_e_too_short_hold` | PROPOSAL | declared choice |
| "every physical readout except elapsed time" | `README.md:82-84` | `tests/test_physical_readouts.py::test_guards`; `tests/test_physical_readouts.py::test_matched_windows` | finite_diagnostic | tested |
| "Prefixed units (cm, km) and offset units (degC) are refused." | `README.md:88-89` | `tests/test_unit_core_messages.py::test_dimension_signatures_keep_rad_sr_hz_bq_apart`; `tests/test_unit_core_messages.py::test_scale_refuses_unknown_unit_and_point_dimension` | exact | tested |
| "rad, sr and 1 are different" | `README.md:90-91` | `tests/test_unit_semantics.py::test_radian_steradian_hertz_becquerel_cannot_be_mixed`; `tests/test_dimensions.py::test_equal_exponents_are_not_the_same_quantity` | exact | tested |
| "point plus point is refused" | `README.md:92-94` | `tests/test_unit_semantics.py::test_point_arithmetic_is_affine`; `tests/test_unit_semantics.py::test_two_points_cannot_be_added_and_a_point_cannot_be_subtracted_from_a_duration`; `tests/test_unit_semantics.py::test_points_have_no_product_power_scalar_or_negation` | exact | tested |
| "Equality (`==`) across a different dimension, reader or role raises" | `README.md:95` | `tests/test_unit_core_messages.py::test_equality_is_value_equality_that_raises_on_any_mismatch`; `tests/test_quantity_props.py::test_eq_raises_exactly_when_add_raises_or_roles_differ` | finite_diagnostic | tested |
| "a ratio of one clock cannot launder a value into another clock" | `README.md:96-97` | `tests/test_unit_core_messages.py::test_cross_clock_value_cannot_be_built_by_a_dimensionless_product`; `tests/test_quantity_props.py::test_product_refuses_any_reader_mismatch` | finite_diagnostic | tested |
| "any overlap raises" | `README.md:98-100` | `tests/test_units_never_wrong.py::test_equality_of_overlapping_intervals_is_undecidable_like_less_than`; `tests/test_units_never_wrong.py::test_equality_of_intervals_is_decided_when_disjoint_or_a_single_equal_point` | exact | tested |
| "Hashing uses one constant" | `README.md:100-102` | `tests/test_units_never_wrong.py::test_equal_quantities_have_equal_hashes_whatever_the_labels`; `tests/test_units_never_wrong.py::test_a_set_or_dict_lookup_across_readers_and_roles_raises` | exact | tested |
| "A Scale needs a reader, a context, positive bounds and at least one anchor." | `README.md:103` | `tests/test_units_never_wrong.py::test_a_scale_needs_a_calibration_anchor`; `tests/test_units_never_wrong.py::test_a_scale_needs_positive_bounds`; `tests/test_units_never_wrong.py::test_a_scale_is_bound_to_a_reader_and_a_context` | exact | tested |
| "check the declared native dimension and the reader" | `README.md:104-105` | `tests/test_unit_core_messages.py::test_mapping_convert_checks_the_native_dimension_and_the_reader`; `tests/test_quantity.py::test_native_dimension_must_match`; `tests/test_quantity.py::test_reader_and_context_guards` | exact | tested |
| "every converted value has that role" | `README.md:105-106` | `tests/test_quantity.py::test_every_role_comes_out_as_calibration_input`; `tests/test_unit_core_messages.py::test_scale_convert_always_calibration_input_with_label` | exact | tested |
| "only label values; they do not convert anything" | `README.md:107-108` | `tests/test_unit_semantics.py::test_series_time_unit_must_be_a_time`; `tests/test_units_never_wrong.py::test_laplacian_labels_a_difference_as_a_duration_and_carries_its_reader` | exact | known limit |
| "so N*m equals J" | `README.md:109-111` | `tests/test_docs_claims.py::test_known_limit_torque_and_energy_share_one_dimension` | PROPOSAL | known limit |
| "Exact rationals (`Fraction`) are the default and are never rounded." | `README.md:115` | `tests/test_quantity_props.py::test_same_dim_reader_add_is_exact`; `tests/test_quantity_props.py::test_mul_dimension_and_value` | exact | tested |
| "with the check lo^2 <= x < hi^2" | `README.md:116-117` | `tests/test_idm_core.py::test_root_certificate_failure_is_refused`; `tests/test_idm_core.py::test_bounds` | exact | tested |
| "lo goes down and hi goes up" | `README.md:118-119` | `tests/test_quantity_props.py::test_round_outward_contains_and_respects_budget`; `tests/test_quantity.py::test_round_outward` | exact | tested |
| "the result is marked `FLOAT_APPROX`" | `README.md:120-121` | `tests/test_quantity_props.py::test_float_adapter_labels_and_propagates`; `tests/test_messages_rest.py::test_float_adapter_refusals_and_labels` | comparator | tested |
| "Floats, NaN and inf are refused everywhere else." | `README.md:121-122` | `tests/test_quantity_props.py::test_floats_refused_in_exact_constructor`; `tests/test_quantity_props.py::test_nonfinite_refused`; `tests/test_quantity_props.py::test_no_nan_or_inf_in_results` | finite_diagnostic | tested |
| "No pi, e or other irrational constant is used anywhere in the library." | `README.md:123-125` | `tests/test_docs_claims.py::test_no_irrational_constant_or_complex_number_in_the_sources` | exact | tested |
| "certified pi/e bounds are not available; they are OPEN" | `README.md:124-125` | `README.md` | PROPOSAL | open |
| "Retained Matrix Algebra, version 1.0.1, MIT licence" | `README.md:126-128` | `README.md` | comparator | cited, not checked here |
| "NG2 is not public yet and has no DOI." | `README.md:129-131` | `tests/test_signal.py::test_ng2_p4`; `tests/test_signal.py::test_ng2_order_collision_and_zero_seed_and_skew_spoof` | comparator | cited, not checked here |
| "IFP does not implement or verify the claims of either component." | `README.md:132-133` | `outputs/coverage_map.txt`; `tests/test_docs_claims.py::test_no_irrational_constant_or_complex_number_in_the_sources` | exact | known limit |
| "IFP does not assume Lorentz invariance." | `README.md:137-138` | `tests/test_cone.py::test_rational_v2_no_sqrt`; `outputs/coverage_map.txt` | exact | tested |
| "so no square root is needed" | `README.md:142-143` | `tests/test_cone.py::test_rational_v2_no_sqrt` | exact | tested |
| "The cone uses the PROPOSAL Hop axis" | `README.md:143-144` | `tests/test_cone.py::test_exact_inside_outside`; `src/ifp/quantity.py` | PROPOSAL | declared choice |
| "only to show a non-trivial cone" | `README.md:144-146` | `outputs/quickstart.txt` | exact | declared choice |
| "The cone product Q_v = v^2 t^2 - x^2 (finite diagnostic)." | `README.md:147` | `tests/test_cone.py::test_prop_membership_iff_product_nonneg`; `tests/test_cone.py::test_prop_scaling` | finite_diagnostic | tested |
| "They depend on an observer-transform gate that is not derived from the root." | `README.md:151-153` | `src/ifp/physical_readouts.py`; `tests/test_physical_readouts.py::test_guards` | PROPOSAL | not shipped |
| "It never decides pass or fail." | `README.md:157-158` | `tests/test_docs_claims.py::test_borrowed_constructs_use_the_four_declared_classes` | comparator | declared choice |
| "Time dilation and length contraction." | `README.md:163` | `tests/test_physical_readouts.py::test_guards` | PROPOSAL | open |
| "Any physical (SI) light-speed claim." | `README.md:164` | `tests/test_physical_readouts.py::test_counts_not_ticks` | PROPOSAL | open |
| "a position on the Tick axis" | `README.md:172` | `tests/test_unit_semantics.py::test_tick_point_and_delta_are_different_dimensions` | PROPOSAL | tested |
| "one step on the spatial axis" | `README.md:173` | `tests/test_cone.py::test_exact_inside_outside` | PROPOSAL | tested |
| "one count of a clock window" | `README.md:174` | `tests/test_units_never_wrong.py::test_ticks_per_blink_is_a_quantity_in_tick_with_its_reader` | PROPOSAL | tested |
| "an unknown unit string raises `Hold UNIT_NOT_DECLARED` and is never guessed" | `README.md:176-178` | `tests/test_unit_core_messages.py::test_dimension_messages_and_normalisation`; `tests/test_quantity.py::test_parse_refuses_unknown` | exact | tested |
| "carries a calibration input anywhere in its provenance is refused wherever a prediction is required" | `README.md:182-185` | `tests/test_quantity_props.py::test_residual_refuses_calibration_input`; `tests/test_quantity_props.py::test_calibration_provenance_survives_arithmetic`; `tests/test_unit_core_messages.py::test_as_prediction_messages` | finite_diagnostic | tested |
| "No clean demo that predicts a physical quantity ships in this MVP." | `README.md:189` | `outputs/quickstart.txt`; `outputs/recurrence.txt` | PROPOSAL | open |
| "Mass and the other physical readouts are HOLD." | `README.md:190` | `tests/test_physical_readouts.py::test_guards` | finite_diagnostic | tested |
| "SI values are converted from native values by two checked doors only" | `README.md:191-193` | `tests/test_unit_sweep.py::test_every_public_callable_is_classed_exactly_once`; `tests/test_quantity.py::test_quantity_conversion` | finite_diagnostic | tested |
| "must name the reader of its clock" | `README.md:194-195` | `tests/test_units_never_wrong.py::test_a_result_in_an_si_time_unit_needs_a_reader`; `tests/test_units_never_wrong.py::test_a_result_in_tick_needs_a_reader` | exact | tested |
| "answers `False`" | `README.md:197-198` | `tests/test_docs_claims.py::test_a_quantity_in_a_set_of_bare_numbers_answers_false` | exact | tested |
| "a Tick of one clock is never a Tick of another" | `README.md:199` | `tests/test_quantity_props.py::test_clocks_never_mix`; `tests/test_unit_core_messages.py::test_product_reader_must_match_even_for_dimensionless_values` | finite_diagnostic | tested |
| "9 theorems and lemmas, all closed (no `Admitted`, no `Axiom`)": SI_bounds.intersection_membership, SI_bounds.disjoint_bounds_no_scale, SI_feasible.si_row_iff, SI_feasible.si_max_le, SI_feasible.si_le_min, SI_feasible.si_merge_iff, SI_feasible.si_overlap_point, SI_feasible.si_fold_iff, SI_feasible.si_batch_iff | `README.md:200-202` | `coq/SI_bounds.v`; `coq/SI_feasible.v`; `tests/test_docs_claims.py::test_the_coq_files_hold_nine_closed_statements` | exact | tested |
| "The Python code is related to them by tests, not by proof." | `README.md:202-203` | `tests/test_si_feasible.py::test_single`; `tests/test_si_feasible.py::test_batch` | finite_diagnostic | known limit |
| "Each construct is placed in one of four classes" | `README.md:207-210` | `tests/test_docs_claims.py::test_borrowed_constructs_use_the_four_declared_classes` | exact | tested |
| "native values reach a label only through a Scale" | `README.md:214` | `tests/test_unit_core_messages.py::test_scale_convert_always_calibration_input_with_label` | exact | tested |
| "the unit table compares dimensions, so N*m equals J" | `README.md:215` | `tests/test_docs_claims.py::test_known_limit_torque_and_energy_share_one_dimension` | PROPOSAL | known limit |
| "rational endpoints, outward rounding" | `README.md:217` | `tests/test_quantity_props.py::test_interval_ops_enclose_exact`; `tests/test_quantity_props.py::test_interval_power_encloses_exact` | exact | tested |
| "exact algorithm on finite records" | `README.md:218-219` | `tests/test_signal.py::test_d_leading_minor_zero_bm_succeeds_naive_fails`; `tests/test_unit_semantics.py::test_hankel_decode_has_a_unit_and_a_typed_result` | exact | tested |
| "finite weighted sum of differences over a declared graph, exact, no distance calibration" | `README.md:220` | `tests/test_units_never_wrong.py::test_laplacian_sums_every_edge_of_a_node`; `tests/test_core.py::test_laplacian_is_a_typed_result` | exact | tested |
| "not used as a criterion; the graph form above stands alone" | `README.md:221` | `tests/test_docs_claims.py::test_borrowed_constructs_use_the_four_declared_classes` | exact | declared choice |
| "SR/GR Lorentz form" | `README.md:222` | `tests/test_docs_claims.py::test_borrowed_constructs_use_the_four_declared_classes` | comparator | declared choice |
| "takes about 10 to 11 minutes" | `README.md:232-233` | `Makefile`; `outputs/tests.txt` | finite_diagnostic | tested |
| "are listed one by one, with their evidence and tier" | `README.md:237-238` | `tests/test_claims_register.py::test_every_evidence_file_and_test_exists`; `tests/test_claims_register.py::test_every_section_of_the_documents_is_covered_by_a_row` | exact | tested |
| "The source archive differs between builds only in file modification times." | `README.md:240` | `MANIFEST.sha256`; `MANIFEST.in` | exact | cited, not checked here |
| "BSD-3-Clause" | `README.md:263` | `LICENSE`; `LICENSES/BSD-3-Clause.txt`; `REUSE.toml` | exact | declared choice |
| "The last line is `REPRODUCED 7/7`" | `README.md:58-60` | `Makefile`; `scripts/check_reproduced.py`; `tests/test_check_reproduced.py::test_identical_files_are_reproduced`; `tests/test_check_reproduced.py::test_one_changed_byte_fails_and_names_the_file`; `tests/test_check_reproduced.py::test_a_trailing_newline_is_a_difference`; `tests/test_check_reproduced.py::test_a_missing_or_extra_file_fails`; `tests/test_check_reproduced.py::test_the_checker_runs_as_a_program`; `outputs/tests.txt` | exact | tested |
| "is in [docs/FOR_PHYSICISTS.md](docs/FOR_PHYSICISTS.md)" | `README.md:62-63` | `docs/FOR_PHYSICISTS.md`; `tests/test_for_physicists.py::test_the_readme_links_the_document`; `tests/test_for_physicists.py::test_there_is_one_section_per_check` | exact | tested |
| "are handled by Python rather than by a library refusal" | `README.md:246` | `docs/NUMBER_PROTOCOLS.md`; `tests/test_number_protocols_table.py::test_every_row_of_the_table_holds` | finite_diagnostic | known limit |
| "accept an int subclass and use its" | `README.md:247` | `docs/NUMBER_PROTOCOLS.md` | PROPOSAL | known limit |
| "is refused while" | `README.md:248` | `docs/NUMBER_PROTOCOLS.md`; `tests/test_number_protocols_table.py::test_every_row_of_the_table_holds` | finite_diagnostic | known limit |
| "No tests run on Python 3.13." | `README.md:249` | `outputs/tests.txt` | exact | known limit |
| "A dynamics module with an explicit evolution rule and declared parameters." | `README.md:253-258` | `docs/FOR_PHYSICISTS.md` | PROPOSAL | not shipped |
| "The release has no evolution rule" | `docs/FOR_PHYSICISTS.md:54` | `tests/test_for_physicists.py::test_the_evolution_check_states_no_rule_and_writes_no_equation` | PROPOSAL | not shipped |
| "The release has no light-deflection quantity and no orbit" | `docs/FOR_PHYSICISTS.md:67-68` | `tests/test_for_physicists.py::test_the_deflection_check_is_not_in_this_release`; `tests/test_physical_readouts.py::test_guards` | PROPOSAL | not shipped |
| "Long-horizon prediction is outside 0.1.0." | `docs/FOR_PHYSICISTS.md:124-125` | `tests/test_for_physicists.py::test_the_quoted_si_output_is_the_committed_output` | PROPOSAL | known limit |
| "error enclosure [m/s^2]: 0 4/25 m/s^2" | `docs/FOR_PHYSICISTS.md:110` | `outputs/si_interval.txt`; `examples/si_interval.py`; `tests/test_check_reproduced.py::test_the_si_example_matches_its_committed_output`; `tests/test_for_physicists.py::test_the_quoted_si_output_is_the_committed_output`; `tests/test_si.py` | exact | tested |
| "Exact rational computing with native units, reader identities and roles." | `CITATION.cff:14` | `tests/test_quantity.py::test_construct_and_views` | exact | tested |
| "In the tests, mixing units or readers is refused" | `CITATION.cff:15-16` | `tests/test_docs_claims.py::test_the_unit_claim_is_a_tested_finite_diagnostic_with_counts`; `tests/test_quantity_props.py::test_mixed_dim_error_names_both_units` | finite_diagnostic | tested |
| "floats are accepted only through a labelled adapter" | `CITATION.cff:16-17` | `tests/test_quantity_props.py::test_float_adapter_labels_and_propagates`; `tests/test_quantity_props.py::test_floats_refused_in_exact_constructor` | comparator | tested |
| "Not a physical or SI validation." | `CITATION.cff:17` | `outputs/quickstart.txt`; `README.md` | PROPOSAL | known limit |
| "native dimension over RD, Tick, Hop, a reader identity and a role" | `CHANGELOG.md:10` | `tests/test_quantity.py::test_construct_and_views` | exact | tested |
| "Roles MEASURED, CALIBRATION_INPUT (alias CAL), PREDICTION, COMPARATOR." | `CHANGELOG.md:11` | `tests/test_quantity.py::test_every_role_comes_out_as_calibration_input`; `tests/test_quantity_props.py::test_residual_refuses_calibration_input` | exact | tested |
| "outward display rounding and a labelled float adapter" | `CHANGELOG.md:12` | `tests/test_quantity.py::test_round_outward`; `tests/test_quantity_props.py::test_float_adapter_labels_and_propagates` | exact | tested |
| "exact, no square root" | `CHANGELOG.md:13` | `tests/test_cone.py::test_rational_v2_no_sqrt`; `tests/test_cone.py::test_exact_inside_outside` | exact | tested |
| "subtraction and negation" | `CHANGELOG.md:14` | `tests/test_idm_core.py::test_bounds`; `tests/test_quantity_props.py::test_interval_ops_enclose_exact` | exact | tested |
| "Property tests with Hypothesis." | `CHANGELOG.md:15` | `outputs/property_stats.json`; `tests/test_docs_claims.py::test_the_stats_file_lists_every_property_of_the_tests_and_sums_correctly` | finite_diagnostic | tested |
| "A Scale needs a reader, positive bounds and an anchor." | `CHANGELOG.md:16` | `tests/test_units_never_wrong.py::test_a_scale_needs_a_calibration_anchor`; `tests/test_units_never_wrong.py::test_a_scale_needs_positive_bounds`; `tests/test_units_never_wrong.py::test_a_scale_is_bound_to_a_reader_and_a_context` | exact | tested |
| "Equality of overlapping intervals raises; hashing is consistent with it." | `CHANGELOG.md:17` | `tests/test_units_never_wrong.py::test_equality_of_overlapping_intervals_is_undecidable_like_less_than`; `tests/test_units_never_wrong.py::test_equal_quantities_have_equal_hashes_whatever_the_labels` | exact | tested |
| "carries the reader of its clock" | `CHANGELOG.md:18` | `tests/test_units_never_wrong.py::test_a_result_in_tick_needs_a_reader`; `tests/test_units_never_wrong.py::test_a_result_in_an_si_time_unit_needs_a_reader` | exact | tested |
| "A negative squared speed is refused." | `CHANGELOG.md:19` | `tests/test_bare_reflected.py::test_cone_negative_squared_speed_message_is_pinned` | exact | tested |
| "Physical readouts other than elapsed time are HOLD with no source." | `CHANGELOG.md:20` | `tests/test_physical_readouts.py::test_guards` | finite_diagnostic | tested |
| "Every unit or dimension error message names the operation and the units involved." | `CHANGELOG.md:21` | `tests/test_unit_core_messages.py::test_peer_guard_messages`; `tests/test_bare_reflected.py::test_reflected_add_sub_div_name_the_operation_and_the_unit`; `tests/test_number_protocols.py::test_remainder_family_names_the_operation_and_both_sides`; `tests/test_number_protocols.py::test_conversions_name_the_operation_and_the_unit`; `tests/test_number_protocols.py::test_the_truth_value_is_refused_even_for_zero`; `tests/test_number_protocols_table.py::test_every_row_of_the_table_holds` | finite_diagnostic | tested |
| "each with a message that names the unit" | `CHANGELOG.md:22` | `tests/test_number_protocols.py::test_remainder_family_names_the_operation_and_both_sides`; `tests/test_number_protocols.py::test_conversions_name_the_operation_and_the_unit`; `tests/test_number_protocols.py::test_round_is_refused_with_and_without_digits`; `tests/test_number_protocols.py::test_unary_plus_and_invert_are_refused`; `tests/test_number_protocols.py::test_a_format_spec_is_refused_and_the_empty_spec_is_str`; `tests/test_number_protocols.py::test_the_truth_value_is_refused_even_for_zero` | finite_diagnostic | tested |
| "each with a message that names the operation and the unit" | `CHANGELOG.md:23` | `tests/test_number_protocols_table.py::test_every_row_of_the_table_holds`; `tests/test_number_protocols_table.py::test_the_document_is_the_rendered_table`; `tests/test_number_protocols_table.py::test_every_numeric_special_method_is_a_row_and_is_defined_or_falls_back`; `tests/test_number_protocols_table.py::test_every_math_function_is_a_row`; `tests/test_number_protocols_table.py::test_every_operator_function_is_a_row_or_has_a_reason` | finite_diagnostic | tested |
| "ends with `REPRODUCED 7/7`" | `CHANGELOG.md:24` | `tests/test_check_reproduced.py::test_identical_files_are_reproduced`; `tests/test_check_reproduced.py::test_one_changed_byte_fails_and_names_the_file`; `scripts/check_reproduced.py` | exact | tested |
| "modules, and their Coq files, from the first public release" | `CHANGELOG.md:28-29` | `tests/test_claims_register.py::test_the_package_holds_exactly_the_documented_modules` | exact | tested |
| "Exact by default." | `src/ifp/__init__.py:3` | `tests/test_quantity_props.py::test_floats_refused_in_exact_constructor`; `tests/test_quantity_props.py::test_float_adapter_labels_and_propagates` | finite_diagnostic | tested |
| "Not a physical validation release; the public API may change before 1.0." | `src/ifp/__init__.py:8` | `tests/test_physical_readouts.py::test_guards`; `pyproject.toml` | PROPOSAL | known limit |
| "NG2 is not public yet; no DOI is cited." | `src/ifp/_cite.py:1` | `tests/test_signal.py::test_citation_constant` | comparator | cited, not checked here |
| "No square root is taken" | `src/ifp/cone.py:5` | `tests/test_cone.py::test_rational_v2_no_sqrt` | exact | tested |
| "No Coq theorem about the cone ships in this package" | `src/ifp/cone.py:9-10` | `tests/test_docs_claims.py::test_the_coq_files_hold_nine_closed_statements` | exact | known limit |
| "PROPOSAL and are not implemented here" | `src/ifp/cone.py:13-14` | `tests/test_physical_readouts.py::test_guards` | PROPOSAL | not shipped |
| "Their tags keep them apart" | `src/ifp/dimensions.py:9` | `tests/test_dimensions.py::test_equal_exponents_are_not_the_same_quantity`; `tests/test_unit_semantics.py::test_radian_steradian_hertz_becquerel_cannot_be_mixed` | exact | tested |
| "never asserts that two equal dimensions are the same physical quantity" | `src/ifp/dimensions.py:12` | `tests/test_docs_claims.py::test_known_limit_torque_and_energy_share_one_dimension` | PROPOSAL | known limit |
| "refused with ``UNIT_NOT_DECLARED``" | `src/ifp/dimensions.py:14` | `tests/test_unit_core_messages.py::test_scale_refuses_unknown_unit_and_point_dimension` | exact | tested |
| "Exact values are never altered." | `src/ifp/display.py:1` | `tests/test_quantity.py::test_round_outward`; `tests/test_quantity_props.py::test_round_outward_contains_and_respects_budget` | finite_diagnostic | tested |
| "the only door between IEEE floats and the exact core" | `src/ifp/floatio.py:1` | `tests/test_quantity_props.py::test_floats_refused_in_exact_constructor`; `tests/test_quantity_props.py::test_float_adapter_labels_and_propagates` | finite_diagnostic | tested |
| "NaN and infinity are refused at both ends" | `src/ifp/floatio.py:5` | `tests/test_messages_rest.py::test_float_adapter_refusals_and_labels`; `tests/test_quantity_props.py::test_nonfinite_refused` | finite_diagnostic | tested |
| "No silent widening." | `src/ifp/idm_core.py:1` | `tests/test_quantity_props.py::test_interval_ops_enclose_exact`; `tests/test_quantity_props.py::test_interval_power_encloses_exact` | finite_diagnostic | tested |
| "Floats, booleans, NaN and infinity are refused at the door" | `src/ifp/idm_core.py:3-4` | `tests/test_quantity_props.py::test_floats_refused_in_exact_constructor`; `tests/test_quantity_props.py::test_nonfinite_refused` | finite_diagnostic | tested |
| "No float is ever built." | `src/ifp/io.py:3` | `tests/test_signal.py::test_lexeme_exact_and_no_float`; `tests/test_signal.py::test_lexeme_rejects` | exact | tested |
| "Finite graph and weighted retained Laplacian" | `src/ifp/landscape.py:1` | `tests/test_units_never_wrong.py::test_laplacian_sums_every_edge_of_a_node`; `tests/test_core.py::test_laplacian_is_a_typed_result` | exact | tested |
| "Only elapsed time has a bridge, and that bridge is a PROPOSAL." | `src/ifp/physical_readouts.py:3` | `tests/test_physical_readouts.py::test_guards`; `tests/test_physical_readouts.py::test_matched_windows` | PROPOSAL | declared choice |
| "No automatic SI identification." | `src/ifp/physical_readouts.py:1` | `tests/test_physical_readouts.py::test_guards` | exact | tested |
| "never holds a bare number" | `src/ifp/quantity.py:3` | `tests/test_quantity_props.py::test_bare_numbers_refused`; `tests/test_bare_reflected.py::test_sum_is_refused_including_the_bare_zero_start` | finite_diagnostic | tested |
| "can never be used as a ``PREDICTION``" | `src/ifp/quantity.py:12-13` | `tests/test_quantity_props.py::test_residual_refuses_calibration_input`; `tests/test_unit_core_messages.py::test_as_prediction_messages` | finite_diagnostic | tested |
| "count of update steps (a duration, not a second)" | `src/ifp/quantity.py:16` | `tests/test_unit_semantics.py::test_tick_point_and_delta_are_different_dimensions`; `tests/test_unit_semantics.py::test_tick_count_example_from_the_audit` | exact | tested |
| "Every public computation that yields a number reports it as a" | `src/ifp/result.py:3` | `tests/test_unit_sweep.py::test_every_unit_bearing_callable_returns_its_exact_unit`; `tests/test_core.py::test_laplacian_is_a_typed_result` | finite_diagnostic | tested |
| "No default constants or scale." | `src/ifp/si.py:1` | `tests/test_units_never_wrong.py::test_a_scale_needs_a_calibration_anchor`; `tests/test_units_never_wrong.py::test_a_scale_needs_positive_bounds` | exact | tested |
| "pure product ``value * scale``" | `src/ifp/si.py:7` | `tests/test_quantity_props.py::test_scale_convert_encloses`; `tests/test_unit_core_messages.py::test_scale_refuses_unknown_unit_and_point_dimension` | finite_diagnostic | tested |
| "never a fit" | `src/ifp/signal.py:1` | `tests/test_signal.py::test_c_pell_exact_not_sqrt`; `tests/test_signal.py::test_prop_bm_recovers_random_recurrence` | exact | tested |
| "No logarithm, exponential or rate is ever computed from a root." | `src/ifp/signal.py:7-8` | `tests/test_docs_claims.py::test_no_irrational_constant_or_complex_number_in_the_sources`; `tests/test_signal.py::test_c_pell_exact_not_sqrt` | exact | tested |
| "Tick is a count of update steps, not a second." | `src/ifp/units.py:3` | `tests/test_unit_semantics.py::test_tick_count_example_from_the_audit`; `tests/test_units_never_wrong.py::test_ticks_per_blink_is_a_quantity_in_tick_with_its_reader` | exact | tested |
| "Independent re-check of a recurrence result (different code path)" | `src/ifp/verify.py:1` | `tests/test_signal.py::test_verify_receipt_and_rejections`; `tests/test_signal.py::test_prop_verify_rejects_tampered` | finite_diagnostic | tested |
