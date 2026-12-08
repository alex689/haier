"""Presentation of the Leader XQGL125-MBLDE697WU1 as one appliance."""

import logging
from collections import Counter
from collections.abc import Sequence
from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.const import Platform, UnitOfTime

from .attribute import HaierAttribute

if TYPE_CHECKING:
    from .device import HaierDevice


_LOGGER = logging.getLogger(__name__)

MODEL = 'XQGL125-MBLDE697WU1'
RELATED_MODEL = 'XQGL125-MHBLDE697WU1'
SHOE_WASHER_BUNDLE_MODEL = f'{MODEL}（洗鞋子件）'
DRUM_NAMES = ('下筒', '小筒 1', '小筒 2')
WASHER_DRUM_IDS = 'washer_drum_ids'
WASHER_DRUM_FIELDS = ('lower_drum', 'small_drum_1', 'small_drum_2')
REMAINING_TIME = 'washer_remaining_time'

APP_DRUM_KEYS = {
    'autodetergentstatus', 'childlockstatus', 'cyclephase', 'doorlockstatus', 'doorstatus',
    'message', 'onoffstatus', 'remainingdetergentstatus', 'remainingrinsetimes', 'remotectrvalid',
    'rinsetimes', 'spinspeed', 'startpause', 'washtemp',
}

WASHER_ATTRIBUTE_NAMES = {
    'cyclephase': '洗涤阶段',
    'laundrycycle': '洗涤程序',
    'laundrycyclestatus': '运行状态',
    'remainingtime': '剩余时间',
    'remainingtimehh': '剩余时间（小时）',
    'remainingtimemm': '剩余时间（分钟）',
    'remotectrvalid': '远程控制',
    'rinsetimes': '漂洗次数',
    'spinspeed': '脱水转速',
    'washprog': '洗涤程序',
    'washprog_sel': '选择程序',
    'washprogread': '当前程序',
    'washtemp': '洗涤温度',
}


def has_washer_app_profile(washer: 'HaierDevice') -> bool:
    """Apply the wash-only profile to the confirmed models, including the shoe-washer bundle."""
    return _drum_profile(washer) in ((MODEL, 0), (SHOE_WASHER_BUNDLE_MODEL, 0))


def washer_app_attributes(attributes: list[HaierAttribute], drum_name: str) -> list[HaierAttribute]:
    """Keep reported controls and states for the wash-only model's app features."""
    by_key = {attr.key.lower(): attr for attr in attributes}
    keys = APP_DRUM_KEYS | (
        {'autosoftenerstatus', 'remainingsoftenerstatus'} if drum_name == DRUM_NAMES[0]
        else {'knockingwashingenabled', 'uvsterilizationstatus'}
    )

    # Prefer the writable entity when the cloud also publishes its read-only mirror.
    for alternatives in (
        ('runningmode', 'runningmode_sel', 'laundrycyclestatus'),
        ('laundrycycle', 'washprog', 'washprog_sel', 'washprogread'),
    ):
        present = [key for key in alternatives if key in by_key]
        if present:
            selected = next((key for key in present if by_key[key].platform == Platform.SELECT), present[0])
            keys.add(selected)

    for duration_key in ('remainingtime', REMAINING_TIME, 'remainingtimemm', 'remainingtimehh'):
        if duration_key in by_key:
            keys.add(duration_key)
            break

    return [attr for attr in attributes if attr.key.lower() in keys]


def is_washer(device: 'HaierDevice') -> bool:
    """Identify washing machines to list first in the manual setup."""
    model = str(device.product_name or '').strip().upper()
    return (
        str(device.type or '').startswith('05')
        or model.startswith(('XQG', 'XQB', 'XQS'))
        or '洗衣' in str(device.name or '')
        or any(attr.key.lower() in {'laundrycycle', 'washprog', 'washprogread'} for attr in device.attributes)
    )


def _drum_profile(device: 'HaierDevice') -> tuple[str, int] | None:
    model = str(device.product_name or '').strip().upper()
    # The washer sold with a shoe washer has its own cloud names for all three drums.
    if model.replace('(', '（').replace(')', '）') == SHOE_WASHER_BUNDLE_MODEL:
        return SHOE_WASHER_BUNDLE_MODEL, 0
    for drum in (1, 2):
        if model == f'HLG125-BLDE697/TB796U1_{drum}':
            return SHOE_WASHER_BUNDLE_MODEL, drum

    for main_model in (MODEL, RELATED_MODEL):
        if model == main_model:
            return main_model, 0
        for drum in (1, 2):
            if model == f'{main_model}_{drum}':
                return main_model, drum

    product_code = str(device.product_code or '').strip().upper()
    # The published cloud records for both models include these exact code/type pairs.
    for profile, code, device_type in (
        ((MODEL, 0), 'CEAES0000', '050011NC'),
        ((MODEL, 1), 'STC1V7010', '050011OC'),
        ((MODEL, 2), 'STC1V7020', '050011OB'),
        ((RELATED_MODEL, 0), 'CEAES6000', '050011TL'),
        ((RELATED_MODEL, 1), 'STD1V70N0', '050011TM'),
        ((RELATED_MODEL, 2), 'STD1V70P0', '050011TN'),
    ):
        if product_code == code and device.type == device_type:
            return profile

    # banto6/haier#268 lists the small drums under a different cloud model.
    for drum, device_type in ((1, '050011OC'), (2, '050011OB')):
        if model == f'XQGL120-BLDV696SU1_{drum}' and (
            product_code == f'STC1V70{drum}0' or (not product_code and device.type == device_type)
        ):
            return MODEL, drum
    return None


