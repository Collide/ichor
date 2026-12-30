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

## micro: costo por mensaje en ns/op (parse/format/roundtrip, BL-B6)
micro:
	blood bench

## demo: ejemplo funcional del README (blood.so)
demo:
	blood run
