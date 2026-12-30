PROJECT_NAME := back_pressure
PYTHON := /opt/miniconda3/envs/$(PROJECT_NAME)/bin/python3
COMPOSE = docker compose \
	--project-directory . \
	-f ./server/devops/compose.yml

init:
	conda create -n $(PROJECT_NAME) python=3.12 -y && conda init && conda activate $(PROJECT_NAME)

init_py:
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r ./server/requirements.txt

### Project structure --> Platform Settings --> SDKs --> + --> Add Python SDK from disk... --> Select existing -->
### /opt/miniconda3/envs/<PROJECT_NAME>/bin/python3 --> OK
### Project structure --> Project settings --> Project --> SDK --> /opt/miniconda3/envs/<PROJECT_NAME>/bin/python3 --> OK


down:
	@$(COMPOSE) down

reset:
	@$(COMPOSE) down -v

up: down
	@$(COMPOSE) up --build


# OTHER
llm_context:
	python dump_project.py | pbcopy

llm_diff:
	git diff | pbcopy
