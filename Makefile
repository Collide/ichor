# bloodline — operational targets (kept in sync with the service registry)
export PATH := $(HOME)/.blood/bin:$(PATH)

SEEDS ?= 512
CORPUS ?= ../irc/laboratory/harness/seeds

## health: repo health snapshot (gates + coverage + ledger + binary)
##         — one single output to paste into docs/README or a status report
health:
	@echo "== ichor health · $$(date -u +%F) =="
	@export PATH="$(HOME)/.blood/bin:$$PATH"; \
	blood check >/dev/null 2>&1 && echo "check: ok" || echo "check: FAIL"; \
	blood test 2>&1 | grep -oE "picked=[0-9]+ .*failed=[0-9]+" | head -1; \
	blood lint 2>&1 | tail -1
	@python3 scripts/coverage_inventory.py 2>/dev/null | grep -E "^\*\*implemented"
	@echo "ledger: $$(wc -l < benchmarks/ledger.jsonl) corridas · ultima $$(tail -1 benchmarks/ledger.jsonl | python3 -c 'import json,sys; print(json.load(sys.stdin).get("ts","?"))' 2>/dev/null || echo '?')"
	@echo "binary: $$(stat -c %s dist/ichor-ircd 2>/dev/null || echo "?") bytes"

## coverage: upstream command inventory (UnrealIRCd) vs ichor
coverage:
	python3 scripts/coverage_inventory.py

## gates: check + test + lint (the gate for every commit)
gates:
	blood check && blood test && blood lint

## fuzz: property tests with N seeds (SEEDS=2048 for a long run)
fuzz:
	blood test --seeds $(SEEDS)

## corpus: parser against UnrealIRCd's libFuzzer corpus (BL-B4)
corpus:
	blood run -- $(CORPUS)

## bench: gates + fuzz + corpus + micro (ns/op) + JSONL row in benchmarks/ledger.jsonl
bench:
	bash scripts/bench.sh $(SEEDS)

## ircd: start the experimental ircd (port bloodline-ircd = 34122)
ircd:
	blood run -- ircd

## micro: cost per message in ns/op (parse/format/roundtrip, BL-B6)
micro:
	blood bench

## demo: functional README example (blood.so)
demo:
	blood run

## smoke-ircd: E2E with a raw client against the ircd (starts and stops the server)
smoke-ircd:
	@systemctl --user restart bloodline-ircd
	@sleep 3
	@python3 scripts/smoke_ircd.py

## lounge-up: test theLounge instance (bloodline-lounge, :34242)
lounge-up:
	systemctl --user start thelounge-bloodline

## lounge-down: stop the test instance
lounge-down:
	systemctl --user stop thelounge-bloodline

## lounge-status: status of the test instance
lounge-status:
	systemctl --user is-active thelounge-bloodline

## ircd-bg: start the ircd in background (log /tmp/bloodline-ircd.log)
ircd-bg:
	systemctl --user start bloodline-ircd

## ircd-down: stop the background ircd
ircd-down:
	systemctl --user stop bloodline-ircd

## lab-up: ircd + theLounge up, ready for manual testing (http://127.0.0.1:34242)
lab-up: ircd-bg lounge-up

## deploy: idempotent install (build + units + config + health) — re-runnable
deploy:
	bash scripts/deploy.sh
