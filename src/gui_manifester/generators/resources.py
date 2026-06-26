from __future__ import annotations

from typing import Any

from ..models.app_config import AppConfig


def _metadata(name: str, namespace: str, labels: dict[str, str]) -> dict[str, Any]:
    return {
        "name": name,
        "namespace": namespace,
        "labels": labels,
    }


def generate_service_account(config: AppConfig) -> dict[str, Any] | None:
    if not config.create_service_account:
        return None

    labels = config.resolved_labels()
    return {
        "apiVersion": "v1",
        "kind": "ServiceAccount",
        "metadata": _metadata(config.resolved_service_account_name(), config.namespace, labels),
    }


def generate_config_map(config: AppConfig) -> dict[str, Any] | None:
    cm_vars = config.config_map_env_vars()
    if not cm_vars:
        return None

    data = {entry.name: entry.value for entry in cm_vars}
    return {
        "apiVersion": "v1",
        "kind": "ConfigMap",
        "metadata": _metadata(f"{config.app_name}-config", config.namespace, config.resolved_labels()),
        "data": data,
    }


def generate_secret(config: AppConfig) -> dict[str, Any] | None:
    if not config.secrets:
        return None

    data = {entry.key: entry.value for entry in config.secrets}
    return {
        "apiVersion": "v1",
        "kind": "Secret",
        "metadata": _metadata(f"{config.app_name}-secret", config.namespace, config.resolved_labels()),
        "type": "Opaque",
        "stringData": data,
    }


def _container_env(config: AppConfig) -> list[dict[str, Any]]:
    env: list[dict[str, Any]] = []

    for entry in config.inline_env_vars():
        env.append({"name": entry.name, "value": entry.value})

    if config.config_map_env_vars():
        for entry in config.config_map_env_vars():
            env.append({
                "name": entry.name,
                "valueFrom": {
                    "configMapKeyRef": {
                        "name": f"{config.app_name}-config",
                        "key": entry.name,
                    },
                },
            })

    if config.secrets:
        for entry in config.secrets:
            env.append({
                "name": entry.name,
                "valueFrom": {
                    "secretKeyRef": {
                        "name": f"{config.app_name}-secret",
                        "key": entry.key,
                    },
                },
            })

    return env


def _resource_requirements(config: AppConfig) -> dict[str, Any] | None:
    requests: dict[str, str] = {}
    limits: dict[str, str] = {}

    if config.cpu_request:
        requests["cpu"] = config.cpu_request
    if config.memory_request:
        requests["memory"] = config.memory_request
    if config.cpu_limit:
        limits["cpu"] = config.cpu_limit
    if config.memory_limit:
        limits["memory"] = config.memory_limit

    if not requests and not limits:
        return None

    result: dict[str, Any] = {}
    if requests:
        result["requests"] = requests
    if limits:
        result["limits"] = limits
    return result


def _volume_mounts_and_volumes(config: AppConfig) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    mounts: list[dict[str, Any]] = []
    volumes: list[dict[str, Any]] = []

    for vol in config.volumes:
        mounts.append({"name": vol.name, "mountPath": vol.mount_path})
        volumes.append({
            "name": vol.name,
            "persistentVolumeClaim": {"claimName": f"{config.app_name}-{vol.name}-pvc"},
        })

    return mounts, volumes


