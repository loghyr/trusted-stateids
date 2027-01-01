---
title: pNFS Trusted Stateid Control Protocol
abbrev: pNFS Trusted Stateids
docname: draft-haynes-nfsv4-trusted-stateids-latest
category: std
submissiontype: IETF
date: {DATE}
updates: 8435
consensus: false
ipr: trust200902
area: Web and Internet Transport
workgroup: Network File System Version 4
keyword:
- NFSv4
- pNFS
- flexible files
- stateid
- fencing
stand_alone: true
pi:
- toc
- sortrefs
- symrefs
- docmapping
- comments
venue:
  group: Network File System Version 4
  type: Working Group
  mail: nfsv4@ietf.org
  arch: https://mailarchive.ietf.org/arch/browse/nfsv4/
  github: loghyr/trusted-stateids
author:
- ins: T. Haynes
  name: Thomas Haynes
  email: loghyr@gmail.com
normative:
  RFC2203: null
  RFC2743: null
  RFC4121: null
  RFC4506: null
  RFC5531: null
  RFC7862: null
  RFC7863: null
  RFC8178: null
  RFC8435: null
  RFC8881: null
  RFC9289: null
informative:
  RFC1813: null
  RFC5905: null
  RFC8434: null

--- abstract

This document specifies a control protocol through which a Parallel
NFS (pNFS) metadata server registers and revokes client authorization
at data servers. Three NFSv4.2 operations, TRUST_STATEID,
REVOKE_STATEID,
and BULK_REVOKE_STATEID, manage authorization identified by stateids
chosen by the metadata server. The protocol includes capability
discovery, authenticated control sessions, renewal, and recovery.
This document updates RFC 8435 with a trusted-stateid authorization
model for its Flexible File layout type. It defines how an existing
layout carries the registered stateid for ordinary NFSv4 data I/O.
Other layout specifications can define bindings to this protocol.

--- note_Note_to_Readers

This is an individual submission. It has not been adopted by the
NFSv4 Working Group and does not represent working group consensus.

--- middle

# Introduction

The flexible file v1 layout {{RFC8435}} for Parallel NFS (pNFS)
supports loosely coupled and tightly coupled storage devices. Its
loosely coupled model
uses filehandles and synthetic credentials supplied in the layout.
It does not require the metadata server to install per-client
authorization state at a data server before issuing each layout.

Synthetic-credential fencing affects every client using the old
credentials for a file. A metadata server that needs to revoke one
client can instead register distinct authorization for that client
at each data server. The data servers then check the authorization
on data I/O and remove it when the metadata server revokes it.

This document specifies that control protocol. The metadata server
chooses the stateid and supplies the authorization. A data server
records the authorization and returns a status. Clients obtain
filehandles and stateids through the layout protocol.

The protocol introduces state installation into the layout grant
path. A metadata server waits for data server acknowledgments
before returning a layout that relies on the installed state.
Renewal, revocation, and recovery also require control traffic.
These costs are part of the authorization model described here.

The first binding uses the existing Flexible File layout type,
LAYOUT4_FLEX_FILES. It uses ordinary NFSv4 READ and WRITE operations
and requires neither a new layout body nor a new layout type.
The three control operations are extensions to NFSv4.2 under the
rules in {{RFC8178}}. The NFSv4.2 protocol and base XDR are specified
in {{RFC7862}} and {{RFC7863}}.

The general control operations do not depend on another layout
specification. A consuming specification defines how it distributes
stateids and applies registered authorization to its data operations.

# Requirements Language

{::boilerplate bcp14-tagged}

# Definitions

Authorizing identity:
: The identity under which the metadata server authorizes a layout
  grant. For RPCSEC_GSS, this is the authenticated principal. For
  AUTH_SYS, this is the uid, primary gid, and supplementary-group
  context of the authorizing request. It is distinct from the
  NFSv4 client identity that owns the layout state.

metadata server:
: The pNFS server that authorizes layouts and issues control
  operations to the data servers.

data server:
: A storage device that accepts client I/O under authorization
  registered by a metadata server. A server performing an admission
  function for a consuming layout can also act in this role.

Issuer:
: The authenticated metadata server authority responsible for an
  authorization. The data server associates each control session with
  an issuer under its local authorization policy.

Target client:
: The pNFS client for which the metadata server registers
  authorization. Its clientid4 is in the issuing metadata server's
  namespace. It is distinct from the clientid4 assigned to the
  metadata server on its data server control session.

Layout stateid:
: The stateid used for layout management at the metadata server.
  It identifies the owning client's layout state for a file and
  layout type. It does not identify a principal's data authorization.

Registered stateid (trusted stateid):
: A metadata-server-selected stateid4 used to identify authorization
  at a data server. The binding in {{sec-flex-files}} carries this
  value in ffds_stateid, separately from the layout stateid used
  for layout management. Stateids remain opaque to clients.

Trust entry:
: The authorization associated with an issuer, a data server
  filehandle, and a registered stateid. It contains the target
  client, client tag, I/O mode, expiry, and one principal binding.
  An implementation can represent this information in any form that
  provides the specified behavior.

Client tag:
: A 32-bit identifier assigned by the metadata server to a target
  client. A consuming specification can use this compact identifier
  in its data operations. The RFC 8435 flexible file v1 binding in
  this document does not transmit a client tag on data I/O.

# Relationship to Existing pNFS State Models {#sec-rfc-relationship}

## Layout-Specific Rules

The generic pNFS framework is specified in {{Section 12 of RFC8881}}.
{{Section 13 of RFC8881}} specifies a particular layout type,
LAYOUT4_NFSV4_1_FILES. Its data-server operation rules appear in
{{Section 13.6 of RFC8881}}. Its stateid selection rules, including
the exclusion of layout stateids from data-server I/O, appear in
{{Section 13.9.1 of RFC8881}}.

Those sections do not by themselves specify the data protocol for
every layout that uses NFS. The Flexible File layout has its own
rules in {{RFC8435}}. For example, {{Section 5.1 of RFC8435}}
requires an anonymous stateid for loosely coupled NFSv4 storage
devices. The file layout in {{Section 13 of RFC8881}} excludes
that use of an anonymous stateid.

{{Section 2 of RFC8435}} requires a global stateid model for tight
coupling. {{Section 2.3.2 of RFC8435}} describes the propagation of
open, lock, and delegation state, and {{Section 5.1 of RFC8435}}
specifies a global stateid in ffds_stateid for tightly coupled
devices. Those requirements are the relevant starting point for
extending Flexible File authorization.

This document updates Sections 2, 2.3, 5.1, 7, and 10 of {{RFC8435}} by
defining an additional, explicitly specified authorization model. In
this model, ffds_stateid carries an independently allocated trusted
stateid registered for data I/O by TRUST_STATEID. The data server
validates that authorization as defined here. This document does not
change the
stateid rules for LAYOUT4_NFSV4_1_FILES.

## Authorization and Lock State

The registered authorization grants data access to a client for a
file, with a read-only or read/write mode and a bounded lifetime.
It does not describe an openowner, lockowner, share-deny mode,
byte-range lock, associated open stateid, or delegation type.

TRUST_STATEID therefore does not propagate the complete global
locking state described in {{Section 2.3.2 of RFC8435}}. Existing
implementations using another control protocol continue to use that
protocol. A deployment requiring independent data server enforcement
of those finer-grained relationships MUST provide the additional
state through another mechanism.

For the binding specified here, clients MUST retain valid open
authorization at the metadata server and enforce share reservations
locally, as they do for loosely coupled Flexible File I/O. The
metadata server MUST recall and revoke conflicting trusted layouts
before completing a state change that cannot otherwise be enforced at
the data server. A metadata server that cannot provide those
semantics MUST NOT use this binding for the affected file. The
control operations alone do not provide mandatory byte-range lock
enforcement.