def _wifi_model_family(device: 'HaierDevice') -> str | None:
    if isinstance(device.wifi_type, str):
        wifi_type = device.wifi_type.strip().lower()
        if len(wifi_type) >= 32 and all(char in '0123456789abcdef' for char in wifi_type):
            # The model family prefix is shared by the three reported drums.
            return wifi_type[:32]
    return None


def group_three_drum_washers(devices: list['HaierDevice'], manual_drum_ids: Sequence[str] = ()) -> None:
    """Use configured drum IDs, explicit cloud relationships or a unique matching trio."""
    assigned_ids = set()
    if manual_drum_ids:
        if len(manual_drum_ids) != 3 or len(set(manual_drum_ids)) != 3:
            _LOGGER.warning('手动设置的三筒洗衣机需要三个不同的设备')
        else:
            by_id = {device.id: device for device in devices}
            assigned_ids = set(manual_drum_ids)
            if washer := by_id.get(manual_drum_ids[0]):
                for device_id, name in zip(manual_drum_ids, DRUM_NAMES):
                    if drum := by_id.get(device_id):
                        drum.set_washer_drum(washer, name)
            if assigned_ids - by_id.keys():
                _LOGGER.warning('手动设置的三个筒尚未全部出现在海尔设备列表中')
            else:
                _LOGGER.info('已按手动设置合并洗衣机的三个筒')

    candidates = {
        device: profile for device in devices
        if device.id not in assigned_ids and (profile := _drum_profile(device))
    }
    wifi_families = {device: _wifi_model_family(device) for device in candidates}

    groups = []
    for washer, (model, role) in candidates.items():
        if role != 0:
            continue

        child_ids = washer.sub_device_ids
        linked_drums = [
            device for device, profile in candidates.items()
            if profile[0] == model and profile[1] != 0 and device.id.lower() in child_ids
        ]
        drums = linked_drums
        if sorted(candidates[device][1] for device in drums) != [1, 2]:
            family = wifi_families[washer]
            # The bundle has unique model names for the three slots, even across Wi-Fi variants.
            match_wifi = model != SHOE_WASHER_BUNDLE_MODEL
            peers = [
                device for device, profile in candidates.items()
                if profile[0] == model and (
                    not match_wifi or not family or not wifi_families[device] or wifi_families[device] == family
                )
            ]
            drums = [device for device in peers if candidates[device][1] != 0]
            # An incomplete or contradictory response can also describe multiple appliances.
            distinct_families = {
                wifi_families[device] for device in (washer, *drums) if wifi_families[device]
            }
            if (sum(candidates[device][1] == 0 for device in peers) != 1
                    or (match_wifi and len(distinct_families) > 1)
                    or not set(linked_drums).issubset(drums)):
                drums = []

        if sorted(candidates[device][1] for device in drums) == [1, 2]:
            groups.append((washer, *sorted(drums, key=lambda device: candidates[device][1])))

    uses = Counter(device for group in groups for device in group)
    grouped_washers = set()
    for group in groups:
        if all(uses[device] == 1 for device in group):
            grouped_washers.add(group[0])
            for drum, name in zip(group, DRUM_NAMES):
                drum.set_washer_drum(group[0], name)
            _LOGGER.info('已自动合并三筒洗衣机 %s 的三个筒', group[0].product_name)

    for device, (_, role) in candidates.items():
        if role == 0 and device not in grouped_washers:
            _LOGGER.warning('未能自动识别 %s 的两个小筒。请在 Haier 集成设置中选择「三筒洗衣机」', device.product_name)


def remaining_time_attribute(attributes: list[HaierAttribute]) -> HaierAttribute | None:
    """Expose hours and minutes as one duration when the cloud sends them separately."""
    sensors = {attr.key.lower(): attr.key for attr in attributes if attr.platform == Platform.SENSOR}
    if 'remainingtime' in sensors or REMAINING_TIME in sensors:
        return None

    pairs = [
        (sensors[hours], sensors[minutes])
        for suffix in ('', 'up', 'dn')
        if (hours := f'remainingtimehh{suffix}') in sensors
        and (minutes := f'remainingtimemm{suffix}') in sensors
    ]
    if len(pairs) != 1:
        return None

    return HaierAttribute(
        REMAINING_TIME,
        '剩余时间',
        Platform.SENSOR,
        {'device_class': SensorDeviceClass.DURATION, 'native_unit_of_measurement': UnitOfTime.MINUTES},
        {'snapshot_keys': pairs[0]},
    )
