-include Makefile.local

PI_HOST ?= web@raspberrypi.local
PI_DIR ?= /home/web/apps/hibbeler
RSYNC ?= rsync

.PHONY: pi-sync pi-deploy pi-restart pi-stop pi-status pi-logs

pi-sync:
	ssh $(PI_HOST) 'mkdir -p $(PI_DIR)/instance/uploads/exercises'
	$(RSYNC) -az --delete \
		--exclude '.git/' \
		--exclude '.aws/' \
		--exclude '.env*' \
		--exclude '.flaskenv' \
		--exclude 'Makefile.local' \
		--exclude '*codex_prompt*.txt' \
		--exclude '.agents/' \
		--exclude '.codex/' \
		--exclude '.venv/' \
		--exclude '.pytest_cache/' \
		--exclude '__pycache__/' \
		--exclude '*.pyc' \
		--exclude 'instance/' \
		--exclude 'runtime/' \
		./ $(PI_HOST):$(PI_DIR)/
	if test -f instance/tracker.db; then $(RSYNC) -az --ignore-existing instance/tracker.db $(PI_HOST):$(PI_DIR)/instance/; fi
	if test -d instance/uploads; then $(RSYNC) -az --ignore-existing instance/uploads/ $(PI_HOST):$(PI_DIR)/instance/uploads/; fi

pi-deploy: pi-sync
	ssh $(PI_HOST) '$(PI_DIR)/deploy/setup-pi.sh'

pi-restart:
	ssh $(PI_HOST) '$(PI_DIR)/deploy/hibbelerctl restart'

pi-stop:
	ssh $(PI_HOST) '$(PI_DIR)/deploy/hibbelerctl stop'

pi-status:
	ssh $(PI_HOST) '$(PI_DIR)/deploy/hibbelerctl status'

pi-logs:
	ssh $(PI_HOST) 'tail -n 100 $(PI_DIR)/runtime/logs/error.log'
