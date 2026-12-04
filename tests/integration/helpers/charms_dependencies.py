# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.

"""External (Charmhub) charm dependencies for the bundle integration tests.

The kserve charms under test are built locally and resolved via ``--charms-path``.
The charms below are the third-party dependencies deployed from Charmhub; their
deploy coordinates (channel, trust, config) are centralised here so they can be
bumped in one place.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class CharmDependency:
    """Coordinates for deploying a Charmhub charm dependency."""

    charm: str
    channel: str
    trust: bool = False
    config: Optional[dict] = None


# Envoy gateway charm stack. envoy-ingress-k8s creates the Gateway and provides
# gateway-metadata to kserve-controller; the charms bring the gateway stack
# themselves, so no Helm/CRD pre-installation is needed. The exception is the
# Gateway API CRDs: envoy-controller-k8s is told not to install them and waits
# for istio-k8s to provide them instead.
ENVOY_CONTROLLER = CharmDependency(
    "envoy-controller-k8s",
    "1.7/edge",
    trust=True,
    config={"experimental-manage-gateway-api-crds": False},
)
ENVOY_AI_CONTROLLER = CharmDependency("envoy-ai-controller-k8s", "0.6/edge", trust=True)
ENVOY_INGRESS = CharmDependency("envoy-ingress-k8s", "1.7/edge", trust=True)
SELF_SIGNED_CERTIFICATES = CharmDependency("self-signed-certificates", "1/stable")

# istio-k8s is deployed only for the Gateway API CRDs envoy-controller-k8s no longer
# installs, which also checks that Istio and Envoy coexist in the same cluster.
ISTIO = CharmDependency("istio-k8s", "1.31/stable", trust=True)

# lws-controller manages the LeaderWorkerSet CRD and controller that kserve-llmisvc
# depends on for multi-node serving.
LWS_CONTROLLER = CharmDependency("lws-controller", "latest/edge", trust=True)

# keda-controller is needed only for autoscaled models.
KEDA_CONTROLLER = CharmDependency("keda-controller", "latest/edge", trust=True)

# s3-integrator supplies the bucket credentials for an s3:// model URI. The 2/edge
# track (matching kserve-controller) takes credentials via a Juju secret.
S3_INTEGRATOR = CharmDependency("s3-integrator", "2/edge")

# Standalone Prometheus (lighter than full cos-lite) scraping the vLLM metrics.
PROMETHEUS = CharmDependency("prometheus-k8s", "2/stable", trust=True)
