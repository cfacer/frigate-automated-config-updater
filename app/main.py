import logging
import os
import sys

from .config import load_config
from .frigate import FrigateClient
from .monitor import check_and_update, run_loop

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s: %(message)s',
    datefmt='%Y-%m-%dT%H:%M:%S',
)
logger = logging.getLogger(__name__)


def main() -> None:
    config_path = os.environ.get('CONFIG_PATH', '/config/config.yaml')

    logger.info(f'Loading config from {config_path}')
    try:
        config = load_config(config_path)
    except FileNotFoundError:
        logger.error(f'Config file not found: {config_path}')
        sys.exit(1)
    except Exception as e:
        logger.error(f'Failed to parse config: {e}')
        sys.exit(1)

    frigate = FrigateClient(config.frigate.url, config.frigate.api_key)

    logger.info(f'Frigate URL: {config.frigate.url}')
    logger.info(f'Monitoring {len(config.cameras)} camera(s): {[c.name for c in config.cameras]}')
    logger.info(f'Poll interval: {config.poll_interval_seconds}s')

    # Run an immediate check on startup, then enter the timed loop
    try:
        check_and_update(config, frigate)
    except Exception as e:
        logger.error(f'Initial check failed: {e}', exc_info=True)

    run_loop(config, frigate)


if __name__ == '__main__':
    main()
