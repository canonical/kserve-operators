#!/usr/bin/env python3
# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.

"""Deploy the KServe serving stack (mirrors the bundle test setup).

Extracted so tests other than the bundle (e.g. the observability suite) can stand
up the same stack without duplicating the deploy/relate sequence.
"""

import logging

import jubilant

from .charm_paths import resolve_charm_path, resolve_charm_resources
from .charms_dependencies import (
    ENVOY_AI_CONTROLLER,
    ENVOY_CONTROLLER,
    ENVOY_INGRESS,
    ISTIO,
    LWS_CONTROLLER,
    SELF_SIGNED_CERTIFICATES,
)
from .constants import CONTROLLER_APP_NAME, LLMISVC_APP_NAME

logger = logging.getLogger(__name__)


def deploy_serving_stack(juju: jubilant.Juju, charms_path: str) -> None:
    """Deploy and relate Istio, the Envoy gateway and the KServe charms, waiting for active."""
    controller_charm = resolve_charm_path(charms_path=charms_path, charm_name=CONTROLLER_APP_NAME)
    llmisvc_charm = resolve_charm_path(charms_path=charms_path, charm_name=LLMISVC_APP_NAME)
    controller_resources = resolve_charm_resources(charm_name=CONTROLLER_APP_NAME)
    llmisvc_resources = resolve_charm_resources(charm_name=LLMISVC_APP_NAME)

    # envoy-controller-k8s only starts once the Gateway API CRDs are Established and
    # re-checks just on update-status, so let istio-k8s install them before Envoy is deployed.
    logger.info("Deploying istio-k8s to provide the Gateway API CRDs")
    juju.deploy(ISTIO.charm, channel=ISTIO.channel, trust=ISTIO.trust, config=ISTIO.config)
    juju.wait(lambda status: jubilant.all_active(status, ISTIO.charm))

    logger.info("Deploying Envoy gateway charm stack")
    for dep in (ENVOY_CONTROLLER, ENVOY_AI_CONTROLLER, ENVOY_INGRESS, SELF_SIGNED_CERTIFICATES):
        juju.deploy(dep.charm, channel=dep.channel, trust=dep.trust, config=dep.config)

    logger.info("Relating Envoy charms")
    juju.integrate(ENVOY_AI_CONTROLLER.charm, SELF_SIGNED_CERTIFICATES.charm)
    juju.integrate(ENVOY_CONTROLLER.charm, ENVOY_AI_CONTROLLER.charm)

    logger.info("Deploying lws-controller charm from Charmhub")
    juju.deploy(LWS_CONTROLLER.charm, channel=LWS_CONTROLLER.channel, trust=LWS_CONTROLLER.trust)

    logger.info("Deploying kserve-controller charm")
    juju.deploy(
        charm=str(controller_charm),
        resources=controller_resources,
        config={"deployment-mode": "standard"},
        trust=True,
    )

    logger.info("Waiting for kserve-controller to block on missing gateway-metadata relation")
    juju.wait(lambda status: CONTROLLER_APP_NAME in status.apps, successes=1)
    juju.wait(lambda status: status.apps[CONTROLLER_APP_NAME].is_blocked, successes=1)

    logger.info("Relating kserve-controller to the Envoy gateway metadata provider")
    juju.integrate(
        f"{CONTROLLER_APP_NAME}:gateway-metadata", f"{ENVOY_INGRESS.charm}:gateway-metadata"
    )

    logger.info("Deploying kserve-llmisvc charm")
    juju.deploy(charm=str(llmisvc_charm), resources=llmisvc_resources, trust=True)
    juju.wait(lambda status: LLMISVC_APP_NAME in status.apps, successes=1)

    logger.info("Relating kserve charms")
    juju.integrate(
        f"{CONTROLLER_APP_NAME}:kserve-controller", f"{LLMISVC_APP_NAME}:kserve-controller"
    )
    juju.integrate(f"{LWS_CONTROLLER.charm}:lws-controller", f"{LLMISVC_APP_NAME}:lws-controller")

    logger.info("Waiting for all charms to be active")
    juju.wait(jubilant.all_active, successes=1)
    logger.info("Serving stack ready")
