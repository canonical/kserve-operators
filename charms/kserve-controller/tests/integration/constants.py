# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.

import os
from pathlib import Path
from typing import Optional

import lightkube.codecs
import lightkube.generic_resource
import yaml
from charmed_kubeflow_chisme.testing import generate_container_securitycontext_map

from tests.integration.inference_services import render_inference_service

CUSTOM_IMAGES_PATH = Path("./src/default-custom-images.json")
MANIFESTS_SUFFIX = "-s3"
METADATA = yaml.safe_load(Path("./metadata.yaml").read_text())
APP_NAME = METADATA["name"]
CONFIGMAP_NAME = "inferenceservice-config"
PODDEFAULTS_CRD_TEMPLATE = "./tests/integration/crds/poddefaults.yaml"
CONTAINERS_SECURITY_CONTEXT_MAP = generate_container_securitycontext_map(METADATA)

# ConfigMap
CONFIGMAP_TEMPLATE_PATH = Path("./src/templates/configmap_manifests.yaml.j2")
CONFIGMAP_DATA_INGRESS_DOMAIN = "example.com"

# Lightkube resources
POD_DEFAULT = lightkube.generic_resource.create_namespaced_resource(
    "kubeflow.org", "v1alpha1", "PodDefault", "poddefaults"
)
ISVC = lightkube.generic_resource.create_namespaced_resource(
    group="serving.kserve.io",
    version="v1beta1",
    kind="InferenceService",
    plural="inferenceservices",
    verbs=None,
)

# Shared bucket holding the test models
MODELS_S3_BUCKET = "charmed-kubeflow-llm-storage"
MODELS_S3_PREFIX = "kserve-controller-models"
MODELS_S3_REGION = "eu-central-1"
MODELS_S3_ENDPOINT = f"s3.{MODELS_S3_REGION}.amazonaws.com"
MODELS_S3_SA_NAME = "kserve-test-models-s3"
MODELS_S3_SECRET_NAME = "kserve-test-models-s3"
AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID", "")
AWS_SECRET_ACCESS_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY", "")
# Without AWS credentials, the tests pull the models from public GCS
HAS_AWS_CREDENTIALS = bool(AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY)
SKLEARN_S3_SOURCE_KEY = f"{MODELS_S3_PREFIX}/sklearn/model/model.joblib"
GCS_MODELS_URI = "gs://kfserving-examples/models"
SKLEARN_GCS_MODEL_URL = (
    "https://storage.googleapis.com/kfserving-examples/models/sklearn/1.0/model/model.joblib"
)

S3_BUCKET = "kserve-models"
S3_MODEL_KEY = "sklearn/model.joblib"

MODELS_S3_URI = f"s3://{MODELS_S3_BUCKET}/{MODELS_S3_PREFIX}"


def _models_inference_service(
    name: str, model_format: str, s3_path: str, gcs_path: Optional[str] = None, **kwargs
) -> dict:
    """Return the render arguments of an InferenceService that pulls a model from S3 or GCS.

    The shared S3 bucket (through the ServiceAccount with its credentials) is used if the AWS
    credentials are set, public GCS otherwise.
    """
    if HAS_AWS_CREDENTIALS:
        arguments = {
            "storage_uri": f"{MODELS_S3_URI}/{s3_path}",
            "service_account_name": MODELS_S3_SA_NAME,
        }
    else:
        arguments = {"storage_uri": f"{GCS_MODELS_URI}/{gcs_path or s3_path}"}
    return {"name": name, "model_format": model_format, **arguments, **kwargs}


# Arguments of `render_inference_service` for each InferenceService used by the tests
INFERENCE_SERVICES = {
    "predictionserver-sklearn": _models_inference_service(
        "predictionserver-sklearn-iris",
        "sklearn",
        "sklearn/model",
        "sklearn/1.0/model",
        protocol_version="v2",
        runtime="kserve-predictiveserver",
    ),
    "sklearn-iris": _models_inference_service(
        "sklearn-v2-iris",
        "sklearn",
        "sklearn/model",
        "sklearn/1.0/model",
        protocol_version="v2",
        runtime="kserve-sklearnserver",
    ),
    "lgbserver": _models_inference_service("lightgbm-iris", "lightgbm", "lightgbm/iris"),
    "pmml-server": _models_inference_service("pmml-demo", "pmml", "pmml"),
    "paddleserver-resnet": _models_inference_service("paddle-resnet50", "paddle", "paddle/resnet"),
    "xgbserver": _models_inference_service(
        "xgboost-v2-iris",
        "xgboost",
        "xgboost/iris",
        protocol_version="v2",
        runtime="kserve-xgbserver",
    ),
    "tensorflow-serving": _models_inference_service(
        "tensorflow-flower-sample", "tensorflow", "tensorflow/flowers"
    ),
    # Used by test_inference_service_proxy_envs_configuration, which only checks the
    # storage-initializer env and never downloads the model, so it needs no S3 credentials.
    # It has no serviceAccountName because, with proxy config set, KServe produces an invalid
    # storage-initializer env for ServiceAccount S3 credentials and the pod is rejected.
    # Workaround for https://github.com/canonical/kserve-operators/issues/522
    # (upstream: https://github.com/kserve/kserve/issues/5516)
    # TODO: once the controller is upgraded to a version with the fix, delete this entry
    # and make the proxy test use INFERENCE_SERVICES["sklearn-iris"] again.
    "sklearn-iris-proxy": _models_inference_service(
        "sklearn-v2-iris",
        "sklearn",
        "sklearn/model",
        "sklearn/1.0/model",
        protocol_version="v2",
        runtime="kserve-sklearnserver",
        service_account_name=None,
    ),
    "sklearn-iris-s3": {
        "name": "sklearn-iris-s3",
        "model_format": "sklearn",
        "storage_uri": "s3://kserve-models/sklearn",
        "service_account_name": "kserve-controller-s3",
        "protocol_version": "v2",
        "runtime": "kserve-sklearnserver",
    },
}
# InferenceServices that every charm test deploys and that pull their model from the models bucket
MODELS_INFERENCE_SERVICES = [
    "predictionserver-sklearn",
    "sklearn-iris",
    "lgbserver",
    "pmml-server",
    "paddleserver-resnet",
    "xgbserver",
    "tensorflow-serving",
]

# Sklearn ISVC
SKLEARN_INF_SVC_OBJECT = lightkube.codecs.load_all_yaml(
    yaml.dump(render_inference_service(**INFERENCE_SERVICES["sklearn-iris-proxy"]))
)[0]
SKLEARN_INF_SVC_NAME = SKLEARN_INF_SVC_OBJECT.metadata.name
SKLEARN_S3_INF_SVC_OBJECT = lightkube.codecs.load_all_yaml(
    yaml.dump(render_inference_service(**INFERENCE_SERVICES["sklearn-iris-s3"]))
)[0]
SKLEARN_S3_INF_SVC_NAME = SKLEARN_S3_INF_SVC_OBJECT.metadata.name