The generic pNFS rule in {{Section 12.5.1 of RFC8881}} also applies:
a metadata server MUST NOT grant layouts and mandatory byte-range
locks simultaneously when the storage devices cannot enforce those
locks. Before granting such a lock, the metadata server MUST recall
the layouts and complete the applicable revocation barriers. While
such locks exist, it MUST decline layouts unless an additional
mechanism provides the required data server enforcement.

The metadata server remains responsible for layout recall and lease
management. Registering authorization does not establish a client
OPEN at the data server. The client does not send TRUST_STATEID or
receive a data-server-generated open stateid. The data server does
retain authorization that the metadata server has to renew or revoke.

# Control Protocol {#sec-control}

## Control Sessions and Issuer Identity {#sec-control-session}

The metadata server sends control operations on an NFSv4.2 session
established with the data server. For that control clientid4, it
MUST negotiate both EXCHGID4_FLAG_USE_PNFS_CONTROL and
EXCHGID4_FLAG_USE_TRUST_STATEID under {{sec-feature-negotiation}}.
The data server MUST reject a control operation with NFS4ERR_PERM
unless its session belongs to a clientid4 with the control-purpose
flag negotiated. The ordinary server-role request for this path is
EXCHGID4_FLAG_USE_PNFS_DS, not EXCHGID4_FLAG_USE_PNFS_MDS.

The control-purpose flag is self-declared. The data server MUST additionally
authenticate the control peer and authorize it as a metadata server
for the files affected by the request. The control-purpose flag alone does not
grant that authority. A control connection MUST provide mutual
authentication and integrity protection using either:

- RPCSEC_GSS {{RFC2203}}, with the integrity or privacy service and a
  metadata server principal authorized by data server policy; or
- RPC-with-TLS {{RFC9289}}, with mutual certificate authentication
  and a metadata server certificate authorized by data server policy.

AUTH_SYS alone does not satisfy this requirement. AUTH_SYS RPC
messages carried over an authorized, mutually authenticated TLS
connection are permitted. Restricting network access to a control
endpoint is an additional deployment measure.

The data server MUST bind the control session to an issuer identity
that remains meaningful across reconnection. The issuer identity and
its authorization scope MUST come from authenticated deployment
policy. Neither tsa_pnfs_clientid nor tsa_client_id selects the
issuer. Session loss MUST NOT transfer issuer authority to a
different authenticated peer.

The data server filehandle used for client I/O MUST unambiguously
identify the issuer context for that authorization. A data server can
use distinct filehandle aliases for different issuers even when they
refer to the same backing file. A data server MUST NOT admit an I/O
by choosing an issuer based only on a matching stateid supplied by
the caller.

## Capability Discovery {#sec-discovery}

The metadata server probes support after establishing an authorized
control session with both flags negotiated. An earlier implementation
that does not acknowledge both is ineligible even if it returns
NFS4ERR_INVAL for the probe. The probe uses PUTROOTFH followed by TRUST_STATEID
with the anonymous stateid, zero client identifiers, READ iomode, a
zero
expiry, and an empty principal:

~~~
SEQUENCE + PUTROOTFH + TRUST_STATEID(
    tsa_stateid       = ANONYMOUS_STATEID,
    tsa_pnfs_clientid = 0,
    tsa_client_id     = 0,
    tsa_iomode        = LAYOUTIOMODE4_READ,
    tsa_expire        = {0, 0},
    tsa_principal     = "")
~~~

A data server implementing this protocol MUST recognize that exact
probe and return NFS4ERR_INVAL without installing an entry. The
exception for the root filehandle applies only to this probe.
Authentication and control-session checks precede recognition of the
probe.

The metadata server interprets NFS4ERR_INVAL for the exact probe as
confirmation of support. NFS4ERR_NOTSUPP or NFS4ERR_OP_ILLEGAL
indicates that this protocol is unavailable. Other errors are
inconclusive. The metadata server MUST NOT interpret an
authentication failure or timeout as support.

NFS4_OK for the probe indicates a nonconforming implementation. The
metadata server MUST NOT use that data server for this authorization
model until the behavior is corrected. The metadata server MUST NOT
silently replace a required trusted-stateid policy with synthetic
credentials.

Discovery is between the metadata server and data server. The client
learns the applicable coupling model through the consuming layout
protocol. An existing proprietary control protocol is not excluded by
a failure of this particular capability probe.

## Registration and Identity {#sec-registration}

A normal TRUST_STATEID applies to the current data server filehandle
set by PUTFH. It MUST name an ordinary regular file (NF4REG), use a
non-special stateid, and identify a nonzero target clientid4. The
data server MUST scope the entry to the authenticated issuer and that
issuer's data server filehandle context.

A data server MUST support concurrent trust entries for the same
file and issuer context, distinguished by registered stateid.
Installing or renewing one entry MUST NOT replace another entry's
principal or permissions. Active entries remain available until
expiry or revocation, except when authorization state is lost as
described in {{sec-ds-recovery}}. A data server that lacks resources
for a new entry MUST reject that registration with NFS4ERR_RESOURCE
rather than evict another live grant to admit it.

The data server identifies a registered authorization by the
stateid's 12-byte other field within that scope. It MUST NOT
interpret the seqid field as a separate authorization or use it to
select a different set of rights. A consuming protocol's stateid
sequencing rules continue to govern that protocol's own operations.

The metadata server MUST choose other values that are unique among
its live and retired registered authorizations. A revoked or expired
value MUST NOT be reused in the same issuer incarnation. The all-zero and
all-one other values MUST NOT be allocated. Special stateids retain
their base protocol meanings and MUST NOT select a trust entry.

A target clientid4 is interpreted in the issuer's namespace. The data
server MUST NOT compare it directly with the clientid4 of a data-path
session established independently at the data server.
{{sec-principals}} specifies the identity checks available on data
I/O.

The metadata server assigns the client tag. Zero indicates that this
binding does not use a client tag on data I/O. Nonzero values have no
protocol-defined internal structure. The metadata server MUST keep
each nonzero tag bound to one target client while any authorization
using it remains live. A consuming specification defines any
additional tag allocation, carriage, and validation rules.

Registration for an existing entry MUST retain the target client,
client tag, iomode, and principal. A request that changes one of
those values MUST fail with NFS4ERR_INVAL. Reducing rights requires
revocation
and a new registered stateid. Increasing rights requires either a
new registered stateid or another mechanism specified by a consuming
protocol. This specification provides the new-stateid path.

## Principal Binding {#sec-principals}

For RPCSEC_GSS data I/O, tsa_principal identifies the authenticated
principal that the metadata server authorized to use the grant.
The metadata server MUST copy the client's GSS display name into
tsa_principal without case folding, realm rewriting, or normalization.
The display name is obtained using GSS_Display_name
({{Section 2.4.4 of RFC2743}}). The Kerberos V5 GSS mechanism is
specified in {{RFC4121}}.

The data server MUST compare the authenticated data RPC's GSS
display name with tsa_principal for equality of octets. It MUST NOT
case fold, normalize, or otherwise translate either name before
comparison. It MUST return NFS4ERR_ACCESS on a mismatch.

GSS display-name syntax is locally selected
({{Section 1.1.5 of RFC2743}}). A deployment using this binding MUST
use the same GSS mechanism and compatible UTF-8 display-name
representations on the metadata and data paths. Otherwise, the
metadata server MUST NOT issue trusted grants for those paths.
The utf8str_cs type alone does not define principal equality.

The metadata server MUST independently authorize the named principal
for the file and requested mode. Authentication to the control
endpoint does not establish that authorization. The mapping from the
layout request to its authorizing identity is specified in
{{sec-flex-stateid}} for this document's binding.

Each registered stateid has one principal binding. Repeating
TRUST_STATEID with the same principal renews that binding under
{{sec-expiry}}. A different principal requires a distinct registered
stateid and an independent authorization decision. An existing grant
MUST NOT acquire another principal through renewal or recovery.
The immutable-field checks in {{sec-registration}} apply to every
TRUST_STATEID request.

