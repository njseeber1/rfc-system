# RFC-0001: Adopt TypeScript for All New Frontend Projects

**Author:** Nick Seeber
**Status:** accepted
**Created:** 2024-01-15
**Updated:** 2024-02-08

---

## Summary

We should require TypeScript for all new frontend projects and establish a timeline for migrating
existing JavaScript codebases. The productivity gains from static typing outweigh the onboarding
cost, and our team has grown to a size where untyped JavaScript creates meaningful coordination
overhead.

---

## Motivation

Our frontend codebase has grown from two engineers to eleven over the past eighteen months. At two
engineers, the team held the full system in their heads. Implicit contracts between modules worked
because the people who wrote the code also consumed it. That no longer holds.

In the last quarter, we had three production incidents directly traceable to runtime type errors
that static analysis would have caught at build time. Two of those involved API response shapes
changing without corresponding updates to the consumers. One involved a function receiving `null`
where it expected a string, causing a cascade failure in our checkout flow.

Beyond incidents, onboarding now takes longer than it should. New engineers spend a significant
portion of their first weeks understanding the shape of data flowing through the application -
knowledge that TypeScript would encode directly in the code.

We also have concrete team interest: seven of eleven frontend engineers have asked about TypeScript
adoption in our most recent engineering survey. Staying on untyped JavaScript is a retention risk
with senior engineers who have come from typed environments and prefer them.

The timing is right. Our current major roadmap initiative (the dashboard rewrite) gives us a clean
starting point. We can establish the pattern with a significant, high-visibility project rather than
asking for adoption on a small side feature.

---

## Detailed Design

### Scope

This RFC covers:
- TypeScript as the required language for all new frontend projects starting Q2 2024
- A migration plan for our three active JavaScript frontend services
- Shared tsconfig standards to ensure consistency across projects
- Tooling updates to CI/CD pipelines

This RFC does not cover:
- Backend TypeScript (Node.js services are a separate decision)
- Mobile (React Native is already partially typed)

### Compiler Configuration

All new projects will start from a shared base `tsconfig.json` maintained in our internal tooling
repository. The key settings:

```json
{
  "compilerOptions": {
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "exactOptionalPropertyTypes": true,
    "noImplicitReturns": true,
    "noFallthroughCasesInSwitch": true,
    "target": "ES2020",
    "lib": ["ES2020", "DOM"],
    "module": "ESNext",
    "moduleResolution": "bundler"
  }
}
```

We start with `strict: true`. There is a temptation to start permissive and tighten later - this
approach consistently fails. Teams ship code against the lenient config, accruing type debt before
the project is a month old. Starting strict is painful for two weeks and then it is not.

### Migration Plan for Existing Projects

Three JavaScript frontends require migration: the main app, the admin dashboard, and the marketing
site.

**Phase 1 (Q2 2024):** New projects only. Dashboard rewrite starts in TypeScript.

**Phase 2 (Q3 2024):** Admin dashboard migration. This is our smallest frontend (~8,000 lines)
and the team who owns it is enthusiastic. Good choice for the first migration.

**Phase 3 (Q4 2024 - Q1 2025):** Main app migration. This is our largest codebase and requires
the most careful planning. We will migrate module by module, using `// @ts-check` with JSDoc
as an intermediate step where needed.

**Phase 4 (Q1 2025):** Marketing site. Lowest risk, lowest priority - this is mostly static
content with minimal logic.

Migration does not mean rewriting logic. It means adding types to existing code. We will use
`ts-migrate` to generate an initial typed version and then tighten from there.

### CI/CD Updates

TypeScript compilation (`tsc --noEmit`) will be added as a required CI step for all frontend
projects. Type errors block merge. This is non-negotiable - an optional type check is not a type
check.

### Training and Support

We will run two internal sessions:
1. TypeScript fundamentals for engineers coming from JavaScript
2. Advanced patterns (generics, conditional types, utility types) for engineers who want to go
   deeper

Senior engineers comfortable with TypeScript will be designated as go-to resources during the
transition. Questions should go to the #typescript channel in Slack before paging someone directly.

---

## Drawbacks

**Short-term velocity reduction.** Engineers unfamiliar with TypeScript will write slower for a
few weeks. We estimate 10-15% slower throughput for new TypeScript engineers for approximately
one sprint. This is a real cost, and it is worth paying.

**Type gymnastics for complex generics.** Some patterns that are trivial in JavaScript require
significant type machinery to express correctly in TypeScript. We have already seen this with our
API response normalization layer. The correct answer here is usually to simplify the abstraction,
not to fight the type system - but it requires judgment.

**Library typing gaps.** Some of our third-party dependencies have incomplete or incorrect type
definitions. We will need to maintain local `d.ts` overrides for some packages, at least until
upstream improves.

**Compile time.** TypeScript adds a compile step. For our current project sizes this is measured
in seconds, not minutes. We will re-evaluate if this becomes meaningful.

---

## Alternatives

### Continue with JavaScript, add JSDoc types

JSDoc provides type annotations without the TypeScript toolchain. The tooling story is weaker,
the editor support is inferior, and the enforcement at build time is harder to configure. JSDoc is
a reasonable solution for projects that cannot adopt TypeScript for other reasons. We do not have
those constraints.

### Flow

Flow is Meta's answer to the same problem TypeScript solves. The ecosystem is smaller, the
community momentum is clearly behind TypeScript, and a significant portion of our third-party
dependencies ship TypeScript types but not Flow types. TypeScript is the right choice for 2024.

### Runtime type checking (io-ts, Zod, etc.)

Runtime type validation libraries like Zod are complementary to TypeScript, not an alternative.
We should use Zod (or similar) at system boundaries - API responses, form inputs, URL params -
regardless of this decision. They solve a different problem.

### Do nothing

Acceptable if the team were smaller or more stable. Given our growth trajectory and the incidents
described above, this is no longer a reasonable position.

---

## Unresolved Questions

1. Do we require type coverage minimums, or do we trust strict mode to enforce sufficient typing?
   - Recommendation: trust strict mode. Coverage tooling adds overhead and encourages gaming the
     metric rather than writing good types.

2. How do we handle third-party packages with no types available on DefinitelyTyped?
   - Resolution: declare module shims in a shared `types/` directory within each project.
     Document the process in our engineering handbook.

3. Should we adopt a consistent style guide for TypeScript idioms (e.g., `interface` vs `type`)?
   - Recommendation: Yes. We will publish a lightweight guide alongside the shared tsconfig.

---

## References

- [TypeScript Handbook](https://www.typescriptlang.org/docs/handbook/intro.html)
- [ts-migrate](https://github.com/airbnb/ts-migrate) - Airbnb's migration tool
- [Matt Pocock's TypeScript tutorials](https://www.totaltypescript.com/)
- Internal incident post-mortems: INC-2847, INC-2901, INC-3012
