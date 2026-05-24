import logging
from typing import Optional

import requests

logger = logging.getLogger(__name__)


class FrigateClient:
    def __init__(self, url: str, api_key: Optional[str] = None):
        self.url = url
        self.session = requests.Session()
        if api_key:
            self.session.headers['Authorization'] = f'Bearer {api_key}'

    def get_config(self) -> Optional[dict]:
        try:
            r = self.session.get(f'{self.url}/api/config', timeout=10)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            logger.error(f'Failed to get Frigate config: {e}')
            return None

    def set_config(self, config_data: dict, requires_restart: bool = True) -> bool:
        body = {
            'requires_restart': 1 if requires_restart else 0,
            'config_data': config_data,
        }
        try:
            r = self.session.post(f'{self.url}/api/config/set', json=body, timeout=30)
            r.raise_for_status()
            return True
        except Exception as e:
            logger.error(f'Failed to set Frigate config: {e}')
            return False

    def get_camera_config(self, camera_name: str) -> Optional[dict]:
        config = self.get_config()
        if config is None:
            return None
        cam = config.get('cameras', {}).get(camera_name)
        if cam is None:
            logger.error(f'Camera {camera_name!r} not found in Frigate config')
        return cam

    def update_camera_ip(self, full_config: dict, camera_name: str, old_ip: str, new_ip: str) -> bool:
        """Replace old_ip with new_ip in all ffmpeg input paths for camera_name, then push."""
        camera = full_config.get('cameras', {}).get(camera_name)
        if camera is None:
            logger.error(f'Camera {camera_name!r} not found in config')
            return False

        inputs = camera.get('ffmpeg', {}).get('inputs', [])
        changed = False
        for inp in inputs:
            path = inp.get('path', '')
            if old_ip in path:
                inp['path'] = path.replace(old_ip, new_ip)
                changed = True

        if not changed:
            logger.warning(
                f'Camera {camera_name!r}: IP {old_ip} not found in any ffmpeg input paths'
            )
            return False

        return self.set_config(full_config)
