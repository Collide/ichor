# bloodline — puertos operativos (también declarados en L0KL vía commands_sync)
export PATH := $(HOME)/.blood/bin:$(PATH)

SEEDS ?= 512
CORPUS ?= ../irc/laboratory/harness/seeds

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
	@pkill -f "blood run -- ircd" 2>/dev/null || true
	@blood run -- ircd & SRV=$$!; sleep 3; \
	python3 scripts/smoke_ircd.py; RC=$$?; kill $$SRV 2>/dev/null; exit $$RC
