# rams-proto

Open-data RAMS prototype. Plans: `rams_open_data_prototype_plan.md`, tasks: `rams_open_data_phase_plan.md`.

    python -m venv .venv && . .venv/bin/activate && pip install -e ".[dev]"
    pytest -q
    cp .env.example .env && docker compose -f infra/docker-compose.yml up -d db

`rules/field-v0.yaml` is copied verbatim from Appendix B of the field plan.
