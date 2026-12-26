.PHONY: setup dev dev-api dev-web seed embed test eval verify-provenance verify-package-conformance benchmark-retrieval benchmark-provenance benchmark-evidence-package benchmark-decision-reviews benchmark-watcher simulate-pilot check audit format sync-web-bundle desktop-sidecar desktop-check desktop-build release-check release-local

setup:
	python3 -m venv .venv
	.venv/bin/pip install -e '.[dev]'
	npm install

dev:
	@echo "Run 'make dev-api' and 'make dev-web' in separate terminals."

dev-api:
	.venv/bin/proofline serve

dev-web:
	npm run dev:web

seed:
	.venv/bin/proofline seed

embed:
	.venv/bin/proofline embed

test:
	.venv/bin/pytest -q --cov --cov-report=term
	npm run test:web

eval:
	.venv/bin/proofline eval-extraction --dataset evals/extraction/seed-v1.json \
		--min-precision 1.0 --min-recall 1.0 --min-f1 1.0 \
		--min-evidence-resolution 1.0 --min-expected-evidence-accuracy 1.0 \
		--min-negative-source-accuracy 1.0
	.venv/bin/proofline eval --dataset evals/retrieval/seed-v2.json \
		--min-recall 1.0 --min-ndcg 1.0 --min-expected-empty-accuracy 1.0
	.venv/bin/proofline eval-grounded --dataset evals/grounded-qa/seed-v1.json \
		--min-citation-resolution 1.0 --min-citation-precision 1.0 \
		--min-grounded-success 1.0 --min-status-accuracy 1.0

verify-provenance:
	.venv/bin/python scripts/provenance_conformance.py \
		--output evals/provenance/conformance-v1.json --force

verify-package-conformance:
	.venv/bin/python skills/manage-evidence-decisions/scripts/proofline_package.py verify \
		spec/decision-evidence-package/v1/test-vectors/valid-minimal.json
	.venv/bin/python skills/manage-evidence-decisions/scripts/proofline_package.py verify-review \
		spec/decision-review-receipt/v1/test-vectors/valid-minimal.json
	.venv/bin/python scripts/verify_attestation_vector.py \
		spec/signed-attestation/v1/test-vectors/valid-ed25519.json \
		spec/signed-attestation/v1/test-vectors/valid-ed25519-public.pem

simulate-pilot:
	@.venv/bin/python scripts/simulate_pilot.py \
		--dataset evals/pilot-simulation/engineering-context-v1.json

benchmark-retrieval:
	.venv/bin/python scripts/benchmark_reranker.py \
		--dataset evals/reranking/seed-v1.json \
		--output evals/benchmarks/reranker-token-overlap-v1.json
	.venv/bin/python scripts/benchmark_vector_index.py \
		--sources 1000 --output evals/benchmarks/vector-index-1000-v1.json

benchmark-watcher:
	.venv/bin/python scripts/benchmark_folder_watcher.py --files 1000 \
		--output evals/benchmarks/folder-watcher-1000-v1.json

benchmark-provenance:
	.venv/bin/python scripts/benchmark_provenance.py \
		--counts 1000 10000 100000 \
		--output evals/benchmarks/provenance-scale-v1.json --force

benchmark-evidence-package:
	.venv/bin/python scripts/benchmark_evidence_package.py \
		--iterations 100 \
		--output evals/benchmarks/decision-evidence-package-v1.json --force

benchmark-decision-reviews:
	.venv/bin/python scripts/benchmark_decision_reviews.py --decisions 10000 \
		--output evals/benchmarks/decision-review-refresh-10000-v1.json --force

check:
	.venv/bin/ruff check .
	.venv/bin/ruff format --check .
	.venv/bin/mypy
	npm run build:web
	.venv/bin/python scripts/sync_web_bundle.py --check
	$(MAKE) eval

audit:
	# CVE-2026-137940 (Pillow ImageMath crash) has no fixed release as of 2026-12-26, and Proofline
	# does not use ImageMath. Remove the exception when Pillow ships a fix.
	.venv/bin/pip-audit --local --skip-editable --ignore-vuln CVE-2026-137940
	npm audit --omit=dev --audit-level=high

sync-web-bundle:
	npm run build:web
	.venv/bin/python scripts/sync_web_bundle.py

format:
	.venv/bin/ruff check --fix .
	.venv/bin/ruff format .

desktop-sidecar:
	.venv/bin/python scripts/build_desktop_sidecar.py

desktop-check: desktop-sidecar
	npm run check --workspace @proofline/desktop

desktop-build: desktop-sidecar
	npm run build --workspace @proofline/desktop

release-check:
	@test -n "$(TAG)" || (echo "TAG is required, for example TAG=v0.6.0"; exit 2)
	.venv/bin/python scripts/release_check.py --tag "$(TAG)"

release-local:
	@test -n "$(TAG)" || (echo "TAG is required, for example TAG=v0.8.0"; exit 2)
	./scripts/release_local.sh "$(TAG)"
