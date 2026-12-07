"""Presentation of the Leader XQGL125-MBLDE697WU1 as one appliance."""

from collections import Counter, defaultdict
from typing import TYPE_CHECKING

from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.const import Platform, UnitOfTime

from .attribute import HaierAttribute

if TYPE_CHECKING:
    from .device import HaierDevice


MODEL = 'XQGL125-MBLDE697WU1'
LOWER_DRUM = '下筒'
SMALL_DRUMS = ('小筒 1', '小筒 2')
REMAINING_TIME = 'washer_remaining_time'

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


def _drum_name(device: 'HaierDevice') -> str | None:
    model = (device.product_name or '').strip().upper()
    if model == MODEL:
        return LOWER_DRUM

    # banto6/haier#268 lists the small drums under a different cloud model.
    product_code = (device.product_code or '').strip().upper()
    for index, drum in enumerate(SMALL_DRUMS, 1):
        if model == f'{MODEL}_{index}' or (
            model == f'XQGL120-BLDV696SU1_{index}' and product_code == f'STC1V70{index}0'
        ):
            return drum
    return None


def _wifi_model_family(device: 'HaierDevice') -> str | None:
    wifi_type = device.wifi_type
    if isinstance(wifi_type, str) and len(wifi_type) == 64:
        # The first 32 characters identify the model family shared by the three drums.
        return wifi_type[:32].lower()
    return None


def group_three_drum_washers(devices: list['HaierDevice']) -> None:
    """Link complete groups, preferring an explicit list of child device IDs."""
    candidates = {device: drum for device in devices if (drum := _drum_name(device))}
    families = defaultdict(list)
    for device in candidates:
        if family := _wifi_model_family(device):
            families[family].append(device)

    groups = []
    for parent, drum in candidates.items():
        if drum != LOWER_DRUM:
            continue

        if child_ids := parent.sub_device_ids:
            peers = [device for device in candidates if device.id.lower() in child_ids]
        else:
            peers = families.get(_wifi_model_family(parent), [])
            if sum(candidates[device] == LOWER_DRUM for device in peers) != 1:
                continue

        small_drums = [device for device in peers if candidates[device] in SMALL_DRUMS]
        if sorted(candidates[device] for device in small_drums) == list(SMALL_DRUMS):
            groups.append((parent, *small_drums))

    uses = Counter(device for group in groups for device in group)
    for group in groups:
        if all(uses[device] == 1 for device in group):
            for device in group:
                device.set_washer_drum(group[0], candidates[device])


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
