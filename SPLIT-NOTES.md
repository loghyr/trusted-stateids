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
| Layout stateid authorization | Independent per-identity trusted stateids in ffds_stateid; common layout state manages coverage |
| Compact writer identity | General MDS-assigned client tag; zero in the v1 binding |
| Chunk operation admission checks | Ordinary READ/WRITE checks in the v1 binding |
| Chunk lock transfer, escrow, and repair | Owned by a future consuming specification |
| Encoding-dependent partial registration | Whole stripe members and complete mirrors in v1 |
| Principal binding, leases, recovery, security | Included independently of a consuming layout |

## Author-review decisions

The following are substantive protocol choices in this initial draft.
They are not claims that the parent already specified these behaviors.

1. **NORMATIVE: RFC relationship.** The draft updates RFC 8435
   Sections 2, 2.3, 5.1, 7, and 10. RFC 8881 Section 13 describes
   LAYOUT4_NFSV4_1_FILES; the specific layout-stateid prohibition
   is in Section 13.9.1. It is not asserted to govern every NFS
   storage protocol or Flexible File I/O directly.
2. **NORMATIVE: scope of v1 authorization.** The initial binding
   is limited to whole-file layouts and one mode per trusted grant.
   The inherited arguments carry no authorized byte ranges.
   Range-limited grants require an additional specified mechanism.
3. **NORMATIVE: stateid identity.** Data authorization matches the
   trusted stateid's other field; this binding sets its seqid to
   zero. The trusted value is independent of the common layout
   stateid. An authorization reduction revokes and drains the old
   data grant and uses a fresh trusted stateid. Unrelated grants
   and common layout state need not be retired. See decision 19.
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
12. **NORMATIVE: recovery.** Invalid authorization requires dropping
    and reacquiring the affected identity's trusted grant. Common
    layout return remains scope-wide. Missing registration after a loss of
    authorization state follows decision 17. An error report cannot
    revive a revoked grant. Crash recovery preserves or clears the
    issuer's complete authorization and revocation scope.
13. **NORMATIVE: v1 state ownership.** RFC 8881 Section 8.2.1
    gives one layout stateid per client/file/layout type. That
    common state manages layout operations and coverage; independent
    per-identity data grants can coexist under it. Different data
    tokens in overlapping bodies are credential variants, with the
    same physical mapping and stripe geometry. The original
    single-identity serialization was removed in decision 19.
14. **NORMATIVE: partial returns.** A partial LAYOUTRETURN does not
    shrink a DS entry with no ranges. Before relying on a returned
    range for conflicting access, the MDS revokes and drains the
    affected whole-file grants across identities and recalls
    surviving references in the affected layout mode. READ and RW
    coverage are tracked separately; a READ return does not discard
    still-held RW coverage.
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
    The client reports with LAYOUTERROR and retries data I/O with
    bounded exponential backoff. Each trusted stateid/device has
    its own attempt and budget. Reports identify common control
    scope; the metadata server revalidates and restores all still-live
    associated grants from its own records. The client retains its
    view during the attempt and maintains lease/callback processing.
    Failure discards the affected data grant before reacquisition
    or metadata-server I/O; common layout return has scope-wide
    effects and is not a per-user release.
    Budget expiry stops new restoration retries; unresolved data
    requests, including uncertain WRITEs, retain their ordinary
    session recovery and fencing obligations before fallback.
    LAYOUTERROR remains a notification: NFS4_OK does not acknowledge
    restored registration, and restoration errors are not returned
    as report-processing errors. No new completion operation,
    callback, result field, or reply meaning is introduced.
    Client support was initially a deployment requirement; the
    coupling boolean alone does not advertise it. Decision 24 replaces
    that approach with explicit feature negotiation. The error value follows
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
    client-owned authority. A second identity cannot receive another
    identity's grant. Decision 19 replaces the initial single-active-
    identity restriction with concurrent, independently issued
    trusted stateids.
    No wire fields, error values, or operation numbers change.
19. **NORMATIVE: concurrent per-identity grants (2026-12-23).** At
    the author's request, separate the shared layout-control
    stateid from the registered data stateids already carried by
    ffds_stateid. Data servers retain all active trusted grants for
    a file, subject to resource limits, and reject new registrations
    rather than evict live grants to admit another identity.
    Each principal gets independently authorized data stateids and
    permissions. Acquiring or replacing one does not retire another
    principal's grant or the common layout state. Overlapping views
    retain identical physical mapping and stripe geometry.
    Generic recall/return still acts across identities in its range
    and layout-mode scope. LAYOUTERROR cannot identify an individual
    data token, so restoration revalidates each still-live original
    grant in the reported common scope/device. Retry budgets remain
    per trusted stateid/device; another identity's success cannot
    end or reset them. Uncertain WRITEs retain normal recovery and
    fencing requirements before token replacement or path fallback.
    Per-grant BAD_STATEID/ACCESS reporting explicitly uses
    LAYOUTERROR as an update to RFC 8435 Section 7. Its scope-wide
    recall/return requirements remain for storage/mapping recovery,
    rather than forcing every per-user authorization failure to
    withdraw other identities' common layout coverage.
    No wire fields, operation numbers, error values, or completion
    mechanism are added by this correction.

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

