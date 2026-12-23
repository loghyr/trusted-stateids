# Independent review resolution

The 2026-12-23 review examined control commit 983d2f32b5cc against
original flexfiles-v2 commit a3dbc868a867. Claude Opus 5.5 and a
separate Codex GPT-6 instance supplied independent reports. Agent 12
consolidated the findings; the author requested the corrections.

| Finding | Resolution |
|---|---|
| STRUCTURE-1: client awareness | 8f3e5cdea959: EXCHANGE_ID feature, fixed clientid scope, unambiguous device selection |
| SEC-1: lost principal comparison | 1a05679ec54c: exact GSS display-name contract |
| SEC-2: clock discontinuities | 811720eaeb63: elapsed deadlines and old-request withdrawal |
| RFC2119-1: expired grant transition | 184b9e86a957: terminal expiry and retained history |
| RFC2119-2: additional operations | 398f6054dbad: specified initial operation set and rejection |
| STRUCTURE-2: reporting prerequisites | 0fac989fe34f: metadata path and RFC 8435 Section 10 |
| XREF-1: consuming migration | flexfiles-v2 2db1ab18108a and 2d476dab0d01: imported ownership and explicit v2 binding |
| XREF-2: layout ownership citation | 761ef970b25a: RFC 8881 Section 8.2.1 |
| XDR-1: expiry member name | a531b2b992f0: tsa_expire.nseconds |
| EDITORIAL-1: license name | 83027e70f338: Revised BSD License |
| EDITORIAL-2: stale validation claims | fd39e63403e1: revision-scoped historical results |
| SEC-3: recovery information | 86d4a6a7d1fd: disclosure and audience |

The RESOURCE claim was excluded after the author corrected the
review's inference from the NFSv4.1-only XDR comment. The other
excluded observations remain documented in the consolidated review.
No change substitutes a new error for NFS4ERR_RESOURCE.

The follow-up control review found no remaining blocking or important
issue in the implemented lifetime/negotiation changes. Consumer review
also checked the unavailable-member and custody interactions and
confirmed its outstanding findings were resolved. The initial
individual-draft assessment does not certify Standards Track readiness
or implementation interoperability.

The operation numbers remain 89, 90, and 91. Argument wire ordering
and types are unchanged. NFS4ERR_TRUST_REQUIRED remains 10112.
The new OPTIONAL feature bit is proposed at 0x00080000. The consumer's
UNAVAILABLE bit is proposed at 0x20. Publication-time coordination of
those values is still required. There is no new completion message.

The control source, text/HTML/PDF generation, RFC 7863 XDR assembly,
and idnits checks passed. The rendered control text has 35 pages.
Idnits reports zero errors or warnings and three informational comments.
The consumer builds and its allocation/wire comparisons pass; its
idnits warnings include unpublished normative dependencies, including
this control draft, which has not been submitted to Datatracker.

All work is local. No draft was posted and no remote branch was pushed.
