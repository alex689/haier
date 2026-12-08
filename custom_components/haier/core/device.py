import json
import logging
from typing import List

from homeassistant.helpers.entity import DeviceInfo, EntityCategory

from ..const import DOMAIN
from .attribute import HaierAttribute, V1SpecAttributeParser
from .washer import WASHER_ATTRIBUTE_NAMES, has_washer_app_profile, remaining_time_attribute, washer_app_attributes

_LOGGER = logging.getLogger(__name__)


class HaierDevice:
    _raw_data: dict
    _attributes: List[HaierAttribute]

    def __init__(self, client, raw: dict):
        self._client = client
        self._raw_data = raw
        self._attributes = []
        self._washer: HaierDevice | None = None
        self._drum_name: str | None = None
        self.app_entities: set[tuple[str, str]] | None = None

    @property
    def id(self):
        return self._raw_data['deviceId']

    @property
    def name(self):
        return self._raw_data['deviceName'] if 'deviceName' in self._raw_data else self.id

    @property
    def type(self):
        return self._raw_data['deviceType'] if 'deviceType' in self._raw_data else None

    @property
    def product_code(self):
        return self._raw_data['productCodeT'] if 'productCodeT' in self._raw_data else None

    @property
    def product_name(self):
        return self._raw_data['productNameT'] if 'productNameT' in self._raw_data else None

    @property
    def wifi_type(self):
        return self._raw_data.get('wifiType')

    @property
    def sub_device_ids(self) -> set[str]:
        child_ids = self._raw_data.get('subDeviceIds')
        if isinstance(child_ids, list):
            return {device_id.lower() for device_id in child_ids if isinstance(device_id, str) and device_id}
        return set()

    @property
    def attributes(self) -> List[HaierAttribute]:
        return self._attributes

    @property
    def registry_device(self) -> 'HaierDevice':
        return self._washer or self

    @property
    def filter_name(self) -> str:
        if self._drum_name:
            return f'{self.registry_device.name} · {self._drum_name}'
        return self.name

    @property
    def device_info(self) -> DeviceInfo:
        device = self.registry_device
        return DeviceInfo(
            identifiers={(DOMAIN, device.id.lower())},
            name=device.name,
            manufacturer='Leader 统帅' if self._drum_name else '海尔',
            model=device.product_name,
            serial_number=device.id,
        )

    def entity_name(self, attribute: HaierAttribute) -> str:
        if self._drum_name:
            label = WASHER_ATTRIBUTE_NAMES.get(attribute.key.lower(), attribute.display_name)
            if attribute.key.lower() in ('runningmode', 'runningmode_sel') and attribute.platform == Platform.SELECT:
                label = '启动／暂停'
            return f'{self._drum_name} · {label}'
        return attribute.display_name

    def set_washer_drum(self, washer: 'HaierDevice', name: str) -> None:
        self._washer = washer
        self._drum_name = name
        if remaining_time := remaining_time_attribute(self._attributes):
            for attribute in self._attributes:
                if attribute.key in remaining_time.ext['snapshot_keys']:
                    attribute.options['entity_category'] = EntityCategory.DIAGNOSTIC
            self._attributes.append(remaining_time)
        if self._attributes and has_washer_app_profile(washer):
            self._attributes = washer_app_attributes(self._attributes, name)
            self.app_entities = {(attribute.platform, attribute.key.lower()) for attribute in self._attributes}

    async def async_init(self):
        # 解析Attribute
        # noinspection PyBroadException
        try:
            parser = V1SpecAttributeParser()
            attributes = await self._client.get_digital_model_from_cache(self)
            for item in attributes:
                try:
                    attr = parser.parse_attribute(item)
                    if attr:
                        self._attributes.append(attr)
                except:
                    _LOGGER.exception("Haier device %s attribute %s parsing error occurred", self.id, item['name'])

            iter = parser.parse_global(attributes)
            if iter:
                for item in iter:
                    self._attributes.append(item)
        except Exception:
            _LOGGER.exception('Haier device %s init failed', self.id)

    def __str__(self) -> str:
        return json.dumps({
            'id': self.id,
            'name': self.name,
            'type': self.type,
            'product_code': self.product_code,
            'product_name': self.product_name,
            'wifi_type': self.wifi_type
        })
