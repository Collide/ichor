# bloodline — puertos operativos (también declarados en L0KL vía commands_sync)
export PATH := $(HOME)/.blood/bin:$(PATH)

SEEDS ?= 512
CORPUS ?= ../irc/laboratory/harness/seeds

## health: snapshot de salud del repo (gates + cobertura + ledger + binario)
##         — una sola salida para pegar en docs/README o en un status report
health:
	@echo "== ichor health · $$(date -u +%F) =="
	@export PATH="$(HOME)/.blood/bin:$$PATH"; \
	blood check >/dev/null 2>&1 && echo "check: ok" || echo "check: FAIL"; \
	blood test 2>&1 | grep -oE "picked=[0-9]+ .*failed=[0-9]+" | head -1; \
	blood lint 2>&1 | tail -1
	@python3 scripts/coverage_inventory.py 2>/dev/null | grep -E "^\*\*implemented"
	@echo "ledger: $$(wc -l < benchmarks/ledger.jsonl) corridas · ultima $$(tail -1 benchmarks/ledger.jsonl | python3 -c 'import json,sys; print(json.load(sys.stdin).get("ts","?"))' 2>/dev/null || echo '?')"
	@sz=$$(stat -c %s dist/ichor-ircd 2>/dev/null || echo 0); \
	budget=716800; \
	if [ "$$sz" -le "$$budget" ]; then echo "binary: $$sz bytes · budget 700 KiB ✓ ($$(( budget - sz )) bytes libres)"; \
	else echo "binary: $$sz bytes · BUDGET EXCEDIDO (+$$(( sz - budget )) bytes sobre 700 KiB)"; fi

## coverage: inventario de comandos upstream (UnrealIRCd) vs ichor (BLOODLINE-027)
coverage:
	python3 scripts/coverage_inventory.py

## proto-bench: generacion de tests de protocolo con modelo gratis (BLOODLINE-027)
proto-bench:
	audit06 benchmark matrix run --yes \
	  --tasks benchmarks/tasks-protocol-coverage.yaml \
	  --matrix benchmarks/matrix-free.yaml \
	  --ledger $(HOME)/.local/state/audit06/benchmarks/runs-ichor-proto.jsonl

## gates: check + test + lint (puerta de cada commit)
gates:
	blood check && blood test && blood lint

## fuzz: property tests con N seeds (SEEDS=2048 para corrida larga)
fuzz:
	blood test --seeds $(SEEDS)

## corpus: parser contra el corpus libFuzzer de UnrealIRCd (BL-B4)
corpus:
	blood run -- $(CORPUS)

## bench: gates + fuzz + corpus + micro (ns/op) + fila JSONL en benchmarks/ledger.jsonl
bench:
	bash scripts/bench.sh $(SEEDS)

## ircd: arranca el ircd experimental (puerto L0KL bloodline-ircd = 34122)
ircd:
	blood run -- ircd

## micro: costo por mensaje en ns/op (parse/format/roundtrip, BL-B6)
micro:
	blood bench

## demo: ejemplo funcional del README (blood.so)
demo:
	blood run

## smoke-ircd: E2E con cliente crudo contra el ircd (arranca y para el server)
smoke-ircd:
	@systemctl --user restart bloodline-ircd
	@sleep 3
	@python3 scripts/smoke_ircd.py

## lounge-up: instancia theLounge de prueba (L0KL bloodline-lounge, :34242)
lounge-up:
	systemctl --user start thelounge-bloodline

## lounge-down: para la instancia de prueba
lounge-down:
	systemctl --user stop thelounge-bloodline

## lounge-status: estado de la instancia de prueba
lounge-status:
	systemctl --user is-active thelounge-bloodline

## ircd-bg: arranca el ircd en background (log /tmp/bloodline-ircd.log)
ircd-bg:
	systemctl --user start bloodline-ircd

## ircd-down: para el ircd en background
ircd-down:
	systemctl --user stop bloodline-ircd

## lab-up: ircd + theLounge arriba, listo para prueba manual (http://127.0.0.1:34242)
lab-up: ircd-bg lounge-up

## deploy: instalación idempotente (build + units + config + health) — re-corrible
deploy:
	bash scripts/deploy.sh
