# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.

from pathlib import Path
from typing import Optional

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

INFERENCE_SERVICE_TEMPLATE = "inference-service.yaml.j2"
CRS_PATH = Path("./tests/integration/crs")


def render_inference_service(
    name: str,
    model_format: str,
    storage_uri: str,
    service_account_name: Optional[str] = None,
    protocol_version: Optional[str] = None,
    runtime: Optional[str] = None,
) -> dict:
    """Render the InferenceService template into a dict ready for `lightkube.codecs`.

    Args:
        name: Name of the InferenceService.
        model_format: Name of the model format (e.g. `sklearn`).
        storage_uri: URI the storage-initializer downloads the model from.
        service_account_name: ServiceAccount of the predictor. Omitted from the CR if None.
        protocol_version: Protocol version of the predictor. Omitted from the CR if None.
        runtime: Name of the ServingRuntime. Omitted from the CR if None.
    """
    environment = Environment(loader=FileSystemLoader(CRS_PATH), undefined=StrictUndefined)
    rendered = environment.get_template(INFERENCE_SERVICE_TEMPLATE).render(
        name=name,
        model_format=model_format,
        storage_uri=storage_uri,
        service_account_name=service_account_name,
        protocol_version=protocol_version,
        runtime=runtime,
    )
    return yaml.safe_load(rendered)
