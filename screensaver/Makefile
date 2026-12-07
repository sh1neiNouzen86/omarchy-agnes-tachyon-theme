# tachyon-screensaver: one entry point for building, installing and wiring it into Omarchy.
#   make help

SHARE    ?= $(HOME)/.local/share/tachyon-ascii
BIN      ?= $(HOME)/.local/bin
ROWS     ?= 72
GIF      ?= lib/agnes_tachyon_dance.gif
EFFECT   ?=
VENV     ?= .venv
FRAMES   := lib/frames.json.gz
LAUNCHER := omarchy-tachyon-screensaver

.DEFAULT_GOAL := help
.PHONY: help deps check install uninstall frames hook unhook restart-shell run status clean

help: ## list the targets
	@echo "tachyon-screensaver"
	@awk 'BEGIN { FS = ":.*## " } /^[a-z-]+:.*## / { printf "  make %-14s %s\n", $$1, $$2 }' $(MAKEFILE_LIST)
	@echo ""
	@echo "  Variables: ROWS=$(ROWS) (figure height in cells)  GIF=$(GIF)  EFFECT=<ttfx effect for 'run'>"
	@echo "  Typical:   make install               builds frames if needed"
	@echo "             make frames install        to force a frame rebuild"
	@echo "             make install               after changing player.py or the launcher"
	@echo "             make hook                  once, to use it on idle and from the menu"

deps: ## check the runtime tools are installed
	@missing=; for c in foot ttfx hyprctl jq python3 awk flock pgrep pkill; do \
	  command -v $$c >/dev/null || missing="$$missing $$c"; done; \
	if [ -n "$$missing" ]; then echo "Missing:$$missing" >&2; exit 1; fi

check: ## syntax-check the launcher and the Python files
	@bash -n bin/$(LAUNCHER)
	@for f in lib/*.py; do python3 -B -c 'import ast, sys; ast.parse(open(sys.argv[1]).read())' $$f || exit 1; done
	@echo "ok"

# Frames are built in the project (needs numpy and ffmpeg); the installed copy only needs the result.
$(VENV)/bin/python:
	python3 -m venv $(VENV)
	$(VENV)/bin/pip install -q numpy

frames: ## rebuild lib/frames.json.gz from the GIF (ROWS=72 GIF=...)
	@command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null || { echo "frames needs ffmpeg and ffprobe" >&2; exit 1; }
	@$(MAKE) $(VENV)/bin/python
	$(VENV)/bin/python lib/build.py $(GIF) $(ROWS) > /dev/null
	@echo "Built $(FRAMES)"

$(FRAMES): lib/build.py $(GIF)
	@$(MAKE) frames

install: deps check $(FRAMES) ## build missing frames, then install launcher and player
	install -d $(SHARE) $(BIN)
	install -m 644 lib/player.py $(FRAMES) $(SHARE)/
	install -m 755 bin/$(LAUNCHER) $(BIN)/
	@rm -f $(SHARE)/build.py $(SHARE)/agnes_tachyon_dance.gif
	@echo "Installed. Try: make run"

hook: install ## use it on idle and from the menu (clones omarchy.idle, restarts the shell if it changed)
	python3 lib/idle_hook.py add
	python3 lib/menu_hook.py add

unhook: ## undo 'hook': Omarchy's own screensaver and menu row come back
	python3 lib/menu_hook.py remove
	python3 lib/idle_hook.py remove

restart-shell: ## restart the Omarchy shell (loads edits to the idle service)
	omarchy restart shell

run: ## start it now on every monitor (EFFECT=beams to pin one)
	TACHYON_EFFECT=$(EFFECT) $(BIN)/$(LAUNCHER) force

status: ## is the install current, is idle hooked, what did idle last launch
	@diff -q lib/player.py $(SHARE)/player.py && diff -q $(FRAMES) $(SHARE)/frames.json.gz \
	  && diff -q bin/$(LAUNCHER) $(BIN)/$(LAUNCHER) && echo "installed files match the project"
	@omarchy plugin list | grep -E "[.]idle" || true
	@omarchy-shell idle status | jq -c '{enabled, stayAwake, screensaver, lock}'
	@echo "last idle launches (should end in $(LAUNCHER)):"
	@journalctl --user --no-pager 2>/dev/null | grep "omarchy idle" | grep "process-start: screensaver" | tail -3 | sed -E 's/.*process-start: //' || true
	@echo "launcher log (journalctl --user -t tachyon-screensaver), last 6:"
	@journalctl --user -t tachyon-screensaver --no-pager -o short-iso 2>/dev/null | tail -6 | sed -E 's/ [^ ]+ tachyon-screensaver\[[0-9]+\]:/ /' || true

uninstall: unhook ## unhook, then remove the installed files
	rm -f $(BIN)/$(LAUNCHER)
	@case "$(SHARE)" in */tachyon-ascii) rm -rf "$(SHARE)" ;; *) echo "refusing to remove $(SHARE)" >&2 ;; esac

clean: ## remove the build venv and caches
	rm -rf $(VENV) lib/__pycache__