## Initial validation (commit 9163874796ba)

- The initial text, HTML, and PDF generation passed. That revision's
  paginated text and PDF contain 26 pages; this is not a current count.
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
  recorded in decisions 13-16. That follow-up covered those changes;
  it did not assess the later identity, concurrency, or recovery design.
  Independent reviews of commit 983d2f32b5cc on 2026-12-23 produced
  the corrections recorded below.

The local template dependency is based on i-d-template commit
`6f6a1901c242c65c5a6709427d2a0b447514ae2b`. Its ignored dependency
directories belong to this repository. No remote was added to the
draft repository, and no draft or Git branch was published.

## Independent review corrections (2026-12-23)

20. NORMATIVE: restore the original octet-exact GSS display-name
    comparison contract, including unchanged carriage and compatible
    mechanism/display-name requirements. RFC 2743 specifies the API
    and explains the portability limit of printable names. Registration
    validates configured name syntax; it cannot decode an absent
    mechanism identifier. This resolves consolidated SEC-1.
21. NORMATIVE: bound UTC-to-elapsed lease conversion and clock rates,
    including registrations in transit. Check a conservative elapsed
    deadline as well as absolute expiry. Clock discontinuity or lost
    continuity requires fail-closed withdrawal of the old issuer
    scope before fresh registration. This resolves consolidated SEC-2
    without changing timestamps or adding a completion operation.
22. NORMATIVE: make conservative expiry terminal for the registered
    other value. Reject late renewal with BAD_STATEID and use fresh
    values for new access. Preserve expiration history through reaping
    and restart; uncertainty requires issuer-wide withdrawal before
    restoration. This resolves consolidated RFC2119-1. Implementations
    lacking retained lifetime history use that conservative recovery
    path rather than restoring uncertain old tokens.
23. NORMATIVE: define the initial client data-operation set as
    READ/WRITE plus COMMIT. Reject other data/allocation/access-state
    operations with NOTSUPP until a Standards Track extension specifies
    admission and recovery. Session/filehandle maintenance and
    read-only attribute queries retain base rules. This resolves
    consolidated RFC2119-2 without expanding the initial binding.
24. NORMATIVE: add OPTIONAL EXCHANGE_ID feature bit
    EXCHGID4_FLAG_USE_TRUST_STATEID (0x00080000). Negotiate it on
    NFSv4.2 control, metadata, and data sessions; keep request/result
    settings fixed for a confirmed clientid. The negotiated metadata
    clientid plus a v1 NFSv4.2 tightly coupled device selects this
    binding, excluding an indistinguishable legacy model. No bit means
    no trusted binding or new recovery error. The old anonymous probe
    is used only after negotiation, excluding earlier semantics.
    This resolves consolidated STRUCTURE-1 and the discovery part
    of XREF-1. The proposed bit does not overlap the published base
    or locally inspected erasure/proxy/recall-device draft bits;
    publication still requires coordinated value review.
25. NORMATIVE: identify RFC 8435 Section 10 in the update scope.
    The negotiated binding requires NFSv4.2 on the metadata path
    and mandatory LAYOUTERROR processing. Missing registration
    requires issuer action, explaining the report despite the
    general persistent-error guidance in RFC 7862 Section 15.6.4.
    This resolves consolidated STRUCTURE-2; reply semantics stay
    notification-only.
26. NORMATIVE consumer follow-through: flexfiles-v2 commits
    2db1ab18108a and 2d476dab0d01 remove duplicate operation authority
    and define the v2 binding, including fixed-position unavailable
    members selected by the author. See the consumer's
    TRUSTED-STATEIDS-MIGRATION.md for identity, writer-tag, private
    generation, proxy-leg, and escrow consequences. The control
    document retains no normative dependency on that consumer.

The follow-up review of the implemented control changes found no
remaining blocking or important issue in its scope. A separate
consumer review found lifecycle, mirror-membership, proxy-leg, and
retention interactions; those were corrected before the consumer
commits above. These are scoped document reviews, not implementation
or interoperability results.

## GitHub source hosting (2026-12-23)

At the author's request, the working repository is hosted at
https://github.com/loghyr/trusted-stateids. This updates the
local-only hosting status recorded above. It does not submit
the Internet-Draft or change its protocol or review status.

## Dedicated control-purpose flag

At the author's request, EXCHGID4_FLAG_USE_PNFS_CONTROL uses a fresh
bit, 0x00400000, outside EXCHGID4_FLAG_MASK_PNFS. The local draft
allocation scan includes rfc5661bis, proxy, erasure-server, trusted
stateid, and recall-device declarations; none uses this value.
The existing MDS request bit is no longer a control-session marker.

Control-purpose requests also request the data-server role and
exclude the metadata-server and non-pNFS request roles. Invalid
combinations produce INVAL. Purpose and feature negotiation are
separate and fixed for a confirmed clientid across all its sessions.
A purpose change requires a new client owner and clientid. The
three control operations require the negotiated purpose, the trusted
stateid feature, and authenticated issuer authorization. An old
MDS-role request or an unacknowledged purpose cannot enable them.
Operation numbers, argument/result structures, error values, grant
lifetimes, and principal isolation are unchanged.
