.PHONY: up down logs

# Default: build + foreground. Pass ARGS for extra flags, e.g. make up ARGS="-d"
up:
	@./scripts/compose-up.sh --build $(ARGS)

down:
	docker compose down

logs:
	docker compose logs -f
