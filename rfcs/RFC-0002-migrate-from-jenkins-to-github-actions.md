# RFC-0002: Migrate from Jenkins to GitHub Actions

**Author:** Nick Seeber
**Status:** accepted
**Created:** 2024-02-12
**Updated:** 2024-03-01

---

## Summary

We should migrate our CI/CD pipelines from a self-hosted Jenkins cluster to GitHub Actions.
Jenkins has served us well, but the operational burden of maintaining the infrastructure now
costs more than the flexibility it provides. GitHub Actions gives us managed infrastructure,
native integration with our source control, and a marketplace of reusable workflows that
reduces the effort of building and maintaining pipelines.

---

## Motivation

### The Jenkins situation today

Our Jenkins setup consists of three controller nodes and a fleet of eight self-managed build
agents running on EC2. Managing this infrastructure falls primarily on two senior engineers
who would rather be building product. In the last twelve months, unplanned Jenkins downtime
caused CI outages totaling roughly 14 hours of blocked engineer time. We also spend
approximately three days of engineering time per month on Jenkins upgrades, plugin compatibility
issues, and capacity tuning.

The plugin ecosystem is the most acute pain point. Jenkins has over 1,800 plugins, and keeping
them compatible with each other and with the controller version is a genuine reliability hazard.
Twice in the past year we had a plugin update break builds across all projects, requiring
emergency rollbacks.

### Why now

We moved our source control to GitHub eighteen months ago. Our Jenkins setup predates that move
and was originally designed to work with our former Bitbucket setup. We are maintaining
significant integration plumbing (webhooks, credential sync, branch detection) that GitHub
Actions eliminates by design.

Additionally, our engineering team has nearly doubled. New engineers joining the team are
predominantly familiar with GitHub Actions and unfamiliar with Jenkins. Training time and the
cognitive overhead of an unfamiliar system are real costs.

### What we want from a CI/CD system

1. Zero infrastructure to manage for standard build workloads
2. Native GitHub integration for pull request status, branch protection, and OIDC authentication
   to AWS
3. Secrets management that does not require a separate tool
4. Parallelism and matrix builds without manual agent provisioning
5. Reusable workflow components to share logic across repositories

GitHub Actions satisfies all five. Jenkins satisfies three with significant effort.

---

## Detailed Design

### Migration strategy

We will migrate project-by-project over a twelve-week period. No "big bang" cutover. Jenkins
remains operational throughout and is decommissioned only after all pipelines are verified
running in GitHub Actions.

Priority order for migration:
1. New projects (no migration cost - start in GitHub Actions immediately)
2. Frontend projects (simpler pipelines, good test bed)
3. Backend services by team, starting with the teams who are most eager
4. The monolith last (most complex, requires most careful planning)

### Workflow structure

Each repository will contain a `.github/workflows/` directory with workflows following this
standard structure:

```
.github/workflows/
  ci.yml          # Pull request checks: lint, test, build
  deploy-stg.yml  # Deploy to staging on merge to main
  deploy-prd.yml  # Deploy to production (manual trigger or tag)
  release.yml     # Version tagging and changelog (optional, per-repo)
```

We will publish shared reusable workflows in an internal `eng-workflows` repository. Teams
reference these rather than copy-pasting job definitions. This is the single most important
structural decision - without shared workflows, we will end up with 30 slightly different
versions of the same pipeline logic.

### Compute

GitHub-hosted runners (ubuntu-latest) will handle the majority of our workloads. We have
validated that build times on GitHub-hosted runners are comparable to our current EC2 agents
for all but two of our projects.

The two exceptions are our mobile build (React Native, requires macOS) and our data pipeline
tests (memory-intensive, requires more RAM than the standard GitHub runner). For these, we
will use self-hosted runners registered with GitHub Actions. This is a much lighter operational
footprint than our current Jenkins setup - no controller to manage, runners simply connect
outbound to GitHub.

### Secrets management

GitHub Actions secrets (repository-level and organization-level) will replace the Jenkins
Credentials Store. For our AWS deployments, we will use OIDC federation rather than long-lived
IAM access keys. This eliminates an entire class of credential rotation work and is materially
more secure.

