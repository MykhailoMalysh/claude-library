# Epic example (trimmed from EPMPMVISDA-133, "Evaluation Pipeline")

A reference for epic structure until `pm-create-epic` exists. Business rules stated as plain, testable sentences are what tickets build their Success Criteria from.

```
h2. Purpose and release scope
{What is built and for whom, in 2-3 sentences.}
V1 evaluates extraction against frozen parsed content. Classification, scheduling,
automated promotion and CI/CD release gates are outside v1.

h2. Design reference and review
{Figma link; UX story key.}

h2. Architecture and data ownership
||Component||Responsibility||
|Lakebase|Set membership, revision history, run requests and status, summary metrics.|
|Unity Catalog Volume|Frozen document files and parsed content; immutable manifests.|
|Lakeflow Job|Asynchronous extraction and scoring outside the app request lifecycle.|
|MLflow experiment|Detailed scores, expected-versus-actual values, traces, comparisons.|

h2. Golden-set lifecycle (business rules)
* One curated set per document type. Only completed versions of that type are eligible.
* A member becomes ready only after its copy succeeds. Reject duplicate enrollment of the same source version.
* Editing or deleting the source does not change the copy. Refresh is explicit and creates a new revision.
* Candidate fields lacking an expected answer block the run.

h2. Evaluation execution
* Draft evaluation never saves the active document type.
* Persist requests before dispatch; the app run ID is the Jobs idempotency token.
* Distinguish completed-with-mismatches, partial, failed and cancelled runs. Mismatches are advisory.

h2. App and API contract
Run submission returns HTTP 202 and an app run ID; retries are idempotent.

h2. Authorization and deployment prerequisites
Type managers curate and run evaluations. App authorization does not secure direct MLflow access.

h2. Delivery and dependencies
{Order of work and what enables what.}

h2. Jira delivery map
||Issue||Deliverable||Prerequisites||Scope||
|KEY-1|Platform: provision resources|None|V1|
|KEY-2|BE: curate golden sets|KEY-1|V1|

h2. Technical references
{External docs.}
```