For AUTH_SYS data I/O, including AUTH_SYS over TLS, tsa_principal
MUST be empty. Such an entry relies on the client-machine trust model
and the file access checks described in {{sec-flex-files}}. It does
not provide a per-user authenticated principal binding. The data
server MUST NOT accept an empty-principal binding as a substitute for
a missing nonempty binding on RPCSEC_GSS I/O.

Changing between the empty AUTH_SYS binding and a nonempty
RPCSEC_GSS binding requires a fresh registered stateid.

## Registration Before Layout Grant {#sec-layoutget}

Before returning a layout that relies on registered authorization,
the metadata server MUST install the required entries on every data
server exposed by that layout. The metadata server MUST wait for
successful registration before making the corresponding grant
available to the client.

The metadata server can send independent registrations in parallel. A
failure or timeout still affects the grant path. The metadata server
MUST NOT return a layout whose advertised data access depends on a
failed registration. The Flexible File binding specifies the
permissible partial result in {{sec-flex-grant}}.

## Expiry and Renewal {#sec-expiry}

tsa_expire is an absolute expiry time expressed as nfstime4. The
metadata server MUST set it no later than the end of the target
client's currently valid metadata server lease. Issuing a layout or
renewing a trust entry does not independently renew that client's
lease.

The deployment MUST maintain a known upper bound, delta, on the
difference between metadata server and data server clocks. A data
server MUST stop admitting I/O under a binding when its local time
plus delta reaches the binding's expiry. NTP {{RFC5905}} is one
possible operational tool for maintaining the bound.

The clock assumptions also cover clock rates and the conversion
between UTC and elapsed lease time. The metadata server MUST choose
an expiry that, under those bounds, stops admission by the client's
elapsed-time lease deadline. The bounds MUST remain valid from
request issuance through expiry, including time spent in transit.
A bound on pairwise clock offset alone does not satisfy this rule.

At installation, the data server MUST establish a conservative
elapsed-time deadline under the same bounds. It MUST check both
that deadline and the absolute-time comparison before admitting I/O.
Clock adjustments MUST NOT move an installed deadline later.
An identical or earlier registration MUST NOT extend that deadline;
only an authorized renewal with a later expiry can extend it.
Elapsed-time measurement MUST account for suspension.

If the bound cannot be maintained, the data server MUST stop
admitting trusted-stateid I/O and the metadata server MUST stop
issuing affected grants. Client I/O can continue through the metadata
server if that path is available. An implementation MUST NOT extend a
grant based on an unbounded clock assumption.

A discontinuous clock adjustment or unaccounted suspension invalidates
the clock assumptions for outstanding grants and control requests.
A data server detecting that condition MUST suspend affected trusted
I/O and reject registrations with NFS4ERR_DELAY. Before trusted access
resumes, the deployment MUST restore clock confidence and the metadata
server MUST resolve registrations issued under the old assumptions.
It MUST then complete an issuer-wide BULK_REVOKE_STATEID and use fresh
trusted stateids. The ordering and drain rules in {{sec-revocation}}
apply. A delayed request from the old clock domain cannot be installed
after that barrier. Restart without trustworthy clock continuity
requires the same withdrawal before registration resumes.

The metadata server MUST renew required bindings before their
conservative data server expiry while the client's lease and layout
remain valid. Renewal uses TRUST_STATEID with the same stateid,
client identities, mode, and principal, and a later expiry. The data
server MUST retain the later expiry when an otherwise identical
request carries an earlier expiry. It MUST reject a request that is
already expired under the conservative comparison with NFS4ERR_INVAL.

Expiry is terminal for a registered other value. After either
deadline expires, the data server MUST reject subsequent registration
of that value with NFS4ERR_BAD_STATEID, including a delayed renewal
carrying a future expiry. The metadata server obtains fresh access
using a new trusted stateid. Renewal must complete before expiry.

The data server MUST retain the expiration history needed to enforce
that rule when removing an entry. It can discard that history after
an issuer-wide withdrawal satisfying {{sec-revocation}} excludes old
registrations. Resource limits do not permit forgetting history while
a delayed registration could reactivate the value.

Renewal can be batched operationally by scheduling work for multiple
entries. Each wire operation described here still names one file and
one principal binding. No renewal message is sent by the pNFS client
to the data server for these entries.

## Revocation and Ordering {#sec-revocation}

The metadata server uses REVOKE_STATEID to withdraw one registered
grant and BULK_REVOKE_STATEID to withdraw grants for a target client
or for all of its clients at a data server. Graceful recall remains
the first step when the metadata server expects the client to return
a layout.

The metadata server MUST revoke outstanding authorization before
treating an unresponsive client as fenced for a conflicting state
change. A successful revocation response is the completion barrier. A
data server MUST prevent new I/O admissions using the affected
entries and finish or terminate I/O already admitted under them
before returning success. A data server unable to complete that
barrier MUST return NFS4ERR_DELAY or another applicable error.

A timeout does not establish that revocation completed. The metadata
server MUST wait for conservative grant expiry, use another effective
fencing mechanism, or postpone the conflicting action. Expiry also
requires admitted I/O to finish or terminate before the metadata
server can rely on it as a write-quiescence barrier. The deployment
MUST bound that drain time or obtain an explicit data server
acknowledgment.

The metadata server MUST order registration, renewal, and revocation
of a grant so that an older registration cannot execute after its
revocation. It MUST complete outstanding registrations in the scope
of a bulk revoke before issuing that revoke. It MUST NOT retry a
withdrawn registration on a replacement session. NFSv4 session replay
protection applies to retries on the same session.

The data server MUST retain enough revocation information to prevent
a revoked stateid from being reactivated by an otherwise valid
delayed registration before its last possible expiry. Such a
registration MUST fail with NFS4ERR_BAD_STATEID. Fresh access after
revocation uses a fresh other value.

Removing a trust entry does not specify what happens to data
locks, reservations, repair state, or other resources belonging
to another protocol. A consuming specification defines those
consequences and their ordering with the revocation barrier.

## Data Server Recovery {#sec-ds-recovery}

A data server that loses authorization state MUST mark the affected
issuer contexts as requiring re-registration. If it cannot identify
those contexts, it MUST mark every configured issuer context.

Within a marked context, a missing entry for a non-special stateid
MUST result in NFS4ERR_TRUST_REQUIRED unless retained information
establishes that the stateid is invalid, expired, or revoked. Those
known failures MUST result in NFS4ERR_BAD_STATEID. A valid restored
entry remains usable while its issuer context is marked.
{{sec-trust-required}} defines the new error and its allowed uses.

The missing entry does not establish whether the stateid was
previously authorized. The metadata server makes that determination
from its own records. The data server MUST NOT reconstruct
authorization from an I/O request, a filehandle alone, or a cached
successful reply.

Registering one entry does not establish that every missing grant
has been restored. The data server MUST retain the recovery marker
until an issuer-wide BULK_REVOKE_STATEID completes for that context.
That operation explicitly withdraws the old grants and clears the
recovery marker. A subsequently missing entry then results in
NFS4ERR_BAD_STATEID, as in an unmarked context.

Normal NFSv4 server-instance and session recovery in {{RFC8881}}
applies. A data server can persist trust entries only if it also
preserves their issuer, client, principal, expiry, and retirement
information and can validate their lifetime after restart. Otherwise
it MUST discard them. Persistence does not extend an expiry.

The metadata server can re-register still-valid grants after
reconnecting. Restoration using the same value requires sufficient
retained lifetime and retirement information at the data server to
establish that it has not expired or been revoked. A data server
unable to validate that history MUST reject registration in the
affected scope with NFS4ERR_BAD_STATEID until an issuer-wide
BULK_REVOKE_STATEID completes. The metadata server MUST clear that
scope and create fresh registered stateids. This includes uncertainty
about expiration history, even when a delayed request carries a
future deadline. A client whose grant was withdrawn obtains a new layout.
A still-valid grant can instead be restored through the recovery
procedure in {{sec-flex-recovery}} without returning the layout.

