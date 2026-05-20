# RFC-0004: Adopt Trunk-Based Development

**Author:** Marcus Webb
**Status:** draft
**Created:** 2024-04-10
**Updated:** 2024-04-10

---

## Summary

We should move from our current long-lived feature branching strategy to trunk-based development
(TBD), where engineers integrate to the main branch at least once per day using short-lived
branches and feature flags. This change addresses the merge conflicts, integration lag, and
delayed feedback loops that are our most common source of engineering friction.

---

## Motivation

### The current branching model

We use a modified Gitflow approach: `main` for production, `develop` for integration,
feature branches that live anywhere from two days to six weeks. Releases are cut from `develop`
on a two-week cycle.

This model made sense when we had four engineers and shipped monthly. It does not fit a team
of twelve shipping multiple times per week.

### What is actually happening

Our average feature branch life today is 11 days, measured over the last quarter. Some branches
have lived for 30+ days. Long-lived branches create predictable problems:

**Merge conflicts are a tax on productivity.** When two engineers work on adjacent parts of the
codebase for two weeks and then try to integrate, the merge conflict is not a technical problem -
it is a collaboration problem that became a technical problem because the gap was too wide.
Our last sprint review included three separate engineers mentioning merge conflicts as a blocker
or time sink.

**Integration problems surface too late.** When a branch merges after ten days, any integration
issues - API contract mismatches, shared state conflicts, performance regressions - have ten
days of accumulated work compounding them. Finding and unwinding these issues takes
disproportionate time.

**The build system does not know about future merges.** CI runs against the feature branch in
isolation. The branch passes. The merge to `develop` breaks. This is a systematic flaw in how
we get quality signal.

**The two-week release cycle creates artificial urgency.** Features that are "almost done" get
rushed into the release window. Features that miss the window wait two more weeks. Neither
outcome is good.

### What trunk-based development offers

In TBD, engineers work in branches that live one to two days maximum before merging to main.
Features that are not ready to be visible to users are wrapped in feature flags. The build is
always in a releasable state. Integration happens continuously, not at merge time.

The evidence for TBD's effectiveness is strong. The DORA (DevOps Research and Assessment)
research consistently finds that trunk-based development is among the most significant
predictors of software delivery performance. Teams practicing TBD ship more frequently, have
lower change failure rates, and recover from failures faster.

---

## Detailed Design

### Definition of trunk-based development (as we would practice it)

- All engineers merge to `main` at least once per day
- Feature branches live no longer than two days before merging or being reset
- `main` is always deployable - every commit can go to production
- Features in progress that are not ready for users are behind feature flags
- No `develop` branch - `main` is the only long-lived branch
- Release tags mark what is in production; releases are cut from `main`

### What changes

**Feature branches become short-lived.** The goal is one per day. Two days is the absolute
maximum. If a feature cannot be broken into two-day slices, we have a task decomposition
problem, not a branching problem.

**The develop branch is retired.** After migration, `main` is the only integration point.
We will need to update our branch protection rules, CI configuration, and deployment pipelines.

**Feature flags become required for in-progress work.** This is the key enabler. Work that
is not user-visible behind a flag is safe to merge. We are already proposing to adopt
LaunchDarkly (RFC-0003). TBD and feature flags are complementary; TBD without feature flags
is risky and requires very disciplined task decomposition.

**Deployment frequency increases.** If main is always deployable, we should be deploying
more often - targeting multiple times per week, moving toward continuous deployment. This
requires confidence in our automated test suite and our deployment pipeline.

### Transition plan

TBD adoption cannot be mandated cold. It requires changing how engineers decompose work,
which requires practice and habit formation.

**Phase 1 (Month 1): Education and tooling**
- Run two workshops: "What is TBD and why" and "How to decompose work into small merges"
- Update CI to flag PRs with branch age > 2 days with a warning (not a block, yet)
- Ensure feature flag infrastructure is in place (dependent on RFC-0003 acceptance)
- Document the expected workflow in the engineering handbook

**Phase 2 (Month 2-3): Voluntary adoption by one team**
- Identify one team willing to run an experiment
- That team practices TBD for one full sprint cycle
- Collect data: integration incidents, merge conflict time, deployment frequency
- Retrospective and write-up to share learnings with the org

**Phase 3 (Month 4-5): Broaden adoption**
- Based on Phase 2 results, extend to all teams willing to adopt
- The `develop` branch remains available for teams not yet on TBD
- Platform team updates deployment pipelines to support higher frequency releases

**Phase 4 (Month 6): Full adoption and develop retirement**
- All teams on TBD
- `develop` branch archived
- Branch age enforcement strengthened to a CI warning at 1 day, block at 2 days

