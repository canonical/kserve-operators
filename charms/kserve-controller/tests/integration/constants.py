# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.

import os
from pathlib import Path

import lightkube.codecs
import lightkube.generic_resource
import yaml
from charmed_kubeflow_chisme.testing import generate_container_securitycontext_map

CUSTOM_IMAGES_PATH = Path("./src/default-custom-images.json")
YAMLS_PREFIX = "./tests/integration/crs/"
MANIFESTS_SUFFIX = "-s3"
METADATA = yaml.safe_load(Path("./metadata.yaml").read_text())
APP_NAME = METADATA["name"]
CONFIGMAP_NAME = "inferenceservice-config"
PODDEFAULTS_CRD_TEMPLATE = "./tests/integration/crds/poddefaults.yaml"
KEDA_SCALEDOBJECTS_CRD_PATH = Path("./tests/integration/crds/keda-scaledobjects.yaml")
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

# Without AWS credentials, the templates pull the models from public GCS
INFERENCE_SERVICE_TEMPLATE_CONTEXT = {
    "aws_creds_provided": HAS_AWS_CREDENTIALS,
    "models_s3_uri": MODELS_S3_URI,
    "models_s3_sa_name": MODELS_S3_SA_NAME,
    "models_gcs_uri": GCS_MODELS_URI,
}
MODELS_INFERENCE_SERVICE_TEMPLATES = [
    YAMLS_PREFIX + "predictionserver-sklearn.yaml.j2",
    YAMLS_PREFIX + "sklearn-iris.yaml.j2",
    YAMLS_PREFIX + "lgbserver.yaml.j2",
    YAMLS_PREFIX + "pmml-server.yaml.j2",
    YAMLS_PREFIX + "paddleserver-resnet.yaml.j2",
    YAMLS_PREFIX + "xgbserver.yaml.j2",
    YAMLS_PREFIX + "tensorflow-serving.yaml.j2",
]

SKLEARN_INF_SVC_YAML = yaml.safe_load(Path(YAMLS_PREFIX + "sklearn-iris-proxy.yaml").read_text())
SKLEARN_INF_SVC_OBJECT = lightkube.codecs.load_all_yaml(yaml.dump(SKLEARN_INF_SVC_YAML))[0]
SKLEARN_INF_SVC_NAME = SKLEARN_INF_SVC_OBJECT.metadata.name
SKLEARN_S3_INF_SVC_YAML = yaml.safe_load(Path(YAMLS_PREFIX + "sklearn-iris-s3.yaml").read_text())
SKLEARN_S3_INF_SVC_OBJECT = lightkube.codecs.load_all_yaml(yaml.dump(SKLEARN_S3_INF_SVC_YAML))[0]
SKLEARN_S3_INF_SVC_NAME = SKLEARN_S3_INF_SVC_OBJECT.metadata.name