## Metadata Server Recovery {#sec-mds-recovery}

After a metadata server restart, surviving data server entries can
outlive the metadata server's local records. Before issuing
conflicting new authorization, the metadata server MUST either
recover complete grant and revocation information, clear its prior
entries using BULK_REVOKE_STATEID, or establish that their
conservative expiry and drain barriers have passed.

The data server's issuer policy MUST allow an authorized replacement
metadata server to clear the previous incarnation's entries when
recovery uses that method. A metadata server MUST NOT assume that
merely establishing a new control clientid4 clears entries owned by
its prior incarnation.

NFSv4 client reclaim and grace-period rules continue to apply at the
metadata server. Reclaim of client state does not authorize data
server access until the required trust entries have been installed.
The metadata server MUST NOT blindly renew records whose associated
client state was not recovered or whose authorization was withdrawn.

## Feature Negotiation {#sec-feature-negotiation}

EXCHGID4_FLAG_USE_TRUST_STATEID and EXCHGID4_FLAG_USE_PNFS_CONTROL
are OPTIONAL NFSv4.2 bits in EXCHANGE_ID's eia_flags and eir_flags.
{{sec-feature-bit}} defines their values. Both are outside
EXCHGID4_FLAG_MASK_PNFS and leave the server-role flags unchanged.
Neither flag confers authority on its own.

EXCHGID4_FLAG_USE_TRUST_STATEID requests support for this document's
requirements for the requester's role and selected binding.
EXCHGID4_FLAG_USE_PNFS_CONTROL requests a control-purpose clientid4
for metadata-server-to-data-server control operations. These are
separate properties: ordinary pNFS clients negotiate trusted-stateid
support without requesting a control-purpose identity.

Requesting trusted-stateid support is an explicit choice for an NFS
client owner and its clientid4. A requester MUST implement the
requirements for its role and selected binding before requesting
the feature; NFSv4.2 support alone is insufficient. How an
implementation selects the setting is a local policy decision.
Mounts or other contexts sharing a clientid4 share its negotiated
setting. Concurrent contexts requiring different settings MUST use
distinct client owners and clientids rather than change a shared
identity's setting during use.

This selection is not per local user or RPCSEC_GSS principal.
Several principals MAY use one negotiated clientid4, but their data
authorizations remain independent under {{sec-principals}}. The
feature bit does not merge principal bindings or grant control
purpose to an ordinary data client.

A requester MUST set each requested bit in eia_flags. A server MUST
set a bit in eir_flags only if that request bit is set and the
server supports the corresponding property. Each property is
negotiated only when its request and response bits are both set.
The ordinary clientid confirmation and state-protection rules in
{{RFC8881}} apply.

A request setting EXCHGID4_FLAG_USE_PNFS_CONTROL MUST also set
EXCHGID4_FLAG_USE_PNFS_DS. It MUST NOT set
EXCHGID4_FLAG_USE_PNFS_MDS or EXCHGID4_FLAG_USE_NON_PNFS. After the
normal client-identity and security checks, a server MUST reject
an EXCHANGE_ID that violates these combinations with NFS4ERR_INVAL.
A server MUST acknowledge the control-purpose bit only if it also
returns EXCHGID4_FLAG_USE_PNFS_DS. The requester MUST verify that
returned role bit and MUST NOT use the clientid4 for control
operations if it is absent. The prohibition concerns request
flags; a server with both pNFS roles can still return the role
combination permitted by {{Section 13.1 of RFC8881}}.

The requested and acknowledged values of both properties belong to
the clientid4. They apply to all its sessions and remain fixed after
confirmation. For an existing confirmed clientid4, a server MUST
reject an EXCHANGE_ID changing either requested value with
NFS4ERR_INVAL, after the normal client-identity and security checks.
A consistent request returns the recorded acknowledged values.
Changing either property requires a new clientid4. Control-purpose
and ordinary client identities MUST use distinct client owners and
clientids on the same server. Trunking, reconnection, and session
replacement do not change these properties. Recovery with a new
clientid4 requires negotiation again.

A server unaware of a requested bit can reject EXCHANGE_ID with
NFS4ERR_INVAL. A requester MAY retry with fewer bits, but omitted or
unacknowledged bits remain disabled. In particular, an exchange
without negotiated EXCHGID4_FLAG_USE_PNFS_CONTROL cannot authorize
these control operations. Requesting EXCHGID4_FLAG_USE_PNFS_MDS is
not an alternative control-purpose negotiation. Implementation
identifiers and deployment policy do not substitute for the exchange.

The authority and control-purpose checks in {{sec-control-session}}
precede the trusted-stateid feature check. Once those checks succeed,
a data server MUST reject the three control operations with
NFS4ERR_NOTSUPP if that clientid4 has not negotiated
EXCHGID4_FLAG_USE_TRUST_STATEID. A consuming specification defines
binding selection for its layout type; {{sec-flex-device}} defines
this document's binding.

# Binding to the Flexible File v1 Layout {#sec-flex-files}

## Device Information and Compatibility {#sec-flex-device}

This binding uses the device and layout structures of {{RFC8435}}.
Its zero client-tag requirement applies to this flexible file v1
binding. Other specifications define their own tag requirements
under {{sec-other-bindings}}.
The metadata server MUST advertise a trusted-stateid data server with
ffdv_version equal to 4, ffdv_minorversion equal to 2, and
ffdv_tightly_coupled equal to TRUE. It MUST confirm support as
specified in {{sec-discovery}} before issuing a layout that relies on
this binding.

The client MUST use NFSv4.2 and negotiate the feature in
{{sec-feature-negotiation}} with both the metadata server and each
data server. Requesting LAYOUT4_FLEX_FILES under that negotiated
metadata server clientid4 asserts support for this binding, including
identity isolation and {{sec-flex-recovery}}. The metadata server
MUST NOT issue this binding to a clientid4 without that negotiation.

For that clientid4, the combination of LAYOUT4_FLEX_FILES, NFSv4.2
device version, and ffdv_tightly_coupled equal to TRUE selects this
binding. The metadata server MUST NOT issue an indistinguishable
legacy tightly coupled device under that clientid4. Other device
versions and loosely coupled devices retain their original rules.
Without negotiation, the existing coupling boolean does not select
this protocol. A client that needs a different selection establishes
a clientid4 with the corresponding feature setting.

The single ffds_stateid in ff_data_server4 applies to every
corresponding ffds_fh_vers entry. The metadata server MUST NOT
combine a loosely coupled choice requiring the anonymous stateid and
a trusted-stateid choice requiring a registered stateid under the
same ff_data_server4. It MUST use separate device IDs and layout
entries when those choices require different stateids.

NFSv3 {{RFC1813}} storage devices remain loosely coupled. A device
that lacks this control protocol can use the original loose model
or another established tight-coupling control protocol. A deployment
requiring trusted-stateid authorization MUST NOT fall back to
synthetic credentials without an explicit policy decision.

## Stateid and Authorization Scope {#sec-flex-stateid}

The metadata server MUST allocate a trusted stateid for each
independent data-access grant and place it in ffds_stateid for the
corresponding data servers. It MUST register that value through
TRUST_STATEID before returning the grant. The trusted stateid's other
field MUST differ from the layout stateid's other field. Different
authorizing identities MUST receive distinct trusted stateids.

The client MUST use ffds_stateid for READ and WRITE against the
corresponding data server filehandle. It MUST NOT substitute the
layout stateid or a metadata server open, lock, or delegation stateid
for that value. Conversely, it MUST use the layout stateid in
LAYOUTGET, LAYOUTRETURN, LAYOUTCOMMIT, and LAYOUTERROR where those
operations require it. It MUST NOT substitute a trusted stateid in
those layout-management arguments.

