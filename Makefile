.PHONY: test api web

test:
	cd apps/api && pytest -v

api:
	cd apps/api && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

web:
	cd apps/web && npm run dev -- --hostname 0.0.0.0 --port 3000
