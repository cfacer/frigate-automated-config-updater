from dataclasses import dataclass, field
from typing import List, Optional
import yaml


@dataclass
class CameraConfig:
    name: str
    check_ips: List[str]


@dataclass
class FrigateSettings:
    url: str
    api_key: Optional[str] = None


@dataclass
class AppConfig:
    frigate: FrigateSettings
    cameras: List[CameraConfig]
    poll_interval_seconds: int = 180
    ping_timeout_seconds: int = 2
    ping_count: int = 3


def load_config(path: str) -> AppConfig:
    with open(path) as f:
        data = yaml.safe_load(f)

    frigate_data = data['frigate']
    frigate = FrigateSettings(
        url=frigate_data['url'].rstrip('/'),
        api_key=frigate_data.get('api_key'),
    )

    cameras = [
        CameraConfig(
            name=cam['name'],
            check_ips=cam['check_ips'],
        )
        for cam in data['cameras']
    ]

    return AppConfig(
        frigate=frigate,
        cameras=cameras,
        poll_interval_seconds=data.get('poll_interval_seconds', 180),
        ping_timeout_seconds=data.get('ping_timeout_seconds', 2),
        ping_count=data.get('ping_count', 3),
    )