The initial binding specified here supports whole-file layouts. The
metadata server MUST issue grants covering offset zero through
NFS4_UINT64_MAX, with a specified iomode for each grant. The metadata
server MUST retain each grant's authorizing identity, iomode,
coverage, trusted stateid, device and filehandle mapping, and
association with the owning client's layout-control scope. The
three control operations carry no byte-range
authorization, so a partial layout alone cannot limit data server
admission to a smaller range. A consuming extension can define
range-limited authorization separately.

Layout stateid sequencing on the metadata server remains governed by
{{Section 12.5.3 of RFC8881}}. All identity-specific acquisitions in
the same client, file, and layout-type scope share that layout state
and its sequencing. The metadata server MUST set a trusted stateid's
seqid to zero for this binding. A data server recognizes its
authorization by the other field under {{sec-registration}}. Layout
sequence changes do not change a trusted stateid or its permissions.

A metadata server MUST NOT narrow a live grant in place. Before
relying on reduced authorization, it MUST revoke and drain the
superseded trusted grants under {{sec-revocation}}. A replacement
grant uses a fresh trusted stateid distributed by LAYOUTGET. Other
identities' grants and the common layout state can remain live.
The client MUST resolve any uncertain data request under normal
session, write-recovery, and fencing rules before resubmitting it
with a replacement trusted stateid, even on the same data server.

The client MUST request LAYOUTGET under the authorizing identity
that will perform data I/O. For RPCSEC_GSS, the metadata server MUST
authorize that authenticated principal and register the same
principal in tsa_principal. A layout obtained under a machine
principal does not authorize data I/O under a different user's
principal. For AUTH_SYS, the metadata server MUST authorize the
request's uid and group context and retain that context in its
grant records. It MUST NOT change the authorizing identity of a
live grant.

The client MUST associate each cached layout with its authentication
flavor and authorizing identity. It MUST NOT reuse one identity's
cached layout, registered stateid, or RPC credentials to perform
another identity's data I/O. Successful OPEN or ACCESS for another
identity does not transfer the first identity's layout authorization.
The client MUST obtain independent authorization for that identity.

The metadata server assigns one layout stateid per client, file, and
layout type, as specified in {{Section 8.2.1 of RFC8881}}. That
common control state does not limit the number of active trusted
stateids. The metadata server and data servers MUST support
concurrent independently authorized grants for different identities
in that scope, subject to resource and ordinary access constraints.
The metadata server MUST authorize each acquisition independently;
possession of the common layout stateid does not establish another
identity's permission to access the file.

Identity-specific layout bodies for overlapping coverage MUST
describe the same physical file mapping and stripe geometry. Their
different ffds_stateid values represent different authorization
grants, not conflicting storage mappings. The client MUST retain the
authorizing identity, iomode, and data server filehandle association
of each trusted stateid when processing overlapping LAYOUTGET
results. It MUST NOT overwrite one identity's authorization with
another's token. Ordinary pNFS sequencing and recall requirements
continue to govern changes to the common layout.

Background I/O, writeback, and data retries MUST retain the original
grant's authorizing identity. If its credentials expire, the client
MUST refresh credentials for that same identity or stop the affected
data I/O and use the applicable recovery procedures. It MUST NOT
substitute another identity's credentials. The same restriction
applies to data access enabled by a delegation.

Layout ownership and housekeeping follow the owning NFSv4 client's
normal rules. LAYOUTRETURN, LAYOUTERROR, lease renewal, and callback
responses use the authority and protection required by their base
protocols. They do not require a live data-I/O credential for the
grant's authorizing identity and do not authorize a change to it.

## Grant and Data I/O {#sec-flex-grant}

For each data server in an identity's proposed layout grant, the
metadata server sends a compound of the following form:

~~~
SEQUENCE + PUTFH(ds_filehandle) + TRUST_STATEID(
    tsa_stateid       = trusted_stateid,
    tsa_pnfs_clientid = clientid_at_mds,
    tsa_client_id     = 0,
    tsa_iomode        = layout_iomode,
    tsa_expire        = client_lease_deadline,
    tsa_principal     = authorized_principal_or_empty)
~~~

The metadata server MUST obtain successful registrations for every
stripe member of every mirror it returns. If a complete mirror fails
registration, the metadata server MAY omit that mirror if the
remaining complete mirrors satisfy its durability policy. It MUST NOT
omit stripe members in a way that changes the file's stripe mapping.
If no permissible layout remains, it MUST return
NFS4ERR_LAYOUTTRYLATER and withdraw any unused registrations.

Clients send ordinary NFSv4 READ and WRITE operations. On a binding
filehandle, the data server MUST return NFS4ERR_BAD_STATEID if the
clientid4 of the data session has not negotiated the feature. It MUST NOT
return NFS4ERR_TRUST_REQUIRED on such a session. Before
admitting one under this binding, the data server MUST verify:

1. The filehandle selects the authorized issuer and file.
2. The presented stateid selects a live, unrevoked trust entry.
3. The grant is unexpired and the principal-binding checks in
   {{sec-principals}} succeed.
4. The operation is permitted by the registered iomode. READ
   is permitted by READ and RW entries; WRITE requires RW.
5. The normal credential and file access checks required by
   {{Section 2.2 of RFC8435}} succeed.

For missing authorization, the data server MUST select
NFS4ERR_TRUST_REQUIRED or NFS4ERR_BAD_STATEID according to
{{sec-ds-recovery}}. Known expired or revoked authorization MUST
result in NFS4ERR_BAD_STATEID. The data server MUST return
NFS4ERR_ACCESS for a failed principal binding or an operation outside
the registered mode. Other file and credential errors retain their
normal meanings.

The tightly coupled file ownership, mode, and ACL requirements of
{{Section 2.2 of RFC8435}} remain applicable. A trusted stateid
does not by itself bypass those checks. Clients MUST ignore the
synthetic ffds_user and ffds_group values for these devices, as
specified for tight coupling in {{Section 5.1 of RFC8435}}.

COMMIT has no stateid argument. It retains its normal filehandle,
credential, and durability semantics for writes already accepted by
the data server. It does not install authorization or permit a new
WRITE after revocation. The LAYOUTCOMMIT responsibilities in
{{Section 2.1 of RFC8435}} remain applicable.

This binding authorizes client READ and WRITE and permits COMMIT as
specified above. A data server MUST reject other client operations
that read or modify file data, inspect allocation, allocate storage,
or acquire data-access state on these filehandles with NFS4ERR_NOTSUPP.
This includes READ_PLUS, SEEK, ALLOCATE, DEALLOCATE, WRITE_SAME,
CLONE, COPY, OPEN, and LOCK. A Standards Track extension can enable
additional operations by specifying their trust-admission and
recovery rules, including the errors allowed for each operation.

Session and filehandle operations and read-only attribute queries
retain their base protocol rules. Operations with stateids cannot
bypass the trust checks by selecting another stateid type. File
changes through the metadata server and its authenticated backend
access remain metadata server operations.

## Recall, Return, and Authorization Failure {#sec-flex-recovery}

The metadata server recalls layouts using the existing callbacks.
A recall or LAYOUTRETURN applies to the common layout coverage and
iomode across all authorizing identities in its client/file/type
scope. Identity-specific cached bodies are not independently
returnable references to that common layout. The client MUST
coordinate affected I/O and callback handling across all of them.
Returning READ coverage does not release still-held RW coverage;
LAYOUTIOMODE4_ANY includes both modes.

When common coverage is withdrawn, the metadata server MUST withdraw
the associated trusted grants across identities, or establish their
expiry and drain barriers, before relying on that withdrawal for
conflicting access. A lease expiry or unanswered recall requires
the barrier in {{sec-revocation}}. Discarding one identity's cached
authorization does not by itself return the common layout.

