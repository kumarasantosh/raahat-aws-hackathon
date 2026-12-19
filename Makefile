build-Api build-Parse build-Connections build-Push build-Ingest:
	cp -R backend contracts "$(ARTIFACTS_DIR)/"
ifeq ($(MAKECMDGOALS),build-Api)
	mkdir -p "$(ARTIFACTS_DIR)/data"
	cp data/snapshot.json "$(ARTIFACTS_DIR)/data/"
	python3.12 -m pip install --target "$(ARTIFACTS_DIR)" "pydantic>=2.11,<3"
endif
ifeq ($(MAKECMDGOALS),build-Parse)
	python3.12 -m pip install --target "$(ARTIFACTS_DIR)" -r backend/requirements.txt
endif
ifeq ($(MAKECMDGOALS),build-Ingest)
	cp -R ingest data "$(ARTIFACTS_DIR)/"
	python3.12 -m pip install --target "$(ARTIFACTS_DIR)" "pydantic>=2.11,<3" beautifulsoup4 "boto3>=1.40,<2"
endif