Environment secrets in GitHub Actions provide the staging/production separation we currently
achieve via Jenkins folder-level credentials.

### Rollout timeline

- Week 1-2: Publish shared reusable workflows in `eng-workflows`. Write internal docs.
- Week 3-6: Migrate frontend projects. Teams do their own migration with support available.
- Week 7-10: Migrate backend services.
- Week 11-12: Migrate the monolith. Parallel run with Jenkins for two weeks.
- Week 13: Decommission Jenkins.

### Cost

GitHub Actions is included in our GitHub Teams plan for 3,000 minutes/month free, then
$0.008/minute for Linux runners. Our current monthly build minutes average approximately
18,000 minutes across all projects. Estimated additional cost: ~$120/month.

Current EC2 cost for Jenkins agents: ~$340/month.
Jenkins controller nodes: ~$180/month.
Net savings: approximately $400/month, plus recaptured engineering time.

---

## Drawbacks

**Loss of Jenkins-specific capabilities.** Jenkins has plugins for things GitHub Actions does
not easily support - particularly certain types of parameterized builds and complex pipeline
visualizations. We will need to evaluate whether any current Jenkins capabilities are truly
load-bearing before decommissioning.

**GitHub vendor dependency.** Moving CI/CD to GitHub deepens our reliance on a single vendor.
We already depend on GitHub for source control; this is an incremental rather than new risk.
That said, it is worth noting.

**Self-hosted runner operational burden.** We are not eliminating all infrastructure management -
we are reducing it. The two self-hosted runner workloads still need maintenance.

**Learning curve.** GitHub Actions YAML has its own quirks. Expressions, contexts, and the
distinction between workflow/job/step-level configurations have surprised engineers coming from
Jenkins Groovy pipelines. The learning curve is shorter, but it exists.

---

## Alternatives

### Stay on Jenkins, invest in better maintenance

We could dedicate an engineer to Jenkins improvement - better plugin management, Kubernetes-based
dynamic agents, improved monitoring. This has been discussed twice in the past year and not
pursued, which suggests the team's appetite for Jenkins investment is low. The opportunity cost
of assigning an engineer to Jenkins maintenance is also real.

### CircleCI

CircleCI is a mature CI/CD SaaS with a strong feature set. The primary reasons to prefer
GitHub Actions over CircleCI are native GitHub integration and cost. For our usage pattern,
CircleCI pricing is approximately 2x GitHub Actions. The integration with GitHub Pull Requests,
OIDC to AWS, and our existing GitHub organization management tips the decision to GitHub Actions.

### BuildKite

BuildKite is an excellent system for large-scale CI with self-hosted agents. It is the right
answer for teams that need maximum control over their build environment. We do not need that
level of control, and the managed runner option in GitHub Actions eliminates most of the
infrastructure work that makes BuildKite attractive. BuildKite would be worth revisiting if we
outgrow GitHub Actions.

### GitLab CI

Not applicable - we are committed to GitHub for source control and have no plans to change that.

---

## Unresolved Questions

1. How do we handle secrets that currently exist only in Jenkins and are owned by teams who may
   not know what they are? - We need a secrets audit before migration begins.

2. Will GitHub Actions runner concurrency limits affect our peak build periods (Monday mornings,
   before major releases)? - We need to run a capacity test.

3. What is our disaster recovery posture if GitHub is unavailable? - We should document this
   and confirm leadership accepts the risk. Most teams cannot ship without GitHub today regardless,
   so this may be moot.

---

## References

- [GitHub Actions documentation](https://docs.github.com/en/actions)
- [Reusable workflows](https://docs.github.com/en/actions/sharing-automations/reusing-workflows)
- [OIDC with AWS](https://docs.github.com/en/actions/security-for-github-actions/security-hardening-your-deployments/configuring-openid-connect-in-amazon-web-services)
- Jenkins downtime incidents: OPS-441, OPS-509, OPS-588, OPS-621
- Engineering survey Q4 2023 results (internal link)