def generate_deployment(config: AppConfig) -> dict[str, Any]:
    labels = config.resolved_labels()
    container: dict[str, Any] = {
        "name": config.app_name,
        "image": config.image,
        "imagePullPolicy": config.image_pull_policy,
    }

    if config.ports:
        container["ports"] = [
            {"name": p.name, "containerPort": p.container_port, "protocol": p.protocol}
            for p in config.ports
        ]

    env = _container_env(config)
    if env:
        container["env"] = env

    resources = _resource_requirements(config)
    if resources:
        container["resources"] = resources

    mounts, volumes = _volume_mounts_and_volumes(config)
    if mounts:
        container["volumeMounts"] = mounts

    pod_spec: dict[str, Any] = {
        "containers": [container],
    }

    if config.create_service_account:
        pod_spec["serviceAccountName"] = config.resolved_service_account_name()

    if volumes:
        pod_spec["volumes"] = volumes

    return {
        "apiVersion": "apps/v1",
        "kind": "Deployment",
        "metadata": _metadata(config.app_name, config.namespace, labels),
        "spec": {
            "replicas": config.replicas,
            "selector": {"matchLabels": {"app": config.app_name}},
            "template": {
                "metadata": {"labels": labels},
                "spec": pod_spec,
            },
        },
    }


def generate_service(config: AppConfig) -> dict[str, Any] | None:
    if not config.create_service or not config.ports:
        return None

    labels = config.resolved_labels()
    return {
        "apiVersion": "v1",
        "kind": "Service",
        "metadata": _metadata(f"{config.app_name}-svc", config.namespace, labels),
        "spec": {
            "type": config.service_type,
            "selector": {"app": config.app_name},
            "ports": [
                {
                    "name": p.name,
                    "port": p.service_port,
                    "targetPort": p.container_port,
                    "protocol": p.protocol,
                }
                for p in config.ports
            ],
        },
    }


def generate_persistent_volume(config: AppConfig, volume_name: str, vol) -> dict[str, Any] | None:
    from ..models.app_config import StorageClass

    if vol.storage_class != StorageClass.PV:
        return None

    capacity = vol.pv_capacity or vol.size
    return {
        "apiVersion": "v1",
        "kind": "PersistentVolume",
        "metadata": _metadata(f"{config.app_name}-{volume_name}-pv", "", config.resolved_labels()),
        "spec": {
            "capacity": {"storage": capacity},
            "accessModes": [vol.access_mode],
            "hostPath": {"path": vol.host_path or f"/data/{config.app_name}/{volume_name}"},
            "persistentVolumeReclaimPolicy": "Retain",
        },
    }


def generate_persistent_volume_claim(config: AppConfig, vol) -> dict[str, Any]:
    return {
        "apiVersion": "v1",
        "kind": "PersistentVolumeClaim",
        "metadata": _metadata(
            f"{config.app_name}-{vol.name}-pvc",
            config.namespace,
            config.resolved_labels(),
        ),
        "spec": {
            "accessModes": [vol.access_mode],
            "resources": {"requests": {"storage": vol.size}},
        },
    }


def generate_cron_job(config: AppConfig, job: "CronJobConfig") -> dict[str, Any]:
    from ..models.app_config import CronJobConfig

    labels = {**config.resolved_labels(), "cronjob": job.name}
    container: dict[str, Any] = {
        "name": job.name,
        "image": job.image or config.image,
        "imagePullPolicy": config.image_pull_policy,
    }

    if job.command:
        container["command"] = job.command
    if job.args:
        container["args"] = job.args

    env = []
    for entry in job.env_vars:
        if entry.source.value == "inline":
            env.append({"name": entry.name, "value": entry.value})
        else:
            env.append({
                "name": entry.name,
                "valueFrom": {
                    "configMapKeyRef": {
                        "name": f"{config.app_name}-config",
                        "key": entry.name,
                    },
                },
            })
    if env:
        container["env"] = env

    pod_spec: dict[str, Any] = {"containers": [container], "restartPolicy": "OnFailure"}
    if config.create_service_account:
        pod_spec["serviceAccountName"] = config.resolved_service_account_name()

    return {
        "apiVersion": "batch/v1",
        "kind": "CronJob",
        "metadata": _metadata(job.name, config.namespace, labels),
        "spec": {
            "schedule": job.schedule,
            "jobTemplate": {
                "spec": {
                    "template": {
                        "metadata": {"labels": labels},
                        "spec": pod_spec,
                    },
                },
            },
        },
    }