On NFS4ERR_TRUST_REQUIRED, the client MUST suspend the affected data
I/O and report the error using LAYOUTERROR
({{Section 15.6 of RFC7862}}). The report uses the metadata server
filehandle, current layout stateid, affected byte range, device ID,
and the operation that returned the error. The client MUST maintain
one recovery attempt per trusted stateid and device. Further I/O
using that trusted stateid joins the existing attempt. Each attempt
MUST be covered by a LAYOUTERROR report. The client MAY coalesce
reports for active attempts in the same common layout/device scope.
It MUST NOT send another report merely because a data retry receives
the same error. Retransmission of an unanswered report follows the
normal NFSv4 session rules.

A metadata server implementing this binding MUST support processing
that report. It MUST verify that the reporting client holds the
identified common layout coverage, that the device belongs to it,
and that the client's lease remains valid. LAYOUTERROR identifies
that common scope, not the failed trusted stateid or principal.
The metadata server MUST use its own records to identify all
still-live trusted grants associated with the scope and device and
attempt to restore their original bindings through TRUST_STATEID.
It MUST revalidate each grant's identity, mode, coverage, expiry,
and withdrawal status immediately before installation and apply the
registration/revocation ordering in {{sec-revocation}}. Superseded,
expired, and revoked grants MUST be excluded. It MUST coalesce
concurrent reports for the same common scope and device while
restoration is pending. When the scope checks fail, normal layout
revocation and recovery apply.

Restoration MUST retain each grant's original authorizing identity
and mode and MUST NOT extend access beyond the client's current
lease. The metadata server MUST NOT derive a replacement data
principal from the reporting RPC's credentials or add another
principal because that user encountered the error. The client MUST
perform restoration retries under the original identity as required
by {{sec-flex-stateid}}.

LAYOUTERROR retains the reply semantics in
{{Section 15.6.3 of RFC7862}}. NFS4_OK acknowledges the report; it
does not assert that registration has been restored. A failure to
restore registration MUST NOT be returned as an error in processing
the report. Errors associated with the reported layout stateid or
file retain their base protocol meanings.

{{Section 15.6.4 of RFC7862}} recommends reporting persistent errors
and handling transient problems at the client. Missing registration
requires metadata server authority to restore it; client retries
alone cannot repair the loss. This binding therefore requires the
LAYOUTERROR report even when restoration might complete quickly.
That requirement updates the optional reporting choice in
{{Section 10 of RFC8435}} for this binding. The required NFSv4.2
metadata server path is specified in {{sec-flex-device}}.

The client MUST choose a positive initial retry delay, a finite
maximum delay no smaller than the initial delay, and a positive,
finite total recovery budget. The budget starts
at the first NFS4ERR_TRUST_REQUIRED in the attempt and includes time
spent reporting the error. It MUST NOT be reset by repeated errors,
report replies, or retry timeouts. Within that budget, the client
MUST retry the affected data operation using exponential backoff,
doubling the delay after another NFS4ERR_TRUST_REQUIRED up to the
chosen maximum. It MAY add jitter. Each retry MUST be a new NFSv4
request under normal session sequencing, rather than a replay of
the completed request that returned the error.

The client can retain its layout view while bounded recovery is in
progress. It MUST continue its normal lease renewal and callback
processing. A recall, layout withdrawal, or loss of the client's
lease MUST end the retry attempt and invoke the applicable normal
recovery. A successful data operation using the affected trusted
stateid ends that attempt. Another trusted stateid's success MUST
NOT end or reset it. A different data-operation error ends the
affected attempt and follows that error's recovery rules. A
LAYOUTERROR error concerning the common layout stateid or file
invokes the applicable layout-scope recovery rules.

If the budget expires or the report cannot be delivered, the client
MUST stop issuing new restoration retries. It MUST resolve any
unanswered data request under the normal NFSv4 session, write
recovery, and fencing rules before returning the layout or retrying
the I/O through another path. The budget bounds new restoration
retries; it does not permit abandoning a WRITE whose execution is
uncertain.

After resolving outstanding requests, the client MUST discard the
failed trusted grant from the affected identity's I/O cache. It can
request replacement authorization through LAYOUTGET under that
identity or use I/O through the metadata server where permitted.
While common layout state remains held, LAYOUTGET uses its current
layout stateid and does not create another layout-control scope.
A new request is subject to the existing grant-path failure rules.

For NFS4ERR_BAD_STATEID and other per-grant authorization errors,
the client MUST report the error through LAYOUTERROR, using the
common layout stateid, affected range, device, and failed operation.
It MUST stop using the affected trusted stateid and discard that
identity's cached grant. It MUST obtain new
authorization before resuming data server I/O for that grant. It
MUST resolve uncertain data requests before using a replacement
token or another I/O path. A per-grant failure MUST NOT by itself
cause LAYOUTRETURN of common coverage still used by other valid
grants. Errors requiring layout-scope recovery continue to use
the normal recall and return procedures.

This per-grant authorization recovery updates the reporting and
recall requirements in {{Section 7 of RFC8435}}. It uses
LAYOUTERROR without requiring common layout return or recall solely
because an identity's trusted grant failed. Storage or mapping
failures that require layout-scope recovery retain Section 7's
normal recall, LAYOUTRETURN, and error-reporting procedures.

A client can return part of a whole-file layout using the normal
LAYOUTRETURN procedures. Such a return does not reduce the rights
stored in a range-free data server entry. The metadata server MUST
NOT rely on a partial return or recall as a data server authorization
reduction. Before granting conflicting access to a returned range,
it MUST revoke and drain every whole-file trusted grant associated
with the withdrawn range and iomode, across authorizing identities,
and recall surviving coverage that would otherwise rely on those
grants. It MUST account separately for any still-held RW coverage
when processing a READ return. Other coverage and its grants remain
subject to the normal conflict rules. Fresh trusted access for a
withdrawn grant requires new whole-file authorization and a fresh
trusted stateid; it does not require retiring unrelated layout
state. Returning a range without a conflicting authorization change
can leave remaining grants live, subject to the client obligations
in {{sec-rfc-relationship}}.

# Bindings Defined by Other Specifications {#sec-other-bindings}

A specification using these control operations MUST define:

- How its layout or another authenticated protocol distributes data
  server filehandles and registered stateids to clients.
- The stateid type, identity scope, sequence handling, and
  authorization lifetime used by its data protocol.
- The operations and I/O modes covered by the registered grant,
  including any range restrictions.
- Any use of tsa_client_id as a compact client identity on data
  operations, and the required match against the registered tag.
- How the authenticated grant request establishes the authorizing
  identity, how clients isolate cached grants by identity, and how
  renewal and recovery preserve that identity.
- Its response to expiry, revocation, data server failure, and
  metadata server failure.
- Whether NFS4ERR_TRUST_REQUIRED is allowed for its data operations,
  and how clients report it and bound their restoration retries.
- The handling of locks and other resources when authorization is
  withdrawn.
- The client and server capability checks needed to select that
  binding without exposing an incompatible client to new semantics.

Those definitions depend on this document. This document does not
require their layout structures, operations, or resource models.
In particular, a binding with persistent writer identities or
repair locks specifies those behaviors in its own document.

# XDR Description {#sec-xdr}

The base types are defined in {{RFC7863}} using XDR {{RFC4506}}.
The declarations below extend that XDR. Lines beginning with
three slash characters can be extracted as the new declarations.
The enum and dispatch fragments show additions to existing types;
they are not replacement definitions of those types.

The code components in this document are subject to the Revised
BSD License specified in the IETF Trust Legal Provisions Relating
to IETF Documents. The copyright notice and license provisions
of this document apply to the extracted code.

## Feature Flags {#sec-feature-bit}

The following flags are added to EXCHANGE_ID's eia_flags and eir_flags
for NFSv4.2:

~~~ xdr
/// const EXCHGID4_FLAG_USE_TRUST_STATEID = 0x00080000;
/// const EXCHGID4_FLAG_USE_PNFS_CONTROL = 0x00400000;
~~~

{{sec-feature-negotiation}} defines their request, result, and
clientid-scoped semantics. Neither flag alters
EXCHGID4_FLAG_MASK_PNFS.

