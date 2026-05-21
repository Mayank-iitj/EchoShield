# Makefile to build and run the training container

IMAGE := echoshield-trainer:latest
DOCKERFILE := backend/training/Dockerfile

.PHONY: build run-deepfake run-nlp shell

build:
	docker build -f $(DOCKERFILE) -t $(IMAGE) .

# Mount training data and models directories. Set GPU=1 to include `--gpus all` on supported hosts.
run-deepfake:
	docker run --rm -it $(if $(GPU),--gpus all) -v $(PWD)/backend/training/data:/workspace/backend/training/data -v $(PWD)/models:/workspace/models $(IMAGE) python -m backend.training.train_deepfake

run-nlp:
	docker run --rm -it $(if $(GPU),--gpus all) -v $(PWD)/backend/training/data:/workspace/backend/training/data -v $(PWD)/models:/workspace/models $(IMAGE) python -m backend.training.train_nlp

shell:
	docker run --rm -it $(if $(GPU),--gpus all) -v $(PWD):/workspace $(IMAGE) bash

# Example:
# make build
# make run-deepfake