### Definition of done for a PR under TBD

Under TBD, every PR should be:
- Mergeable without breaking the build
- Behind a feature flag if it introduces user-visible behavior not ready to ship
- Accompanied by tests that cover the changed behavior
- Reviewed and merged within one business day of opening

This places a higher premium on PR review speed. A PR that sits for three days waiting for
review defeats the purpose. We will need to establish norms around review turnaround.

### What we are not changing

- We keep feature branches. TBD does not mean committing directly to main (except for trivial
  fixes). Short-lived branches give us code review, CI validation, and rollback points.
- We keep our existing code review process and approval requirements.
- We keep release tags. The cadence of customer-visible releases is a separate decision from
  the cadence of merging to main.

---

## Drawbacks

**Requires strong feature flag discipline.** TBD with undisciplined flag usage is worse than
the current model - you end up with incomplete features in production behind flags that nobody
is sure are safe to evaluate. This RFC is explicitly dependent on RFC-0003 being accepted and
well-executed.

**Requires better task decomposition skills.** Not every engineer finds it natural to break
work into one-day increments. This is a teachable skill, but it takes time and coaching.
Some engineers will find the constraint frustrating.

**Higher PR review throughput required.** The model breaks down if PRs sit for two days waiting
for review. We need to strengthen our review culture alongside adopting TBD, which means
engineers need to prioritize reviewing others' code more than they do today.

**Database migrations become more complex.** Long-running schema migrations that are paired
with code changes are harder under TBD because both need to be deployable independently.
We will need to adopt a pattern of expand-contract migrations, which adds steps to the process.

**Not all workflows fit.** Some work - major architectural refactors, library upgrades that
require coordinated changes across many files - does not decompose naturally into daily merges.
We need clear guidance on when it is acceptable to use a longer-lived branch, with explicit
approval and a plan.

---

## Alternatives

### Keep the current model, improve it

We could shorten the expected branch lifetime (target 5 days instead of 11) without adopting
full TBD. This reduces but does not eliminate the integration problems. It also doesn't address
the fundamental issue: our release cadence is coupled to our branching model.

### GitHub Flow (main + short-lived branches, no develop)

GitHub Flow is essentially TBD with a more permissive definition of "short-lived." It eliminates
the `develop` branch but does not specify branch lifetime norms as strictly. This is a reasonable
intermediate step. The risk is that without explicit norms around branch lifetime, we end up
in the same place we are today.

### Ship-it branching (one release branch per release)

Some teams use release branches that branch from main when a release is cut and receive only
bug fixes thereafter. This is more structured than Gitflow for post-release support but does
not address the integration speed problem. Only relevant if we have long-term support
requirements, which we currently do not.

### Gitflow, properly executed

Our current model is often blamed when the real problem is enforcement. Gitflow is a valid
model when its rules are followed. The counterargument: Gitflow's rules include things like
release branches and hotfix branches that add ceremony we do not need. The simplicity of TBD
is a feature, not a bug.

---

## Unresolved Questions

1. **How do we handle database migrations?** Expand-contract is the standard pattern but adds
   operational steps. We need to write this up as a concrete process before Phase 1.

2. **What is the branch age enforcement mechanism?** We mentioned CI warnings at 1 day and
   blocks at 2 days in Phase 4. What is the exact implementation? GitHub Actions? A bot?
   We should spec this before Phase 3.

3. **How do we handle external contribution PRs?** Our open source adjacent projects receive
   PRs from community contributors who cannot be expected to follow our internal process.
   We need a policy for how external PRs are handled differently.

4. **What does "deployable" mean for our monolith?** Our monolith takes 35 minutes to fully
   test. If every commit to main triggers a full test run, we will overload our CI resources.
   We need a strategy: either faster tests, smarter test selection, or a deploy pipeline that
   accepts "tested to the degree we can in 10 minutes."

5. **What is the policy for long-lived branches by exception?** We said "explicit approval and
   a plan" but have not defined who approves or what the plan must contain. Needs a concrete
   policy statement.

---

## References

- [Trunk Based Development](https://trunkbaseddevelopment.com/) - Paul Hammant's reference site
- [Accelerate: The Science of Lean Software and DevOps](https://itrevolution.com/book/accelerate/)
  - Forsgren, Humble, Kim (2018) - the DORA research basis
- [Google's engineering practices: small CLs](https://google.github.io/eng-practices/review/developer/small-cls.html)
- [Expand-contract database migrations](https://www.prismaio.com/dataguide/dev/expand-and-contract-pattern)
- RFC-0003: Implement Feature Flags Using LaunchDarkly (dependency)
