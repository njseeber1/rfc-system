# RFC-0003: Implement Feature Flags Using LaunchDarkly

**Author:** Sarah Chen
**Status:** review
**Created:** 2024-03-18
**Updated:** 2024-04-02

---

## Summary

We should adopt LaunchDarkly as our feature flag platform to decouple feature releases from
code deployments, enable targeted rollouts, and reduce the risk of large feature launches.
Our current approach - environment variables and hardcoded feature toggles - does not scale
with our product velocity or support the progressive delivery practices we want to adopt.

---

## Motivation

### What we are doing today

Feature flags in our codebase today are a patchwork:

- Environment variables set at deploy time (requires a deployment to change)
- `ENABLE_X` constants committed to configuration files
- Ad hoc checks against user IDs stored in a hardcoded list in `src/config/beta_users.ts`
- One-off database flags managed by whoever needed them at the time

None of these are queryable, auditable, or controllable without a code change or deployment.
When we want to roll back a feature, we redeploy. When we want to give access to a specific
customer, we edit a file and push. This is not sustainable.

### The problem this creates

Our last three major feature launches all followed the same pattern: merge everything at once,
deploy to staging, do a big-bang release on a scheduled date. Big-bang releases are high-risk.
When something goes wrong (and something always does), the blast radius is all users at once.

The feature we shipped in November - the new reporting dashboard - had a performance regression
that was not caught in testing because our test data did not reflect the query patterns of our
largest customers. We knew within twenty minutes of release but spent two hours coordinating a
rollback. With feature flags, we could have caught this during a controlled rollout to 5% of
users and disabled the flag in seconds.

We also have no ability today to give a specific customer access to a feature before general
availability. This is an increasingly common request from enterprise accounts and from our sales
team doing demos. We currently handle this with one-off database tweaks that are not tracked
anywhere.

### Why LaunchDarkly specifically

LaunchDarkly is the category leader for good reasons: robust SDK support for all of our target
platforms (React, Python, Node.js), sophisticated targeting rules, a strong audit log, and a
feature flag lifecycle management UI that non-engineers can use.

The alternative of building our own flag system was evaluated and rejected (see Alternatives).
LaunchDarkly's cost is justified by the build vs. buy calculus and by the reliability
requirements for flag delivery.

---

## Detailed Design

### SDK integration

LaunchDarkly provides SDKs for all of our current stacks:
- React frontend: `launchdarkly-react-client-sdk`
- Python backend services: `launchdarkly-server-sdk`
- Node.js services: `launchdarkly-node-server-sdk`

Each environment (development, staging, production) gets its own LaunchDarkly environment
with separate SDK keys. Flags default to off in all environments and must be explicitly enabled.

### Flag taxonomy

All flag keys will follow a consistent naming convention:

```
<domain>.<feature>.<variation>

Examples:
  reporting.new-dashboard.enabled
  billing.annual-plans.visible
  onboarding.guided-tour.variant   (for A/B tests)
```

Flags will be documented with:
- Description: what it controls
- Owner: team responsible
- Expiry date: when it should be cleaned up (required for temporary flags)
- Default value: what happens when LaunchDarkly is unreachable

### User context

LaunchDarkly's targeting is based on a "context" object we pass with each flag evaluation.
We will establish a standard context shape:

```typescript
interface LDContext {
  kind: "user";
  key: string;           // user ID
  email: string;
  plan: "free" | "pro" | "enterprise";
  organizationId: string;
  organizationName: string;
  createdAt: string;     // ISO date - enables age-based targeting
}
```

This context enables targeting rules like "enable for all enterprise users" or "enable for
users created after 2024-01-01" without code changes.

### Progressive rollout process

The standard rollout process for a new feature:

1. Implement behind a flag (default off)
2. Enable for internal users (targeting by email domain)
3. Enable for beta program users (targeting by `betaAccess: true` attribute)
4. Percentage rollout: 5% -> 25% -> 50% -> 100%
5. Remove flag from code and LaunchDarkly once 100% and stable

Step 5 is mandatory. We will track flag cleanup as part of quarterly tech debt review.

### SDK initialization and resilience

