import logging
import subprocess
import time
from typing import List, Optional

from .config import AppConfig, CameraConfig
from .frigate import FrigateClient

logger = logging.getLogger(__name__)


def ping(ip: str, timeout_seconds: int, count: int) -> bool:
    try:
        result = subprocess.run(
            ['ping', '-c', str(count), '-W', str(timeout_seconds), ip],
            capture_output=True,
            timeout=timeout_seconds * count + 5,
        )
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        logger.debug(f'Ping timed out for {ip}')
        return False
    except Exception as e:
        logger.error(f'Ping error for {ip}: {e}')
        return False


def find_reachable_ip(ips: List[str], timeout_seconds: int, count: int) -> Optional[str]:
    for ip in ips:
        reachable = ping(ip, timeout_seconds, count)
        logger.debug(f'{ip} is {"reachable" if reachable else "unreachable"}')
        if reachable:
            return ip
    return None


def get_current_ip_from_config(camera_config: dict, check_ips: List[str]) -> Optional[str]:
    """Scan ffmpeg input paths to find which of check_ips is currently configured."""
    inputs = camera_config.get('ffmpeg', {}).get('inputs', [])
    for inp in inputs:
        path = inp.get('path', '')
        for ip in check_ips:
            if ip in path:
                return ip
    return None


def check_and_update(config: AppConfig, frigate: FrigateClient) -> None:
    full_config = frigate.get_config()
    if full_config is None:
        logger.error('Could not fetch Frigate config, skipping this cycle')
        return

    for cam in config.cameras:
        logger.info(f'Checking camera {cam.name!r} — candidates: {cam.check_ips}')

        reachable_ip = find_reachable_ip(
            cam.check_ips,
            config.ping_timeout_seconds,
            config.ping_count,
        )

        if reachable_ip is None:
            logger.warning(f'Camera {cam.name!r}: no reachable IP found among {cam.check_ips}')
            continue

        camera_cfg = full_config.get('cameras', {}).get(cam.name)
        if camera_cfg is None:
            logger.error(f'Camera {cam.name!r} not found in Frigate config, skipping')
            continue

        current_ip = get_current_ip_from_config(camera_cfg, cam.check_ips)
        if current_ip is None:
            logger.warning(
                f'Camera {cam.name!r}: none of {cam.check_ips} found in ffmpeg input paths; '
                'check that the camera name and IPs match your Frigate config'
            )
            continue

        if current_ip == reachable_ip:
            logger.info(f'Camera {cam.name!r}: IP {current_ip} is correct, no update needed')
            continue

        logger.info(f'Camera {cam.name!r}: IP changed {current_ip} -> {reachable_ip}, updating Frigate')
        success = frigate.update_camera_ip(full_config, cam.name, current_ip, reachable_ip)
        if success:
            logger.info(f'Camera {cam.name!r}: Frigate config updated successfully')
        else:
            logger.error(f'Camera {cam.name!r}: failed to update Frigate config')


def run_loop(config: AppConfig, frigate: FrigateClient) -> None:
    logger.info(f'Monitor loop started — polling every {config.poll_interval_seconds}s')
    while True:
        time.sleep(config.poll_interval_seconds)
        try:
            check_and_update(config, frigate)
        except Exception as e:
            logger.error(f'Unexpected error during check cycle: {e}', exc_info=True)
