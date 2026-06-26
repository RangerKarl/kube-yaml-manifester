"""Unit tests for manifest generation."""

from gui_manifester.generators import generate_manifests, manifests_to_yaml
from gui_manifester.models.app_config import (
    AppConfig,
    EnvSource,
    EnvVar,
    PortMapping,
    SecretEntry,
)


def test_minimal_deployment():
    config = AppConfig(
        app_name="api",
        image="myregistry/api:1.0",
        replicas=2,
        ports=[PortMapping(name="http", container_port=8080, service_port=80)],
    )
    docs = generate_manifests(config)
    kinds = [d["kind"] for d in docs]
    assert kinds == ["ServiceAccount", "Deployment", "Service"]

    deployment = next(d for d in docs if d["kind"] == "Deployment")
    assert deployment["spec"]["replicas"] == 2
    assert deployment["spec"]["template"]["spec"]["containers"][0]["image"] == "myregistry/api:1.0"


def test_configmap_and_secret():
    config = AppConfig(
        app_name="worker",
        image="worker:latest",
        env_vars=[
            EnvVar(name="LOG_LEVEL", value="debug", source=EnvSource.CONFIG_MAP),
        ],
        secrets=[SecretEntry(name="DB_URL", key="url", value="postgres://localhost")],
        create_service=False,
    )
    docs = generate_manifests(config)
    kinds = [d["kind"] for d in docs]
    assert "ConfigMap" in kinds
    assert "Secret" in kinds

    yaml_text = manifests_to_yaml(docs)
    assert "kind: Deployment" in yaml_text
    assert "stringData" in yaml_text
