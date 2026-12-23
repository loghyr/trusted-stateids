# Trusted-stateids extraction notes

Prepared at the author's request on 2026-12-22 by agent 12.

## Provenance

The source is `draft-haynes-nfsv4-flexfiles-v2.md` in
`../flexfiles-v2`, at commit
`a3dbc868a867aaf5ae82d991c1c97831e56e497b`. The existing extraction in
`../ffv2-split/flexfiles-v2/` supplied the earlier document boundary.
The original repositories and working changes were not edited.

This is an adapted standalone draft, rather than a verbatim move.
It introduces a complete RFC 8435 binding and records the choices
needed to remove its normative dependency on an unpublished layout.
The new draft has only published RFCs in its normative references.

## Extraction boundary

| Parent material | Standalone treatment |
|---|---|
| Tight Coupling Control Protocol | General MDS-to-DS control protocol |
| TRUST_STATEID, REVOKE_STATEID, BULK_REVOKE_STATEID | Operations 89, 90, and 91 retained |
| Per-device coupling flags | RFC 8435's existing coupling boolean in the v1 binding |
| Layout stateid authorization | Defined explicitly as an RFC 8435 authorization extension |
| Compact writer identity | General MDS-assigned client tag; zero in the v1 binding |
| Chunk operation admission checks | Ordinary READ/WRITE checks in the v1 binding |
| Chunk lock transfer, escrow, and repair | Owned by a future consuming specification |
| Encoding-dependent partial registration | Whole stripe members and complete mirrors in v1 |
| Principal binding, leases, recovery, security | Included independently of a consuming layout |

## Author-review decisions

The following are substantive protocol choices in this initial draft.
They are not claims that the parent already specified these behaviors.

1. **NORMATIVE: RFC relationship.** The draft updates RFC 8435
   Sections 2, 2.3, and 5.1. RFC 8881 Section 13 describes
   LAYOUT4_NFSV4_1_FILES; the specific layout-stateid prohibition
   is in Section 13.9.1. It is not asserted to govern every NFS
   storage protocol or Flexible File I/O directly.
2. **NORMATIVE: scope of v1 authorization.** The initial binding
   is limited to whole-file layouts and a single effective mode.
   The inherited arguments carry no authorized byte ranges.
   Range-limited grants require an additional specified mechanism.
3. **NORMATIVE: stateid identity.** DS authorization matches the
   other field. A layout sequence change does not create rights.
   A zero data-path seqid is accepted for existing client behavior.
   An authorization reduction revokes the old grant and uses a
   fresh stateid after retirement of the old layout state.
4. **NORMATIVE: general client tag.** tsa_client_id remains in the
   same argument position and is zero for this v1 binding.
   A consuming specification supplies its own data-path tag rules.
5. **EDITORIAL: stateid field names.** tsa_layout_stateid and
   rsa_layout_stateid become tsa_stateid and rsa_stateid. This
   changes source identifiers, not their types or wire positions.
6. **NORMATIVE: principal grants.** Each grant has one immutable
   principal binding. Renewal cannot add or change a principal.
   An empty binding cannot satisfy an RPCSEC_GSS principal check.
   The initial multi-principal design was removed in decision 18.
7. **NORMATIVE: control authentication.** The pNFS role flag is
   checked in addition to authenticated issuer authorization.
   AUTH_SYS over mutually authenticated TLS is allowed; AUTH_SYS
   alone is insufficient. Issuer scope survives reconnection.
8. **NORMATIVE: capability discovery.** OP_ILLEGAL as well as
   NOTSUPP denotes lack of support. A successful anonymous/root
   probe is a protocol failure, rather than evidence to proceed.
9. **NORMATIVE: expiry.** An explicit clock-skew bound gives a
   conservative DS deadline. Renewal cannot extend the client's
   current MDS lease or shorten an otherwise identical binding.
10. **NORMATIVE: revocation.** Successful revoke replies include an
    admission and I/O drain barrier. Registration ordering and
    revocation retention prevent delayed restoration of a grant.
    Expiry requires a bounded drain or explicit acknowledgment
    before the MDS relies on write quiescence.
11. **NORMATIVE: v1 compatibility.** A single ffds_stateid cannot
    simultaneously be anonymous and registered. Distinct device
    identities separate choices that require different stateids.
    Data I/O requires file access checks in addition to trust.
12. **NORMATIVE: recovery.** Invalid authorization requires layout
    return and reacquisition. Missing registration after a loss of
    authorization state follows decision 17. An error report cannot
    revive a revoked grant. Crash recovery preserves or clears the
    issuer's complete authorization and revocation scope.