## Error Code {#sec-trust-required}

The following value is added to nfsstat4:

~~~ xdr
/* Add to enum nfsstat4. */
NFS4ERR_TRUST_REQUIRED = 10112
~~~

NFS4ERR_TRUST_REQUIRED indicates that the data server lacks the
registration needed to validate a stateid in an issuer context
affected by authorization-state loss. It does not assert that the
presented stateid was previously valid. The selection rules appear
in {{sec-ds-recovery}}.

This binding adds NFS4ERR_TRUST_REQUIRED to the allowed errors for
READ and WRITE against its data server filehandles. A data server
MUST return it before performing the affected operation's data
access or modification. It MUST NOT return it for the three control
operations. A consuming specification can allow it for additional
data operations by defining the required recovery behavior.

The client reports the error in LAYOUTERROR's de_status and follows
the bounded retry procedure in {{sec-flex-recovery}}. No change to
the LAYOUTERROR arguments or results is required.

## Operation Numbers and Dispatch

The operation numbers are retained from the original proposal:

~~~ xdr
/* Add to enum nfs_opnum4. */
OP_TRUST_STATEID       = 89,
OP_REVOKE_STATEID      = 90,
OP_BULK_REVOKE_STATEID = 91
~~~

The following arms are added to nfs_argop4:

~~~ xdr
case OP_TRUST_STATEID:
    TRUST_STATEID4args optrust_stateid;
case OP_REVOKE_STATEID:
    REVOKE_STATEID4args oprevoke_stateid;
case OP_BULK_REVOKE_STATEID:
    BULK_REVOKE_STATEID4args opbulk_revoke_stateid;
~~~

The following arms are added to nfs_resop4:

~~~ xdr
case OP_TRUST_STATEID:
    TRUST_STATEID4res optrust_stateid;
case OP_REVOKE_STATEID:
    REVOKE_STATEID4res oprevoke_stateid;
case OP_BULK_REVOKE_STATEID:
    BULK_REVOKE_STATEID4res opbulk_revoke_stateid;
~~~

## Operation 89: TRUST_STATEID {#sec-trust-stateid}

### ARGUMENTS

