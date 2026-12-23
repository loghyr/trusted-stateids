LIBDIR := lib
INDEX_FORMAT := md
TEXT_PAGINATION := true
DEFAULT_BRANCH := main
DRAFT := draft-haynes-nfsv4-trusted-stateids

include $(LIBDIR)/main.mk

$(LIBDIR)/main.mk:
	git clone -q --depth 10 -b main \
	  https://github.com/martinthomson/i-d-template $(LIBDIR)

.PHONY: ci check-source xdr check-xdr
ci: all check-source xdr

check-source:
	python3 tools/check-source.py $(DRAFT).md

xdr: trusted-stateids.x

trusted-stateids.x: $(DRAFT).md tools/check-xdr.py
	python3 tools/check-xdr.py --extract $< > $@

check-xdr:
	python3 tools/check-xdr.py --draft $(DRAFT).md \
	  --base "$(BASE_NFS4_XDR)"
