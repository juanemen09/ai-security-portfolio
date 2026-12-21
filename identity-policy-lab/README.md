# Identity Policy Lab

Answers "who can actually do what, and why?" over a small, fictitious identity model, and
shows a least-privilege fix that removes excess access without breaking legitimate access.

Inspired by the topics in Game of Active Directory (identities, nested groups, trusts),
but it is a simplified Python model, not an AD emulator. No directory, network, Windows
or GOAD involved; no offensive technique is reproduced.

## Run
    python identity-policy-lab/identity_lab.py identity-policy-lab/fixtures/before.json
    python -m unittest discover -s identity-policy-lab -p "test_*.py" -v

## Model
- Two domains, `north` and `south`. Names are `domain/name`.
- Users and groups; groups nest (a group can be a member of another group).
- A grant gives one principal one permission on one resource. `read` and `admin` are
  separate: neither implies the other.
- **Trust is directional and denied by default.** `{"trusting": "north", "trusted": "south"}`
  lets `north` resources be granted to `south` principals. It does not let `south`
  resources be granted to `north` principals.
- `expected` is the access matrix the owner intends. Anything effective but not expected
  is `excess`; anything expected but not effective is `missing`.

The auditor is read-only. It resolves memberships breadth-first with a visited set (so
cycles end), keeps the shortest provenance path, rejects unknown members, principals,
resources and permissions (reported in `errors`, granting nothing), and writes a
deterministic JSON report. A content-free summary goes through Trace Sanitizer.

## Example finding and fix
In `fixtures/before.json`, `north/g-helpdesk` was nested into `north/g-finance-admins`:

    excess  north/dev-07  admin on north/share-finance
            path: north/dev-07 -> north/g-helpdesk -> north/g-finance-admins

`fixtures/after.json` removes that one membership. The report then has no deviations,
and every expected access is still effective (ana and carla on finance, bob from
`south` through the trust, dev-07 on the public share).

## Tests
Nine tests cover: direct access, nested inheritance with provenance, an unexpected admin
flagged, no access without trust, the reverse trust direction denied, cycle termination,
unknown references rejected without access, the before/after fix keeping legitimate
access, and a deterministic report. Each control was checked by mutation. With the
visited set removed, the cycle test hangs instead of failing; `run_tests.py` has a
per-module timeout, so a hang is reported as a failure (locally and in CI).

## What this does not cover in real Active Directory
Kerberos and NTLM authentication, ACEs on individual objects, deny entries and their
ordering, transitive and forest trusts, SID history, selective authentication, primary
group membership, local groups on machines, GPOs, delegation, and time-based changes.
Authentication (proving who you are) and authorization (what you may do) are separate;
this lab models only the second.