~~~ xdr
/// struct TRUST_STATEID4args {
///     /* CURRENT_FH: file; root only for the probe */
///     stateid4        tsa_stateid;
///     clientid4       tsa_pnfs_clientid;
///     uint32_t        tsa_client_id;
///     layoutiomode4   tsa_iomode;
///     nfstime4        tsa_expire;
///     utf8str_cs      tsa_principal;
/// };
~~~
{: #fig-trust-args title="TRUST_STATEID arguments"}

### RESULTS

~~~ xdr
/// union TRUST_STATEID4res switch (nfsstat4 tsr_status) {
/// case NFS4_OK:
///     void;
/// default:
///     void;
/// };
~~~
{: #fig-trust-res title="TRUST_STATEID result"}

### DESCRIPTION

The authenticated metadata server registers or renews authorization
on the current data server filehandle. The data server applies the
control-session checks in {{sec-control-session}} before processing
the request. Normal registration follows {{sec-registration}}; the
exact capability probe follows {{sec-discovery}}.

tsa_stateid:
: The metadata-server-selected stateid for the grant. Its other field
  names the authorization. Special stateids are invalid except for
  the deliberately rejected capability probe.

tsa_pnfs_clientid:
: The target client's nonzero clientid4 at the issuing metadata
  server. The data server records it for issuer-scoped bulk
  revocation. It is zero only in the capability probe.

tsa_client_id:
: The opaque client tag defined in {{sec-registration}}. It is
  zero for the RFC 8435 flexible file v1 binding in
  {{sec-flex-files}} and for the capability probe. A consuming
  specification can require a nonzero tag for its own data
  operations; this binding's zero-tag requirement does not apply
  to those operations.

tsa_iomode:
: LAYOUTIOMODE4_READ or LAYOUTIOMODE4_RW. The data server MUST reject
  LAYOUTIOMODE4_ANY or another value with NFS4ERR_INVAL.

tsa_expire:
: The expiry of the grant, computed and checked as
  specified in {{sec-expiry}}. The data server MUST reject a
  tsa_expire.nseconds value outside the range zero through 999999999 with
  NFS4ERR_INVAL.

tsa_principal:
: The authorized data principal, or the empty string for the
  AUTH_SYS model, as defined in {{sec-principals}}. A normal
  request containing a principal outside the data server's configured
  naming syntax MUST fail with NFS4ERR_INVAL. The field carries no
  GSS mechanism identifier; mechanism compatibility follows
  {{sec-principals}}.

The operation returns only a status. Successful registration returns
NFS4_OK. It does not create a data-server-generated stateid, open
state, or delegation. Repeating the same successful request is
idempotent while the authorization remains live. Expiry and
revocation take precedence over replaying its authorization effect.

The data server MUST return NFS4ERR_ISDIR for a directory other than
the probe root, NFS4ERR_SYMLINK for a symbolic link, and
NFS4ERR_WRONG_TYPE for another object that is not NF4REG. An
implementation MUST NOT restrict this operation to a file format
defined by a consuming extension.

### RESPONSE CODES

NFS4_OK:
: The binding is registered or renewed.

NFS4ERR_ACCESS:
: The authenticated issuer is not authorized for this file.

NFS4ERR_BADXDR:
: The request could not be decoded.

NFS4ERR_BAD_STATEID:
: The stateid is special outside the exact probe, or identifies
  authorization that expired, was revoked, or cannot safely be
  restored under {{sec-ds-recovery}}.

NFS4ERR_DELAY:
: The data server cannot complete the operation at this time. The
  metadata server can retry while the grant remains authorized.

NFS4ERR_INVAL:
: The exact probe was recognized, or a normal request has invalid
  arguments, conflicting immutable fields, or an expired deadline.

NFS4ERR_NOTSUPP:
: The operation is recognized but this protocol is unsupported.

NFS4ERR_PERM:
: The request was not received on an authorized metadata server
  control session.

Applicable filehandle, object-type, resource, session, and security
errors from the base protocol can also be returned. A server that
does not recognize the operation can return NFS4ERR_OP_ILLEGAL.

## Operation 90: REVOKE_STATEID {#sec-revoke-stateid}

### ARGUMENTS

~~~ xdr
/// struct REVOKE_STATEID4args {
///     /* CURRENT_FH: file */
///     stateid4        rsa_stateid;
/// };
~~~
{: #fig-revoke-args title="REVOKE_STATEID arguments"}

### RESULTS

~~~ xdr
/// union REVOKE_STATEID4res switch (nfsstat4 rsr_status) {
/// case NFS4_OK:
///     void;
/// default:
///     void;
/// };
~~~
{: #fig-revoke-res title="REVOKE_STATEID result"}

### DESCRIPTION

The authenticated metadata server withdraws the grant identified by
rsa_stateid on the current data server filehandle. The data server
scopes the request to that issuer and matches the stateid's other
field. It removes the grant's principal binding and completes
the admission and I/O barrier in {{sec-revocation}} before returning
NFS4_OK.

rsa_stateid:
: The registered stateid to revoke. The seqid does not select a
  different authorization. Special stateids MUST be rejected
  with NFS4ERR_INVAL.

The operation is idempotent. An absent entry returns NFS4_OK, subject
to completing any outstanding I/O and maintaining the revocation
ordering required by {{sec-revocation}}. A data server MUST NOT
affect an entry belonging to another issuer.

### RESPONSE CODES

NFS4_OK:
: The grant is absent and the revocation barrier is complete.

NFS4ERR_ACCESS:
: The issuer is not authorized for this file.

NFS4ERR_BADXDR:
: The request could not be decoded.

NFS4ERR_DELAY:
: The barrier or another prerequisite cannot yet be completed.

NFS4ERR_INVAL:
: rsa_stateid is a special stateid.

NFS4ERR_NOTSUPP:
: The operation is recognized but unsupported.

NFS4ERR_PERM:
: The request was not received on an authorized metadata server
  control session.

Applicable filehandle, object-type, resource, session, and security
errors from the base protocol can also be returned.

## Operation 91: BULK_REVOKE_STATEID {#sec-bulk-revoke-stateid}

### ARGUMENTS

~~~ xdr
/// struct BULK_REVOKE_STATEID4args {
///     clientid4       brsa_clientid;
/// };
~~~
{: #fig-bulk-revoke-args title="BULK_REVOKE_STATEID arguments"}

### RESULTS

~~~ xdr
/// union BULK_REVOKE_STATEID4res switch (nfsstat4 brsr_status) {
/// case NFS4_OK:
///     void;
/// default:
///     void;
/// };
~~~
{: #fig-bulk-revoke-res title="BULK_REVOKE_STATEID result"}

### DESCRIPTION

The authenticated metadata server withdraws all of its grants for one
target client at this data server, across filehandles. This operation
does not use the current filehandle and does not require PUTFH.

brsa_clientid:
: The target clientid4 in the issuer's namespace. Zero selects every
  target client of the calling issuer. It does not select another
  issuer's entries or the metadata server's data server control
  clientid4.

The data server MUST match both the authenticated issuer and the
requested target scope. It MUST complete the barrier in
{{sec-revocation}} for every affected entry before returning NFS4_OK.
Other issuers' entries remain unchanged. An authorized replacement
metadata server uses the issuer recovery policy described in
{{sec-mds-recovery}}.

The operation is idempotent. An empty target scope returns NFS4_OK
after the required ordering and drain barriers are satisfied. A
partial failure MUST NOT be reported as NFS4_OK. The metadata server
can retry without restoring entries already removed.

### RESPONSE CODES

NFS4_OK:
: Every entry in the selected issuer and client scope is absent,
  and its revocation barrier is complete.

NFS4ERR_BADXDR:
: The request could not be decoded.

NFS4ERR_DELAY:
: The data server has not completed all required barriers.

NFS4ERR_NOTSUPP:
: The operation is recognized but unsupported.

NFS4ERR_PERM:
: The request was not received on an authorized metadata server
  control session.

Applicable resource, session, and security errors from the base
protocol can also be returned.

# Security Considerations {#sec-security}

## Control Authority

TRUST_STATEID grants access and the revocation operations withdraw
it. A data server relies on the authenticated issuer policy and
protected control channel in {{sec-control-session}}. A self-declared
pNFS role flag is insufficient. An issuer authorized for one export
does not thereby acquire authority for another export.

The metadata server is trusted to authorize the correct target
client, principal, mode, and expiry. A compromised authorized
metadata server can misuse that authority within its scope. This
protocol does not validate a metadata server's access-control
decisions independently.

## Data Identity and Access Checks

A registered stateid identifies authorization; it is not a
cryptographic authentication mechanism. RPCSEC_GSS bindings
require the authenticated principal check in {{sec-principals}}.
AUTH_SYS bindings retain their client-machine trust assumptions.
TLS machine authentication alone does not establish the identity
of every local user issuing RPCs through that machine.

The per-identity cache and data-I/O requirements in
{{sec-flex-stateid}} prevent a conforming client from using another
user's grant. RPCSEC_GSS additionally binds the data RPC to the
single registered principal at the data server. AUTH_SYS does not
provide that authenticated per-user binding; it relies on correct
client credential handling and the data server's uid/group and file
access checks. The empty tsa_principal value does not convey a
server-verifiable uid/group binding through these control operations.
The control protocol retains AUTH_SYS's client-machine trust model.
The RPCSEC_GSS case provides the authenticated principal binding.

The target clientid4 groups grants for revocation. This binding does
not independently authenticate the metadata server client incarnation
on a data server data session. A GSS principal check identifies a
principal; several client machines can use the same principal.
Targeted revocation withdraws the registered stateids for the
selected client, but it does not prove which machine presented one.
Stronger data-session binding requires an additional mechanism
specified by a consuming protocol.

The Flexible File binding retains file access checks and client
responsibilities under {{sec-flex-files}}. Principal registration
does not grant a right to ignore data server ownership, mode, or ACL
checks. The RPCSEC_GSS support already described for tightly coupled
Flexible File deployments in {{Section 15.1.2 of RFC8435}} remains
relevant. The synthetic-credential limitation in
{{Section 15.1.1 of RFC8435}} concerns the loosely coupled model.

## Replay, Expiry, and Recovery

ONC RPC {{RFC5531}} and NFSv4 session mechanisms provide the base
request framework. RPCSEC_GSS or TLS supplies control-channel
integrity. NFSv4 replay protection does not replace the cross-session
ordering, fresh-stateid, and revocation requirements in
{{sec-revocation}}. A previously accepted registration MUST NOT
become a new authorization after it has been withdrawn.

Clock skew can extend access unless the conservative expiry rule in
{{sec-expiry}} is applied. Lost revocation responses require the
metadata server to establish a barrier before conflicting access is
allowed. Recovery does not confer permission to reconstruct
authorization from an untrusted client request.

NFS4ERR_TRUST_REQUIRED does not prove that the client held a valid
grant. A metadata server applies the validation requirements in
{{sec-flex-recovery}} before restoring registration. A client cannot
use the error report to select a new device, principal, or set of
rights. Only a protected control operation restores authorization.

The distinct error can disclose authorization-state loss in the
filehandle's issuer context. Data server endpoint access policy and
ordinary RPC authentication determine which callers can observe
that recovery information. Restricting endpoint access limits the
disclosure of that distinction.

## Resource Limits and Availability

Registrations consume data server resources. Retired stateid records
and outstanding revocation barriers add to
those resources. The data server MUST impose limits per issuer and
target client. It MUST return an applicable resource error, such as
NFS4ERR_RESOURCE, when it cannot accept a registration. It MUST NOT
evict a live authorization or discard required revocation information
in a way that grants access or breaks a barrier.

Synchronous registration makes layout availability depend on data
server responses. The metadata server MUST bound its registration
attempts and use the failure behavior in {{sec-layoutget}}. Cached
layouts reduce registration frequency, but renewal and recovery still
consume control traffic. A deployment can reserve control resources
for revocation so that new registrations do not prevent withdrawal of
existing access.

Missing-registration reports can trigger control traffic. The
metadata server MUST bound outstanding restoration work per client
and issuer. Client backoff and the fixed recovery budget in
{{sec-flex-recovery}} limit repeated data requests; they do not
replace metadata server resource limits.

## Privacy and Downgrade Policy

Control requests expose client identities, principal names,
filehandles, and authorization lifetimes. Deployments requiring
confidentiality for that metadata MUST use RPCSEC_GSS privacy or
TLS for the control channel. Data-path confidentiality is governed
by the data protocol and its selected security service.

Failure of capability discovery does not authorize an automatic
policy downgrade. A metadata server configured to require this
protocol follows the restriction in {{sec-discovery}}. Selecting a
loose model under a different deployment policy retains that model's
security properties and fencing scope.

# IANA Considerations

This document requires no IANA actions. It retains the existing
LAYOUT4_FLEX_FILES layout type and introduces no registry.
The NFSv4.2 operation numbers 89, 90, and 91 are specified in this
Standards Track document under the extension rules of {{RFC8178}}.
The EXCHGID4_FLAG_USE_TRUST_STATEID and
EXCHGID4_FLAG_USE_PNFS_CONTROL flags are defined by this document
under the same rules.
The error value NFS4ERR_TRUST_REQUIRED (10112) is also defined by
this document and does not extend an IANA registry.

# Acknowledgments

This protocol was separated from earlier Flexible File extension
work so that its control operations and RFC 8435 binding can be
reviewed and implemented independently. The pNFS requirements
discussion in {{RFC8434}} provides background on the division
between metadata and storage protocols. This document uses
{{RFC8881}} for the published NFSv4.1 specification.

--- back
