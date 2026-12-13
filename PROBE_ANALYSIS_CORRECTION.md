# Report distinct candidate failure types

The frozen diagnostic collector completed both registered eight-cell collections. Its first checker failed because it required every failed cell, including candidate failures, to have the original unresolved-traffic assertion and rate/fragment witness. That was a reporting error: Amendment 02 explicitly allows other failure mechanisms and does not promise a complete repair.

The original checker and its failure log remain unchanged. `check_probe_v2.py` preserves the original witness requirements for original-diagnostic cells, verifies committed candidate prefixes, records candidate native panic messages separately, and applies the full schema-corrected validator to completed candidate cells. It also checks monotone service/loss, decoded membership/counts, unique groups and nonnegative fragment lengths in partial prefixes. No input, binary, policy, collected record, completion criterion or primary outcome definition is changed. No additional collection is run for this reporting correction.

Both diagnostic collections agree exactly on native traces, pre-commit inputs, network actions and every non-timing CSV field. The original traced binary and frozen files remain unchanged. The original-diagnostic prefixes match the original study's recorded heuristic prefixes.

The observed rate/fragment mismatch at the first failed action is 2 normalized units for C10 and 4 for C40, in both buffer settings. The source-aligned candidate completes both B40 settings. The B5 candidate settings stop after 67 and 75 committed steps with native rational-arithmetic `denominator == 0` panics. The cause of those later arithmetic failures has not been established; this is not a complete repair or a claim about the full video pipeline.

The registered diagnostic completion count is therefore 2/4 candidate versus 0/4 original cells. The original payload primary stays undefined. Amendment 02's condition for a complete candidate-versus-minimax payload comparison is not met; no such paired aggregate or overlaid performance comparison is produced.
