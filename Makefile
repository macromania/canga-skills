# canga-skills tasks. Evals run only on the owner's machine, never in CI.
SHELL := /bin/bash
export WAZA_TELEMETRY_OPTOUT := 1

SKILL ?=
HARNESS ?= cld
TRIALS ?=
TASK ?=
PYYAML := uv run --quiet --no-project --with 'pyyaml==6.0.2' python3

.PHONY: help check test preflight eval baseline publish regrade improve install-waza dashboard

help:
	@echo "make check                       skill checks, waza check (advisory), leak scan"
	@echo "make test                        unit tests for the repo's scripts"
	@echo "make preflight                   offline waza preflight of every eval"
	@echo "make eval SKILL=x HARNESS=cld    run an eval locally via cld, msc or cdx, grade with waza"
	@echo "make baseline SKILL=x HARNESS=cld  same tasks with no skill installed"
	@echo "make publish SKILL=x HARNESS=cld   eval and write sanitized results to evals/x/results/"
	@echo "make regrade RUN=<id> [PUBLISH=1]  grade a saved run in results/raw/ again (no agent runs)"
	@echo "make improve SKILL=x             one waza dev round on the skill's description"
	@echo "make install-waza                install the pinned, checksum-verified waza"
	@echo "make dashboard                   build cng-orchestrate's dashboard into its assets/ (needs Node)"

check:
	python3 scripts/check_skills.py
	@if command -v waza >/dev/null; then \
	  for d in skills/*/; do waza check "$$d" --no-update-check >/dev/null 2>&1 \
	    && echo "waza check $$d: ok" || echo "waza check $$d: warnings (advisory; non-spec keys are deliberate, see AGENTS.md)"; done; \
	else echo "waza not installed; skipping advisory waza check"; fi
	python3 scripts/leak_scan.py --history

test:
	python3 -m unittest discover -s tests -t . -v

preflight:
	@for e in evals/*/eval.yaml; do waza preflight "$$e" --no-update-check >/dev/null 2>&1 \
	  && echo "preflight $$e: ok" || { echo "preflight $$e: FAILED"; waza preflight "$$e" --no-update-check; exit 1; }; done

_require_skill:
	@test -n "$(SKILL)" || { echo "set SKILL=<name>"; exit 2; }

eval: _require_skill
	$(PYYAML) scripts/evals/run.py --skill $(SKILL) --harness $(HARNESS) $(if $(TRIALS),--trials $(TRIALS)) $(if $(TASK),--task $(TASK))

baseline: _require_skill
	$(PYYAML) scripts/evals/run.py --skill $(SKILL) --harness $(HARNESS) --baseline $(if $(TRIALS),--trials $(TRIALS)) $(if $(TASK),--task $(TASK))

publish: _require_skill
	$(PYYAML) scripts/evals/run.py --skill $(SKILL) --harness $(HARNESS) --publish $(if $(TRIALS),--trials $(TRIALS)) $(if $(TASK),--task $(TASK))
	python3 scripts/leak_scan.py

regrade:
	@test -n "$(RUN)" || { echo "set RUN=<run id in results/raw/>"; exit 2; }
	$(PYYAML) scripts/evals/run.py --regrade $(RUN) $(if $(PUBLISH),--publish)
	$(if $(PUBLISH),python3 scripts/leak_scan.py)

improve: _require_skill
	waza dev skills/$(SKILL) --target high --no-update-check

install-waza:
	scripts/install-waza.sh

dashboard:
	cd dashboard && npm ci --no-audit --no-fund && npm run build