LaunchDarkly SDKs cache the last known flag values and serve from cache when the LaunchDarkly
service is unreachable. We will configure a local fallback for all flags so the application
degrades gracefully:

```typescript
const defaultFlags = {
  "reporting.new-dashboard.enabled": false,
  // ... all flags with their safe defaults
};
```

Applications should not fail to start or serve requests if LaunchDarkly is unavailable.

### Access control

LaunchDarkly access will be managed via our SSO (Google Workspace). Roles:
- **Engineer:** Can create flags, modify targeting rules in non-production environments
- **Senior Engineer / Team Lead:** Can modify production targeting rules
- **On-call Engineer:** Can disable any production flag (kill switch)
- **Product / Design:** Read-only access to flag state and targeting

---

## Drawbacks

**Cost.** LaunchDarkly's Business plan is approximately $300/month at our current scale. This
is real money. It needs to be budgeted explicitly.

**New operational dependency.** Our feature delivery now has a dependency on LaunchDarkly's
availability. Their SLA is 99.99%, and the SDK's caching behavior provides protection, but
this is a new external dependency to manage.

**Flag sprawl without discipline.** Feature flag systems accumulate technical debt quickly if
teams do not remove flags after launch. We need process enforcement (quarterly cleanup, expiry
dates) or we will end up with hundreds of undocumented flags whose owners have left the company.

**Complexity in testing.** Every feature behind a flag potentially doubles the test matrix.
Testing discipline requires teams to test both the flag-on and flag-off paths. This adds
testing overhead.

**Learning curve.** LaunchDarkly's targeting rule system is powerful and has edge cases.
Engineers need to understand boolean flags vs. multivariate flags, bucketing consistency,
and the evaluation order for targeting rules.

---

## Alternatives

### Build an in-house feature flag system

We built a proof of concept using PostgreSQL as the backing store and a simple REST API for
flag evaluation. It works, but:

- We would own the reliability of flag delivery (LaunchDarkly has purpose-built infrastructure
  for this, including edge delivery for low-latency evaluation)
- No UI for non-engineers
- No audit log
- No SDK for client-side evaluation with streaming updates
- Estimated 3-4 weeks of engineering time to build to feature parity, then ongoing maintenance

The build vs. buy math does not favor building here.

### Unleash (open source)

Unleash is a strong open-source feature flag system. Self-hosting adds operational complexity
(we are trying to reduce, not increase, self-managed infrastructure after the Jenkins migration).
Unleash Cloud is an option and is less expensive than LaunchDarkly. The SDK ecosystem and
advanced targeting capabilities are less mature. Worth revisiting if LaunchDarkly's pricing
becomes a constraint.

### Configcat

ConfigCat is a simpler, more affordable flag service. Targeting capabilities are more limited
and the SDK ecosystem is smaller. A reasonable choice for teams earlier in their feature flag
journey. We are at a scale where LaunchDarkly's more sophisticated targeting justifies the
premium.

### Stick with environment variables

This solves none of the problems described in the Motivation section. Not viable.

---

## Unresolved Questions

1. **Who owns the LaunchDarkly account?** Engineering? Platform team? The on-call rotation?
   We need a clear owner before we go live.

2. **How do we handle flags in mobile apps?** Mobile has a slower release cycle than web.
   Flags in a mobile app released to the App Store cannot be removed on our schedule.
   LaunchDarkly's mobile SDKs work, but we need a mobile-specific flag lifecycle policy.

3. **Do we expose flag state to our data warehouse?** For A/B testing analysis, we need to
   know which variant a user saw. LaunchDarkly supports experiment analysis but it is an
   add-on cost. The alternative is emitting flag evaluation events to Segment ourselves.

4. **What is the rollback plan if LaunchDarkly is unsuitable after six months?** We should
   define the exit criteria and migration path before we are locked in. This is worth a brief
   written agreement before we sign the contract.

---

## References

- [LaunchDarkly documentation](https://docs.launchdarkly.com/)
- [Martin Fowler - Feature Toggles](https://martinfowler.com/articles/feature-toggles.html)
- [Progressive delivery principles](https://www.split.io/blog/progressive-delivery/)
- November reporting dashboard incident post-mortem: INC-3847
- Internal proof-of-concept repository: `eng/feature-flags-poc`
