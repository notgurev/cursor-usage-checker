run:
	echo "Running main.py to check cursor usage"
	uv run main.py

add-zsh-alias:
	@PROJECT_DIR="$(CURDIR)"; \
	ZSHRC="$$HOME/.zshrc"; \
	ALIAS_LINE="alias cursor-usage='(cd \"$$PROJECT_DIR\" && uv run main.py)'"; \
	EXACT_MATCH="alias cursor-usage='(cd \"$$PROJECT_DIR\" && uv run main.py)'"; \
	\
	if [ ! -f "$$ZSHRC" ]; then \
		touch "$$ZSHRC"; \
	fi; \
	\
	if grep -Fxq "$$EXACT_MATCH" "$$ZSHRC"; then \
		echo "Alias already exists with the same path. Skipping."; \
	else \
		if grep -q "^alias cursor-usage=" "$$ZSHRC"; then \
			echo "WARNING: Found existing cursor-usage alias with a different path in $$ZSHRC"; \
			echo "Please manually remove the duplicate alias after this command completes."; \
			grep "^alias cursor-usage=" "$$ZSHRC"; \
		fi; \
		echo "$$ALIAS_LINE" >> "$$ZSHRC"; \
		echo "Added alias 'cursor-usage' to $$ZSHRC"; \
		echo "Run 'source $$ZSHRC' or restart your terminal to use the alias."; \
	fi
