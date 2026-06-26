from __future__ import annotations

from typing import Any

import yaml

from ..models.app_config import AppConfig, StorageClass
from .resources import (
    generate_config_map,
    generate_cron_job,
    generate_deployment,
    generate_persistent_volume,
    generate_persistent_volume_claim,
    generate_secret,
    generate_service,
    generate_service_account,
)


def generate_manifests(config: AppConfig) -> list[dict[str, Any]]:
    """Build ordered Kubernetes resource documents from application config."""
    documents: list[dict[str, Any]] = []

    sa = generate_service_account(config)
    if sa:
        documents.append(sa)

    cm = generate_config_map(config)
    if cm:
        documents.append(cm)

    secret = generate_secret(config)
    if secret:
        documents.append(secret)

    for vol in config.volumes:
        if vol.storage_class == StorageClass.PV:
            pv = generate_persistent_volume(config, vol.name, vol)
            if pv:
                documents.append(pv)
        documents.append(generate_persistent_volume_claim(config, vol))

    documents.append(generate_deployment(config))

    svc = generate_service(config)
    if svc:
        documents.append(svc)

    for job in config.cron_jobs:
        documents.append(generate_cron_job(config, job))

    return documents


def manifests_to_yaml(documents: list[dict[str, Any]]) -> str:
    """Serialize manifests as a multi-document YAML stream."""
    return yaml.dump_all(
        documents,
        default_flow_style=False,
        sort_keys=False,
        allow_unicode=True,
    )
