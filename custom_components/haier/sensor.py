import logging

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from . import async_register_entity
from .core.attribute import HaierAttribute
from .core.device import HaierDevice
from .entity import HaierAbstractEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities) -> None:
    await async_register_entity(
        hass,
        entry,
        async_add_entities,
        Platform.SENSOR,
        _create_sensor,
    )


def _create_sensor(device: HaierDevice, attribute: HaierAttribute) -> 'HaierSensor':
    if 'snapshot_keys' in attribute.ext:
        return HaierWasherRemainingTime(device, attribute)
    return HaierSensor(device, attribute)


class HaierSensor(HaierAbstractEntity, SensorEntity):

    def __init__(self, device: HaierDevice, attribute: HaierAttribute):
        super().__init__(device, attribute)

    def _update_value(self):
        comparison_table = self._attribute.ext.get('value_comparison_table', {})

        value = self._attributes_data[self._attribute.key]
        if value in (None, ''):
            self._attr_native_value = None
            return

        self._attr_native_value = comparison_table.get(str(value), value)


class HaierWasherRemainingTime(HaierSensor):
    """Show a drum's reported time as one duration in minutes."""

    def _update_value(self):
        hours_key, minutes_key = self._snapshot_keys
        try:
            hours = int(str(self._attributes_data.get(hours_key)))
            minutes = int(str(self._attributes_data.get(minutes_key)))
        except ValueError:
            self._attr_native_value = None
            return

        self._attr_native_value = hours * 60 + minutes if 0 <= hours < 255 and 0 <= minutes < 60 else None

