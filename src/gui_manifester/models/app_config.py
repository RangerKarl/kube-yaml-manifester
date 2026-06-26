from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class EnvSource(str, Enum):
    INLINE = "inline"
    CONFIG_MAP = "configmap"


class StorageClass(str, Enum):
    PVC = "pvc"
    PV = "pv"


@dataclass
class EnvVar:
    name: str
    value: str
    source: EnvSource = EnvSource.INLINE


@dataclass
class SecretEntry:
    name: str
    key: str
    value: str


@dataclass
class PortMapping:
    name: str
    container_port: int
    service_port: int
    protocol: str = "TCP"


@dataclass
class StorageVolume:
    name: str
    mount_path: str
    storage_class: StorageClass = StorageClass.PVC
    size: str = "1Gi"
    access_mode: str = "ReadWriteOnce"
    # PV-only fields
    host_path: str = ""
    pv_capacity: str = ""


@dataclass
class CronJobConfig:
    name: str
    schedule: str
    image: str
    command: list[str] = field(default_factory=list)
    args: list[str] = field(default_factory=list)
    env_vars: list[EnvVar] = field(default_factory=list)


@dataclass
class AppConfig:
    app_name: str
    namespace: str = "default"
    image: str = ""
    replicas: int = 1
    labels: dict[str, str] = field(default_factory=dict)

    create_service_account: bool = True
    service_account_name: str = ""

    create_service: bool = True
    service_type: str = "ClusterIP"

    env_vars: list[EnvVar] = field(default_factory=list)
    secrets: list[SecretEntry] = field(default_factory=list)
    ports: list[PortMapping] = field(default_factory=list)
    volumes: list[StorageVolume] = field(default_factory=list)
    cron_jobs: list[CronJobConfig] = field(default_factory=list)

    image_pull_policy: str = "IfNotPresent"
    cpu_request: str = ""
    memory_request: str = ""
    cpu_limit: str = ""
    memory_limit: str = ""

    def resolved_service_account_name(self) -> str:
        if self.service_account_name:
            return self.service_account_name
        return f"{self.app_name}-sa"

    def resolved_labels(self) -> dict[str, str]:
        labels = {"app": self.app_name}
        labels.update(self.labels)
        return labels

    def config_map_env_vars(self) -> list[EnvVar]:
        return [e for e in self.env_vars if e.source == EnvSource.CONFIG_MAP]

    def inline_env_vars(self) -> list[EnvVar]:
        return [e for e in self.env_vars if e.source == EnvSource.INLINE]
