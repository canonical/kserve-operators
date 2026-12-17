# Copyright 2026 Canonical Ltd.
# See LICENSE file for licensing details.

"""When the charm restarts the llmisvc controller, through the Pebble plan."""

import dataclasses
import hashlib
from unittest.mock import MagicMock, patch

import pytest
from lightkube import ApiError
from lightkube.models.apiextensions_v1 import (
    CustomResourceDefinitionCondition,
    CustomResourceDefinitionNames,
    CustomResourceDefinitionSpec,
    CustomResourceDefinitionStatus,
    CustomResourceDefinitionVersion,
)
from lightkube.models.meta_v1 import ObjectMeta
from lightkube.resources.apiextensions_v1 import CustomResourceDefinition
from ops.model import Container

from charm import _is_crd_version_served

from .helpers import get_layer

LWS_CRD = "leaderworkersets.leaderworkerset.x-k8s.io"


class _FakeResponse:
    """Minimal httpx-like response that lightkube parses into an error status."""

    def __init__(self, code):
        self.code = code

    def json(self):
        return {"apiVersion": 1, "code": self.code, "message": "broken"}


class _FakeApiError(ApiError):
    def __init__(self, code):
        super().__init__(response=_FakeResponse(code))


def _crd(name: str, version: str, served: bool = True, established: str = "True"):
    """Return a CustomResourceDefinition with one version and an Established condition."""
    plural, group = name.split(".", 1)
    return CustomResourceDefinition(
        metadata=ObjectMeta(name=name),
        spec=CustomResourceDefinitionSpec(
            group=group,
            names=CustomResourceDefinitionNames(kind="Kind", plural=plural),
            scope="Namespaced",
            versions=[CustomResourceDefinitionVersion(name=version, served=served, storage=True)],
        ),
        status=CustomResourceDefinitionStatus(
            conditions=[CustomResourceDefinitionCondition(type="Established", status=established)]
        ),
    )


def _fake_crd_get(crds: dict):
    """Return a lightkube Client.get that finds only the CRDs in `crds`, by name."""

    def get(resource, name=None, **kwargs):
        if resource is CustomResourceDefinition and name in crds:
            return crds[name]
        raise _FakeApiError(404)

    return get


def _crds_hash(state):
    plan = get_layer(state, "llmisvc-controller")
    return plan.services["llmisvc-controller"].environment["KSERVE_CRDS_HASH"]


def _next_input(state):
    """Return an output State ready to be the input of the next event.

    The check infos are dropped: in ops-scenario 7 the consistency checker compares their
    default threshold (3) with the plan's (None) and rejects the State. Fixed upstream in
    https://github.com/canonical/operator/pull/2567.
    """
    containers = [dataclasses.replace(c, check_infos=frozenset()) for c in state.containers]
    return dataclasses.replace(state, containers=containers)


@pytest.mark.parametrize(
    "crd, expected",
    [
        (_crd(LWS_CRD, "v1"), True),
        (None, False),
        (_crd(LWS_CRD, "v1", established="False"), False),
        (_crd(LWS_CRD, "v1", served=False), False),
        (_crd(LWS_CRD, "v1alpha1"), False),
    ],
    ids=["served", "missing", "not-established", "not-served", "other-version"],
)
def test_is_crd_version_served(crd, expected):
    client = MagicMock()
    client.get.side_effect = _fake_crd_get({LWS_CRD: crd} if crd else {})

    assert _is_crd_version_served(client, LWS_CRD, "v1") is expected


def test_is_crd_version_served_raises_other_api_errors():
    client = MagicMock()
    client.get.side_effect = _FakeApiError(403)

    with pytest.raises(ApiError):
        _is_crd_version_served(client, LWS_CRD, "v1")


def test_controller_layer_has_crds_hash(ctx, ready_state):
    """With none of the optional CRDs available, the hash is the SHA-256 of nothing."""
    out = ctx.run(ctx.on.install(), ready_state)

    assert _crds_hash(out) == hashlib.sha256(b"").hexdigest()


def test_update_status_does_not_restart_controller(ctx, ready_state):
    """update-status with nothing changed leaves the controller running."""
    state = _next_input(ctx.run(ctx.on.install(), ready_state))

    with (
        patch.object(Container, "restart") as mocked_restart,
        patch.object(Container, "replan") as mocked_replan,
    ):
        ctx.run(ctx.on.update_status(), state)

    mocked_restart.assert_not_called()
    mocked_replan.assert_not_called()


def test_optional_crd_change_restarts_controller(ctx, ready_state, mock_krh_lightkube_client):
    """Installing or removing an optional CRD changes the layer, so Pebble restarts it."""
    crds = {}
    mock_krh_lightkube_client.get.side_effect = _fake_crd_get(crds)
    state = _next_input(ctx.run(ctx.on.install(), ready_state))
    hash_without_lws = _crds_hash(state)

    with patch.object(Container, "replan", autospec=True) as mocked_replan:
        crds[LWS_CRD] = _crd(LWS_CRD, "v1")
        state = _next_input(ctx.run(ctx.on.update_status(), state))
        assert _crds_hash(state) != hash_without_lws
        assert mocked_replan.call_count == 1

        state = _next_input(ctx.run(ctx.on.update_status(), state))
        assert mocked_replan.call_count == 1

        del crds[LWS_CRD]
        state = _next_input(ctx.run(ctx.on.update_status(), state))
        assert _crds_hash(state) == hash_without_lws
        assert mocked_replan.call_count == 2
