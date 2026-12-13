# Backend runtime inspection — F0013

Backend Developer lane; run `2026-12-11-b713d54f`; canonical product root `/home/gajap/uSandbox/repos/nebula/nebula-insurance-brain`.

Status: inspection only, awaiting root G0/G1 go-ahead. No runtime code, tests, contracts or schemas changed by this lane. No compile, test, lint or scan executed.

The approved runtime delta is confined to the planned existing modules:

1. `brain_ontology.authoring`: permit `qualifiers` in supported term fields; reject declarations on non-predicate terms; enforce unique names and resolvable class `code_of`/entity `range` references in the existing deterministic collector. Schema shape stays Architect-owned.
2. `brain_ontology.compiler`: normalize present qualifier arrays deterministically, omit absent arrays from normalized term content, and expose declared qualifiers in manifest predicate entries. Existing foundation content/digests must remain identical.
3. `brain_domain.fact_slots`: add `QUALIFIER_CODE_UNKNOWN`; extend `QualifierSpec` with optional derived `allowed_codes` (`None` keeps static compatibility, empty set on a declared release class fails closed). Architect confirmed this runtime metadata is not an authored semantic field.
4. `brain_persistence.ontology_releases`: `PredicateRow` already contains authoritative term `normalized`; load code-value term IDs grouped by `code_of` within the same installed recorded release and tenant/KB. No fallback to active release, labels or global code values.
5. `brain_factslots.predicates`: derive `QualifierSpec` values from `normalized.qualifiers` and the scoped code membership. `resolution._parse` rejects a canonical code outside its assigned values after `canonical_qualifiers`, before slot insertion.
6. `brain_factslots.ports.StoredSlot`: add a default empty authoritative qualifier tuple. `brain_persistence.fact_slots.slot` reloads `fact_slot_qualifier` rows; no migration or historical rewrite.
7. `brain_domain.fact_answers` and `brain_factslots.answers`: add `BASIS_QUALIFIER_MISMATCH`; after `parse_answer` (which preserves `BASIS_REQUIRED` and existing money-detail precedence), compare a present money basis with the stored basis qualifier only if the contract declares that qualifier, before returning a canonical value for version insertion. Existing `sys`/`fnd`/legacy paths remain unchanged.

Planned developer proof: valid/unknown/release-specific qualifier codes, distinct basis slots, no-write mismatch refusal and matching commit, missing-basis precedence, no-basis static compatibility; authoring declaration/refusal cases and unchanged foundation compile. Stack-specific commands await healthy application runtime evidence from DevOps.

AR-M1 resolution supplied by Architect: public `basis_qualifier_mismatch` uses the existing `ProblemDetails.code` string mapping. No generated answer enum or new carrier is required.
