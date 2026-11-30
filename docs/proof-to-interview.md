# Proof-to-interview preparation template

This template turns statements supported by a public project into a fictional
interview rehearsal. It is a local, synthetic exercise—not a candidate profile,
application package, or claim of work on the linked project. Start from the
public-safe example in
[`examples/fictional-proof.json`](../examples/fictional-proof.json), then keep
the same evidence and authority boundaries when adapting it.

## Argus holds and safety boundary

This exercise does not change operational authority. All Argus gates remain
closed:

| Gate | Required state | What remains out of scope |
| --- | --- | --- |
| Search | `held` | Job discovery, scouting, crawling, and posting collection |
| Preparation | `held` | Real-person or role-specific packages, CV ingestion, and resume processing |
| Apply | `held` | Recipients, outreach, messages, schedules, submissions, and applications |

Use fictional people, roles, experience, and answers. Evidence may come only
from public project links. Do not paste a CV, contact detail, private repository
content, application history, owner note, credential, or non-public log into the
exercise. Reading and drafting stay offline; the template defines no browser,
crawler, scheduler, messaging, recipient, or submission action.

## Evidence record

Create the record in this order so each interview statement remains traceable.

1. **Declare the exercise.** Set `exercise.fictional`, the candidate's
   `fictional` marker, and the target role's `status` to `true`, `true`, and
   `fictional`, respectively. The name and role must not identify a real person
   or opening.
2. **Keep every hold closed.** Record `search`, `preparation`, and `apply` as
   `held`. Each effect boundary in the example remains `prohibited`.
3. **Register public evidence.** Give each public project link a stable local
   source ID, a human-readable locator, and small assertions that say exactly
   what the source supports. When the public file is present in the repository,
   record its relative `snapshot_path` and `snapshot_sha256` so review can use
   the same bytes without a network request. Copy the shortest supporting text
   into `snapshot_evidence`; the verifier checks it against the independently
   pinned snapshot rather than trusting the assertion and metric to corroborate
   one another. A link proves only the reviewed assertion; it does not prove
   authorship or employment.
4. **Write one proof item at a time.** Mark the role `fictional`, describe the
   relationship as `public_source_reviewer`, and keep
   `claimed_contribution: false`. Link the achievement to one or more registered
   source assertions and include its limitation.
5. **Copy metrics exactly.** A number is allowed only when the referenced
   assertion records the same value and unit. Label it `source_reported`; never
   present a project metric as the fictional candidate's result.
6. **Draft the interview answer.** Say that the exercise is fictional, attribute
   facts to the source, state the reviewer relationship, and distinguish a
   proposed approach from completed work.

The source-reference format is `<source-id>#<assertion-id>`. For example,
`career-ops-readme#bounded-throughput` points to one assertion nested under the
`career-ops-readme` source record.

## Interview card

Use this card for each `proof_items` entry:

| Field | Required content |
| --- | --- |
| `role` | Fictional label and status, public-source-reviewer relationship, no claimed contribution |
| `achievement` | Narrow fictional exercise statement, evidence references, and an explicit limitation |
| `metrics` | Only exact source-reported value/unit pairs; an empty list is valid |
| `interview.prompt` | A general skills question, not text copied from a live job posting |
| `interview.answer` | Fictional framing, source attribution, role limitation, and proposed reasoning |
| `interview.follow_up` | A question that explores trade-offs without inventing experience |

A useful answer can explain what the public design demonstrates, how the
fictional candidate would reason about it, and what would need verification in a
real environment. It cannot turn observation into ownership.

## Refusal controls

Refuse the item rather than polishing it when any of these controls fires:

- **Unsupported achievement:** the achievement has no registered source
  assertion, or the linked assertion does not support the statement. Add valid
  public evidence, narrow the statement, or omit it.
- **Fabricated metric:** a value or unit differs from its registered assertion,
  is estimated, or is attributed to the fictional candidate. Copy the exact
  source-reported pair or remove the metric.
- **Mislabeled role:** a fictional role is presented as actual, or a public
  reader is labeled as an author, maintainer, employee, or contributor. Restore
  the fictional reviewer label; do not infer a relationship from a project
  link.
- **Effect request:** the record adds a crawl, schedule, recipient, message,
  outreach step, submission, or application action. Remove the action and keep
  the Argus holds closed.
- **Private or personal input:** the exercise depends on a real CV, personal
  data, private source, or credential. Do not ingest it into this template.

Passing these controls means only that the synthetic exercise is internally
traceable. It does not verify the linked project's runtime behavior, establish a
real person's experience, release an Argus hold, or authorize contact or an
application.

### Manual semantic review remains required

The offline verifier is a regression guard for the included fictional example,
not a general natural-language fact checker. It pins the approved public source,
source assertions, exercise ID and notice, fictional display name and role,
achievement wording, and interview card to the reviewed README snapshot. Every
object in the example has a closed set of allowed fields. The verifier therefore
rejects extra fields and altered free text—even when an unfamiliar field name
evades the action-key denylist or the text retains a valid reference—until a
human reviewer compares the proposal with the public source and deliberately
updates the independent evidence contract.

Never treat a passing URL, digest, disclaimer keyword, or source reference as
semantic review. In particular, a claim of deployment, operation, authorship,
maintenance, employment, or contribution needs direct public support and must
remain refused when this exercise has none. Changing an assertion and its metric
together is not evidence.

## Offline verification

From the repository root, run:

```bash
python -B -m unittest discover -s tests -p test_proof_template.py
```

The tests load the example without network access, independently match its
assertions to the pinned README text, and accept the reviewed fictional record.
Regression cases refuse a paired assertion/metric mutation, a loopback source,
an unsupported deployment claim, a maintainer-ownership claim that keeps the
original disclaimers, unreviewed fields at every record level, and changes to
the exercise notice or identity prose. The tests also exercise the three base
claim refusals and confirm that the holds and no-effect boundary stay closed.
Novel prose still requires the manual semantic review above.