13. **NORMATIVE: v1 state ownership.** RFC 8881 Section 12.5.2
    gives one layout stateid per client/file/layout type. The
    principal-isolation correction in decision 18 therefore permits
    one active authorizing identity within that scope. The client's
    per-identity I/O cache does not create additional generic layout
    state. Competing acquisitions are serialized; another identity
    uses independently authorized metadata-server I/O while the
    grant remains live.
14. **NORMATIVE: partial returns.** A partial LAYOUTRETURN does not
    shrink a DS entry with no ranges. Before relying on a returned
    range for conflicting access, the MDS revokes and drains the
    whole grant and recalls surviving references.
15. **NORMATIVE: generic mandatory-lock rule.** RFC 8881 Section
    12.5.1 prohibits simultaneous layouts and mandatory locks when
    the DS cannot enforce the locks. That generic pNFS constraint
    is retained explicitly, separately from Section 13's rules.
16. **EDITORIAL: client identity limit.** The target clientid4 is
    a revocation grouping, not an independently authenticated DS
    session binding. Principal authentication does not by itself
    identify a particular client machine or MDS client incarnation.
17. **NORMATIVE: missing-registration recovery (2026-12-23).** At
    the author's request, add NFS4ERR_TRUST_REQUIRED (10112) for
    missing entries in issuer contexts affected by authorization
    loss. Retained evidence of invalid, expired, or revoked state
    still produces BAD_STATEID. A recovery marker persists until an
    issuer-wide bulk revoke explicitly withdraws the old scope.
    The client reports once with LAYOUTERROR and retries data I/O
    with bounded exponential backoff. It retains the layout during
    that attempt, maintains normal lease/callback processing, and
    falls back to layout return/reacquisition when recovery fails.
    Budget expiry stops new restoration retries; unresolved data
    requests, including uncertain WRITEs, retain their ordinary
    session recovery and fencing obligations before fallback.
    LAYOUTERROR remains a notification: NFS4_OK does not acknowledge
    restored registration, and restoration errors are not returned
    as report-processing errors. No new completion operation,
    callback, result field, or reply meaning is introduced.
    Client support is a deployment requirement; the existing
    coupling boolean does not advertise it. The error value follows
    the companion drafts' values through 10111; it is absent from
    the published RFC 7863 XDR and the current companion sources.
18. **NORMATIVE: principal isolation (2026-12-23).** At the author's
    request, prohibit reusing one user's cached layout, registered
    stateid, or RPC credentials for another user's data I/O. Bind a
    grant to one immutable principal and reject principal changes
    in TRUST_STATEID. An RPCSEC_GSS LAYOUTGET authenticates the data
    principal being authorized. AUTH_SYS acquisition records the
    uid, primary gid, and supplementary-group context; the protocol
    does not claim that its empty principal field proves those
    values at the data server. Cache and data-I/O credential use are
    isolated by authentication flavor and authorizing identity.
    Background I/O and recovery retain that identity. Layout return,
    error reporting, lease renewal, and callbacks retain their normal
    client-owned authority. A second identity cannot receive the
    active grant; replacement requires withdrawal and retirement.
    No wire fields, error values, or operation numbers change.

## Review limits

The draft is an initial proposal, not an interoperability report.
Existing Linux or other client behavior has not been validated.
In particular, the acceptance of zero seqid, layout reacquisition,
and the whole-file grant restriction need implementation review.
The draft does not claim to implement complete open/lock state
propagation or mandatory byte-range lock enforcement by itself.

The synchronous registration requirement is intentional and
visible in the introduction and grant-path section. It establishes
DS authorization state before LAYOUTGET completes. Moving that
work to the MDS does not remove its state or latency costs.

## Initial validation

- Text, HTML, and PDF generation passed. The paginated text and
  its PDF contain 26 pages.
- Template lint, source checks, and `git diff --check` passed.
- The extracted declarations, operation numbers, and the draft's
  actual dispatch amendments compile with `rpcgen` against the
  published RFC 7863 XDR. The base file was not modified.
- idnits 3.0.0 reported no errors or warnings. Its three
  informational comments concern the empty author organization,
  a generic cross-stream-update check despite explicit IETF
  submission type, and generated line processing instructions.
- Independent protocol review identified four important issues
  concerning shared principal state, partial returns, mandatory
  locks, and target-client identity. The draft resolves them as
  recorded in decisions 13-16; follow-up review found no remaining
  blocking or important issue in those changes.

The local template dependency is based on i-d-template commit
`6f6a1901c242c65c5a6709427d2a0b447514ae2b`. Its ignored dependency
directories belong to this repository. No remote was added to the
draft repository, and no draft or Git branch was published.
