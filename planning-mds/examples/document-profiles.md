# Document profiles, declared classification, selection and package completeness (F0014)

Synthetic teaching examples for the F0014 runtime (v0.1A; [ADR-0085](../architecture/decisions/ADR-0085-released-document-profiles-declared-classification-and-package-completeness.md), Proposed). Expected outcomes were authored from the [PRD](../features/archive/F0014-document-profile-model/PRD.md) and stories, not from the implementation. The observed reproduction is `scripts/validation/f0014_profile_cases.py` (F0014-S0008); its receipt is recorded in the feature run's operations evidence. None of these examples is in a frozen holdout, and none is a real document.

## EX-DOCPROF-001 — Document profile

**Definition:** A released, versioned profile that names the classification it matches, the ontology modules it loads, its sections and their interpretation routes, and (for a document profile) an extraction binding or none. A package profile instead names the components a policy package is expected to contain. Profiles are release artifacts of `insurance-documents@1` and are selectable only while that release is active in the knowledge base.

**Worked:** `gl-declarations@1` matches `document_kind = declarations` and `line_of_business = general-liability`, loads `foundation`, `insurance-core`, `general-liability` and `insurance-documents`, has one `TEMPLATE` section and binds `gl-limits-a@1`. Its normalized digest is stable across two validations of the same file.

**Boundary:** A profile with a section routed `OPEN` validates as stored data, but compiling it into a v0.1 release is refused with `ROUTE_NOT_ACTIVATED`, naming F0066's parity gate. Changing a released profile without a new version is refused with `PROFILE_VERSION_CONFLICT`.

**Owners:** [F0014-S0001](../features/archive/F0014-document-profile-model/F0014-S0001-author-and-validate-document-profiles.md), [F0014-S0003](../features/archive/F0014-document-profile-model/F0014-S0003-release-profiles-with-an-exact-ontology-release.md); contract `document-profile-authoring-v1` ([schema](../schemas/document-profile-authoring-v1.schema.json)).

## EX-DOCPROF-002 — Document classification assertion

**Definition:** What the trusted submitter declares about one document version (basis `DECLARED`): document kind, line of business and, for coverage forms and endorsements, the scoped form identifier and edition. It records the executing principal, the attributed operator and the release whose code lists resolved the values. A correction is a new record that supersedes the current one with change reason `corrected` and a rationale.

**Worked:** A synthetic endorsement is declared `insurance.document-kind.endorsement` with form `iso:form-number:EX-ERP-01`, edition `04 13`. Re-submitting the same bytes with the same declaration records nothing new.

**Boundary:** Re-submitting the same bytes as a loss run without a change reason is refused (`CHANGE_REASON_REQUIRED`). With `corrected` and a rationale, the new record supersedes the old one; the old record stays readable with its superseded-by link, and no job is enqueued.

**Owners:** [F0014-S0004](../features/archive/F0014-document-profile-model/F0014-S0004-declare-document-classification-at-intake.md); read contract `document-profile-read-v1` ([schema](../schemas/document-profile-read-v1.schema.json)).

## EX-DOCPROF-003 — Profile selection

**Definition:** The one released profile chosen for a submission from its current classification, in the submission transaction, with the resolved module list, the job mode (`INTERPRET` when the profile has an extraction binding, else `CONTENT_ONLY`) and the job it names. The worker verifies the recorded selection at lease and never reselects.

**Worked:** A casualty loss run declared for workers compensation selects `loss-run-casualty@1` with modules `loss-run`, `loss-run-casualty` and `loss-run-workers-comp`, job mode `CONTENT_ONLY`. Its content is retained with no interpretation run and zero model calls. A property loss run selects `loss-run-property@1` without the workers-comp module.

**Boundary:** A property endorsement matches no released profile: the selection records `NO_PROFILE` and no job is enqueued. A knowledge base with no active release records no classification at all (`NO_ACTIVE_RELEASE`); two matching profiles record `AMBIGUOUS_PROFILE`. No default profile is ever used.

**Owners:** [F0014-S0005](../features/archive/F0014-document-profile-model/F0014-S0005-select-one-released-profile-before-extraction.md); read contract `document-profile-read-v1`.

## EX-DOCPROF-004 — Package completeness

**Definition:** Recorded metadata comparing the components a package profile expects with the members a package contains: `COMPLETE`, `INCOMPLETE` (a known component is missing) or `UNDETERMINED` (a component cannot be decided). Results are append-only and sequenced; reading never recomputes. Completeness is never a fact: a missing component is reported, not asserted.

**Worked:** The EX-OWN-002 package (declarations with an occurrence trigger, form CG 00 01, and a processed forms schedule listing CG 00 01 and EX-ERP-01) is `INCOMPLETE` with EX-ERP-01 named by its scoped identifier. Adding the EX-ERP-01 endorsement makes it `COMPLETE`; correcting that member to a loss run records `INCOMPLETE` again in the correction's transaction, and the `COMPLETE` result stays readable.

**Boundary:** A forms schedule without a `COMPLETE` run leaves the scheduled forms `UNDETERMINED` (`SCHEDULE_NOT_PROCESSED`); two distinct coverage-trigger values across declarations members leave the coverage form `UNDETERMINED` (`COVERAGE_TRIGGER_CONFLICT`), and no trigger is chosen. A package with two members classified declarations, or with no member, is refused. No FactSlot answer, canonical fact or negative coverage fact is written.

**Owners:** [F0014-S0006](../features/archive/F0014-document-profile-model/F0014-S0006-record-expected-versus-received-package-components.md), [EX-OWN-002](source-authority-and-information-state.md#ex-own-002--listed-endorsement-not-supplied); read contract `package-completeness-v1` ([schema](../schemas/package-completeness-v1.schema.json)).
