import os

from rosmedic.checks import register
from rosmedic.models import ERROR, INFO, WARN, Finding, Fix


def check_env(env):
    out = []
    if not env.get('ROS_DISTRO') or not env.get('AMENT_PREFIX_PATH'):
        out.append(Finding('ENV_NOT_SOURCED', ERROR,
                           detail='ROS_DISTRO / AMENT_PREFIX_PATH are not set in this shell.',
                           fix=Fix('Source ROS 2 and your workspace',
                                   advice='source /opt/ros/<distro>/setup.bash\n'
                                          'source ~/<ws>/install/setup.bash')))
    raw = env.get('ROS_DOMAIN_ID')
    if raw:
        try:
            n = int(raw)
        except ValueError:
            n = None
        if n is None or n < 0 or n > 232:
            out.append(Finding('ENV_DOMAIN_ID_INVALID', ERROR, detail=f'ROS_DOMAIN_ID={raw!r}',
                               fix=Fix('Use a valid domain id', advice='export ROS_DOMAIN_ID=0')))
        elif n > 101:
            out.append(Finding('ENV_DOMAIN_ID_RANGE', WARN, detail=f'ROS_DOMAIN_ID={n}',
                               fix=Fix('Use an id in 0-101', advice='export ROS_DOMAIN_ID=42')))
    if env.get('ROS_LOCALHOST_ONLY') == '1' or env.get('ROS_AUTOMATIC_DISCOVERY_RANGE') == 'LOCALHOST':
        out.append(Finding('ENV_LOCALHOST_ONLY', INFO,
                           detail='Only nodes on this machine are discoverable.',
                           fix=Fix('Allow discovery on the network',
                                   advice='unset ROS_LOCALHOST_ONLY\n'
                                          'export ROS_AUTOMATIC_DISCOVERY_RANGE=SUBNET')))
    return out


@register('env', needs_ros=False)
def check(ctx):
    return check_env(os.environ)
