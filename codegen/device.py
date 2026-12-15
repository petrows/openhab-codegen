from pydoc_data.topics import topics
import re
from typing import List
import numpy as np
from codegen.item import Generic_Item, Item, MQTT_Item
from codegen.thing import *
from pprint import pprint
import json
import jinja2

# Simple information channes, read only (all devices)
DEVICE_SIMPLE_CHANNELS = [
    {'id': 'temperature', 'title': 'temp [%.0f %unit%]', 'type': 'Number:Temperature', 'unit': 'C°' },
    {'id': 'local_temperature', 'title': 'temp [%.0f %unit%]', 'type': 'Number:Temperature', 'icon': 'temperature', 'unit': 'C°' },
    {'id': 'chip_temperature', 'title': 'chip [%.0f %unit%]', 'type': 'Number:Temperature', 'icon': 'temperature', 'unit': 'C°' },
    {'id': 'dewpoint', 'title': 'dewpoint [%.0f %unit%]', 'type': 'Number:Temperature', 'icon': 'temperature', 'unit': 'C°' },
    {'id': 'humidity', 'title': 'humidity  [%.0f %%]', 'type': 'Number:Dimensionless', 'unit': '%' },
    {'id': 'pressure', 'title': 'pressure  [%.0f %unit%]', 'type': 'Number:Pressure', 'unit': 'hPa' },
    {'id': 'leak', 'title': '[%s]', 'type': 'Switch', 'icon': 'flow', 'channel_args': {'on':'true','off':'false'} },
    {'id': 'contact', 'title': '[%s]', 'type': 'Contact', 'icon': 'door', 'channel_args': {'on':'false','off':'true'} },
    {'id': 'occupancy', 'title': '[%s]', 'type': 'Switch', 'icon': 'motion', 'channel_args': {'on':'true','off':'false'} },
    {'id': 'illuminance_lux', 'title': ' light [%d %unit%]', 'type': 'Number:Illuminance', 'icon': 'sun', 'unit': 'lx' },
    {'id': 'illuminance', 'title': ' light raw [%d]', 'type': 'Number:Dimensionless', 'icon': 'sun' },
    {'id': 'position', 'title': 'POS [%.0f %%]', 'type': 'Number:Dimensionless', 'icon': 'heating', 'unit': '%' },
    {'id': 'co2', 'title': 'CO₂ [%d ppm]', 'type': 'Number:Dimensionless', 'icon': 'co2', 'unit': 'ppm' },
    {'id': 'co2_led', 'title': 'CO₂ alarm [%s]', 'type': 'Switch', 'icon': 'alarm'},
    {'id': 'battery', 'title': ' BAT [%d %%]', 'type': 'Number:Dimensionless', 'icon': 'battery', 'unit': '%'},
    {'id': 'battery_voltage', 'title': '[%.0f mV]', 'type': 'Number:ElectricPotential', 'icon': 'energy', 'unit': 'mV'},
    {'id': 'ac_frequency', 'title': 'freq [%d Hz]', 'type': 'Number:Frequency', 'icon': 'energy', 'unit': 'Hz', 'topic_id': 'ac_frequency'},
    {'id': 'ac_power_factor', 'title': 'factor [%d %%]', 'type': 'Number:Dimensionless', 'icon': 'energy', 'unit': '%', 'topic_id': 'power_factor'},
    {'id': 'ac_voltage', 'title': '[%.1f V]', 'type': 'Number:ElectricPotential', 'icon': 'energy', 'unit': 'V', 'topic_id': 'voltage'},
    {'id': 'ac_voltage_a', 'title': 'A [%.1f V]', 'type': 'Number:ElectricPotential', 'icon': 'energy', 'unit': 'V', 'topic_id': 'voltage_a'},
    {'id': 'ac_voltage_b', 'title': 'B [%.1f V]', 'type': 'Number:ElectricPotential', 'icon': 'energy', 'unit': 'V', 'topic_id': 'voltage_b'},
    {'id': 'ac_voltage_c', 'title': 'C [%.1f V]', 'type': 'Number:ElectricPotential', 'icon': 'energy', 'unit': 'V', 'topic_id': 'voltage_c'},
    {'id': 'ac_current', 'title': '[%.2f A]', 'type': 'Number:ElectricCurrent', 'icon': 'energy', 'unit': 'A', 'topic_id': 'current'},
    {'id': 'ac_current_a', 'title': 'A [%.2f A]', 'type': 'Number:ElectricCurrent', 'icon': 'energy', 'unit': 'A', 'topic_id': 'current_a'},
    {'id': 'ac_current_b', 'title': 'B [%.2f A]', 'type': 'Number:ElectricCurrent', 'icon': 'energy', 'unit': 'A', 'topic_id': 'current_b'},
    {'id': 'ac_current_c', 'title': 'C [%.2f A]', 'type': 'Number:ElectricCurrent', 'icon': 'energy', 'unit': 'A', 'topic_id': 'current_c'},
    {'id': 'ac_power', 'title': '[%.1f W]', 'type': 'Number:Power', 'icon': 'energy', 'unit': 'W', 'topic_id': 'power'},
    {'id': 'ac_power_a', 'title': 'A [%.1f W]', 'type': 'Number:Power', 'icon': 'energy', 'unit': 'W', 'topic_id': 'power_a'},
    {'id': 'ac_power_b', 'title': 'B [%.1f W]', 'type': 'Number:Power', 'icon': 'energy', 'unit': 'W', 'topic_id': 'power_b'},
    {'id': 'ac_power_c', 'title': 'C [%.1f W]', 'type': 'Number:Power', 'icon': 'energy', 'unit': 'W', 'topic_id': 'power_c'},
    {'id': 'ac_energy', 'title': '[%.1f kWh]', 'type': 'Number:Energy', 'icon': 'energy', 'unit': 'kWh', 'topic_id': 'energy'},
]

class Device:
    """
        Represents device record from config
    """

    def __init__(self, config_device, config_type) -> None:
        self.type = config_type
        self.tags = config_type['types'] # Device 'tags'
        self.config_device = config_device
        self.channels = config_device.get('channels', {})
        self.sensors = config_device.get('sensors', {})
        self.expire = config_device.get('expire', None)
        self.expire_sec = self.get_expire_sec()
        self.icon = config_device.get('icon', None)
        self.groups = config_device.get('groups', {})
        self.meta = config_device.get('meta', {})
        self.groups_skip_auto = config_device.get('groups_skip_auto', [])
        self.labels = config_device.get('labels', {})
        self.y2m = config_device.get('y2m', {})

        # If device needs rules, we will store it here
        self.rules_header = []
        self.rules = []

        # Device ID
        # Simple: just use ID
        if 'id' in config_device:
            self.id = config_device['id']
        # Channel-driven: use from channel? Use first
        elif len(self.channels):
            self.id = list(self.channels.values())[0]['id']
        else:
            raise RuntimeError("Item %s: cant find ID", config_device)

        # Device Name
        # Simple: just use Name
        if 'name' in config_device:
            self.name = config_device['name']
        # Channel-driven: use from channel? Use first
        elif len(self.channels):
            self.name = list(self.channels.values())[0]['name']
        else:
            raise RuntimeError("Item %s: cant find Name", config_device)

        # Custom device ID (for MQTT topic)
        if 'device_id' in config_device:
            self.device_id = config_device['device_id']

        # Transition config
        # Default - from device, else 1
        transition_default = 1
        # Relay device does not have transition by default
        if self.has_tag('plug'): transition_default = 0
        # Read config / device / default option

        # Transition (seconds)
        self.transition_sw = self.get_device_config_option('transition_sw', transition_default)
        self.transition_brightness = self.get_device_config_option('transition_brightness', transition_default)

        # Custom device options
        # Brightness limits (we have minimal default is 1 - to ensure ON state)
        self.brightness_min = self.get_device_config_option('dim_min', 1)
        self.brightness_max = self.get_device_config_option('dim_max', 254)
        # Color limits (Mired)
        self.ct_min = self.get_device_config_option('ct_min', 150)
        self.ct_max = self.get_device_config_option('ct_max', 500)
        # Color CT apply when ON
        self.ct_auto = self.get_device_config_option('ct_auto', True)
        # Proxy state - filter states from groups, if already set
        # Workaround: https://github.com/Koenkk/zigbee2mqtt/issues/14714
        self.proxy_state = self.type.get('proxy_state', False)
        # Proxy state will request device state after filtering by default
        self.proxy_state_request = self.type.get('proxy_state_request', True)
        # Thermostat modes
        self.thermostat_control_mode = self.type.get('thermostat_control_mode', 'system_mode')

        # Zigbee only: Zigbee address
        self.zigbee_id = config_device.get('zigbee_id', None)

    def set_global_config(self, config_global):
        """
            Set global options (like broker address, settings, etc)
        """
        self.config = config_global
        self.mqtt_topic = self.config.get('mqtt_topic', 'zigbee2mqtt')

    def get_mqtt_broker_id(self) -> str:
        """
            MQTT broker (Thing mqtt:broker:<id>) of the device:
            * Tasmota: device option 'mqtt_broker_id' (device on another broker)
            * else: global config
        """
        if 'mqtt_broker_id' in self.config_device:
            if not self.is_tasmota():
                raise ValueError(f"Device {self.id}: 'mqtt_broker_id' is supported for Tasmota devices only")
            return self.config_device['mqtt_broker_id']
        return self.config['mqtt_broker_id']

    def get_device_config_option(self, option, default):
        """
            Get config option, return first found:
            * device
            * device type
            * default
        """
        if option in self.config_device: return self.config_device.get(option)
        if option in self.type: return self.type.get(option)
        return default

    def get_device_address(self):
        # Zigbee: return device address
        if np.in1d(['zigbee'], self.type['types']).any():
            return self.zigbee_id
        # Others: return device ID
        return self.id

    def get_device_address_short(self):
        # Zigbee: return device address
        if np.in1d(['zigbee'], self.type['types']).any():
            return self.zigbee_id[-4:]
        # Others: return device ID
        return self.id

    def get_zigbee_device_config(self):
        """
            This function returns additional config for devices.yaml
        """
        cfg = {}
        if self.is_simulated_brightness():
            cfg['simulated_brightness'] = {
                'delta': 5,
                'interval': 100,
            }
        return cfg

    def get_id(self) -> str:
        return self.id

    def get_label(self) -> str:
        return f"{self.name} ({self.get_device_address()})"

    def get_comment(self) -> List[str]:
        conf_str = []
        conf_str.append(f"// {self.get_label()}")
        conf_str.append(
            f"// {self.type['device_name']}"
            f" / {self.type['device_url']}"
        )
        return conf_str

    def get_expire(self, command='OFF') -> str:
        if self.expire:
            return f'{self.expire},command={command}'
        else:
            return None

    def get_channel_expire(self, channel: str, command='OFF') -> str:
        if channel in self.channels and 'expire' in self.channels[channel]:
            return f'{self.channels[channel]["expire"]},command={command}'
        return None

    def get_groups(self, type: str) -> List[str]:
        groups = []
        if not type in self.groups_skip_auto:
            groups.append('g_all_' + type)
        if type in self.groups:
            groups.extend(self.groups[type])
        return groups

    def get_meta(self, type: str) -> List[str]:
        meta = []
        if type in self.meta:
            meta.extend(self.meta[type])
        return meta

    def get_channel_groups(self, channel: str, type: str) -> List[str]:
        groups = []
        if type and not type in self.groups_skip_auto:
            groups.append('g_all_' + type)
        # Get groups for registered channels (having 'channels' section)
        if channel in self.channels and 'groups' in self.channels[channel] and type in self.channels[channel]['groups']:
            groups.extend(self.channels[channel]['groups'][type])
        # Get groups for device-wide groups (having 'groups' section)
        if type in self.groups:
            groups.extend(self.groups[type])
        return groups

    def get_icon(self, default='light') -> str:
        if self.icon:
            return self.icon
        return default

    def get_name(self) -> str:
        return self.name

    def get_channel_type_from_item(self, item: dict) -> str:
        item_type = item['type']
        if 'Number' in item_type: return 'number'
        if 'Switch' in item_type: return 'switch'
        if 'Contact' in item_type: return 'contact'
        return 'string'

    # Request remap some channels?
    def get_mqtt_remap(self, id: str) -> str:
        # If not set -> return
        if 'mqtt_remap' not in self.type:
            return id
        if id in self.type['mqtt_remap']:
            return self.type['mqtt_remap'][id]
        return id

    def get_expire_sec(self) -> int:
        ret = 0
        if not self.expire:
            return ret
        s = re.search(r'(\d+)s', self.expire)
        if s: ret = ret + int(s.group(1))
        s = re.search(r'(\d+)m', self.expire)
        if s: ret = ret + int(s.group(1)) * 60
        s = re.search(r'(\d+)h', self.expire)
        if s: ret = ret + int(s.group(1)) * 60 * 60

        if not ret:
            raise RuntimeError("Unknown expire format " + self.expire)

        return ret

    def is_simulated_brightness(self) -> bool:
        simulated = False # Default is no
        if 'simulated_brightness' in self.config:
            return self.config['simulated_brightness']
        if 'simulated_brightness' in self.type:
            return self.type['simulated_brightness']
        return False

    def is_tasmota(self) -> bool:
        return np.in1d(['tasmota'], self.tags).any()

    def is_zigbee(self) -> bool:
        return np.in1d(['zigbee'], self.tags).any()

    def is_petrows(self) -> bool:
        return np.in1d(['petrows'], self.tags).any()

    def has_monitoring(self) -> bool:
        return np.in1d(['activity'], self.tags).any()

    def has_tag(self, tag: str) -> bool:
        return tag in self.tags

    def has_tag_any(self, *tags) -> bool:
        return np.in1d(tags, self.tags).any()

    def has_tasmota_sensors_types(self) -> List[str]:
        if 'tasmota_sensors' in self.type:
            return [x['type'] for x in self.type['tasmota_sensors']]
        return []

    def has_tasmota_sensor(self, tag: str) -> bool:
        return tag in self.has_tasmota_sensors_types()

    def has_tasmota_sensor_any(self, *tags) -> bool:
        return np.in1d(tags, self.has_tasmota_sensors_types()).any()

    def get_rules(self) -> List[str]:
        return self.rules

    def get_rules_header(self) -> List[str]:
        return self.rules_header

    def get_things(self) -> List[Thing]:
        """
            Prepare list of Things
        """

        things = list()

        # Generate items list for Tasmota devices
        if self.is_tasmota():
            things.extend(self.get_things_tasmota())

        # Generate items list for Zigbee devices
        if self.is_zigbee():
            things.extend(self.get_things_zigbee())

        # Generate items list for DIY devices
        if self.is_petrows():
            things.extend(self.get_things_petrows())

        return things

    def get_things_tasmota(self) -> List[Thing]:
        """
            Things for Tasmota.
            It has MQTT driven items, generate thing from this device
        """

        channels = []

        state_topic = f"tele/{self.get_device_address()}/STATE"
        sensor_topic = f"tele/{self.get_device_address()}/SENSOR"
        result_topic = f"stat/{self.get_device_address()}/RESULT"

        # All tasmota reports some standart channels (WiFi signal, etc)

        # WiFi signal values
        channels.append(MQTT_ThingChannel(
            type='number',
            id='rssi',
            args={
                'stateTopic': state_topic,
                'transformationPattern': "JSONPATH:$.Wifi.RSSI",
            },
        ))
        channels.append(MQTT_ThingChannel(
            type='string',
            id='bssid',
            args={
                'stateTopic': state_topic,
                'transformationPattern': "JSONPATH:$.Wifi.BSSId",
            },
        ))
        # Load average
        channels.append(MQTT_ThingChannel(
            type='number',
            id='la',
            args={
                'stateTopic': state_topic,
                'transformationPattern': "JSONPATH:$.LoadAvg",
            },
        ))
        # Monitoring?
        if self.has_monitoring():
            channels.append(MQTT_ThingChannel(
                type='datetime',
                id='activity',
                args={
                    'stateTopic': state_topic,
                    'transformationPattern': "JS:codegen-activity.js",
                },
            ))

        # Enumerate device-specific channels

        # Tasmota control channels
        if 'tasmota_channels' in self.type:
            for channel in self.type['tasmota_channels']:
                channel_args = {
                    'stateTopic': result_topic,
                    'transformationPattern': f'REGEX:(.*"{channel['id']}".*)∩JSONPATH:$.{channel['id']}',
                    'commandTopic': f"cmnd/{self.get_device_address()}/{channel['id']}",
                }
                channel_mode = channel.get('mode', None)
                if 'switch' == channel['type']:
                    channel_args['on'] = "ON"
                    channel_args['off'] = "OFF"
                if 'dimmer' == channel['type']:
                    channel_args['min'] = "1"
                    channel_args['max'] = "100"
                if 'ct' == channel_mode:
                    channel_args['min'] = "150"
                    channel_args['max'] = "500"
                channel_unit = channel.get('unit', None)
                if (channel_unit):
                    channel_args['unit'] = channel_unit
                # Fix reserved values usage
                channel_id = channel['id'].lower()
                channels.append(MQTT_ThingChannel(
                    type=channel['type'],
                    id=channel_id,
                    args=channel_args,
                ))

        # Tasmota sensors
        if 'tasmota_sensors' in self.type:
            for channel in self.type['tasmota_sensors']:
                channel_args = {
                    'stateTopic': sensor_topic,
                    'transformationPattern': f"JSONPATH:${channel['path']}",
                }
                # Fix reserved values usage
                channel_id = channel['id'].lower()
                # Find channel in simple-channels
                channel_simple = next((x for x in DEVICE_SIMPLE_CHANNELS if x['id'] == channel_id), None)
                if channel_simple:
                    if 'unit' in channel_simple:
                        channel_args['unit'] = channel_simple['unit']

                channels.append(MQTT_ThingChannel(
                    type='number',
                    id=channel_id,
                    args=channel_args,
                ))

        # Get Thing

        thing = MQTT_Thing(
            id=self.get_device_address(),
            name=self.name,
            broker=self.get_mqtt_broker_id(),
            channels=channels,
        )

        return [thing]

    def get_things_zigbee(self) -> List[Thing]:
        """
            Things for Zigbee.
            It has MQTT driven items, generate thing from this device
        """

        channels = []

        command_topic = f"{self.mqtt_topic}/{self.id}/set"
        state_topic = f"{self.mqtt_topic}/{self.id}"

        # Device has switch (Lamp, Wall socket)
        if self.has_tag_any('lamp', 'plug'):
            channels.append(MQTT_ThingChannel(
                type='switch',
                id='state',
                args={
                    'stateTopic': state_topic,
                    'commandTopic': command_topic,
                    'transformationPattern': 'JSONPATH:$.state',
                    'transformationPatternOut': f'JS:codegen-cmd-value.js?f=state&t={self.transition_sw}&exp={self.expire_sec}',
                },
            ))
        # Device has switch (multi-gang) option
        if self.has_tag('plug_mt'):
            for channel_id, _ in self.channels.items():
                channels.append(MQTT_ThingChannel(
                    type='switch',
                    id=f'state_{channel_id}',
                    args={
                        'stateTopic': state_topic,
                        'commandTopic': command_topic,
                        'transformationPattern': f'JSONPATH:$.state_{channel_id}',
                        'formatBeforePublish': json.dumps({f'state_{channel_id}': "%s"})
                    },
                ))

        # Device has curtain/blinds (single-gang) option
        if self.has_tag('blinds'):
            channels.append(MQTT_ThingChannel(
                type='string',
                id=f'moving',
                args={
                    'stateTopic': state_topic,
                    'transformationPattern': f'JSONPATH:$.moving',
                },
            ))
            channels.append(MQTT_ThingChannel(
                type='string',
                id=f'state',
                args={
                    'stateTopic': state_topic,
                    'commandTopic': command_topic,
                    'transformationPattern': f'JSONPATH:$.state',
                    'formatBeforePublish': json.dumps({f'state': "%s"})
                },
            ))
            channels.append(MQTT_ThingChannel(
                type='dimmer',
                id=f'position',
                args={
                    'stateTopic': state_topic,
                    'commandTopic': command_topic,
                    'transformationPattern': f'JS:codegen-rpos.js?channel=position',
                    'transformationPatternOut': f'JS:codegen-cmd-rpos.js?channel=position',
                },
            ))
            channels.append(MQTT_ThingChannel(
                type='switch',
                id=f'calibration',
                args={
                    'stateTopic': state_topic,
                    'commandTopic': command_topic,
                    'transformationPattern': f'JSONPATH:$.calibration',
                    'formatBeforePublish': json.dumps({f'calibration': "%s"})
                },
            ))
        # Device has curtain/blinds (multi-gang) option
        if self.has_tag('blinds_mt'):
            for channel_id, _ in self.channels.items():
                channels.append(MQTT_ThingChannel(
                    type='string',
                    id=f'moving_{channel_id}',
                    args={
                        'stateTopic': state_topic,
                        'transformationPattern': f'JSONPATH:$.moving_{channel_id}',
                    },
                ))
                channels.append(MQTT_ThingChannel(
                    type='string',
                    id=f'state_{channel_id}',
                    args={
                        'stateTopic': state_topic,
                        'commandTopic': command_topic,
                        'transformationPattern': f'JSONPATH:$.state_{channel_id}',
                        'formatBeforePublish': json.dumps({f'state_{channel_id}': "%s"})
                    },
                ))
                channels.append(MQTT_ThingChannel(
                    type='dimmer',
                    id=f'position_{channel_id}',
                    args={
                        'stateTopic': state_topic,
                        'commandTopic': command_topic,
                        'transformationPattern': f'JS:codegen-rpos.js?channel=position_{channel_id}',
                        'transformationPatternOut': f'JS:codegen-cmd-rpos.js?channel=position_{channel_id}',
                    },
                ))
                channels.append(MQTT_ThingChannel(
                    type='switch',
                    id=f'calibration_{channel_id}',
                    args={
                        'stateTopic': state_topic,
                        'commandTopic': command_topic,
                        'transformationPattern': f'JSONPATH:$.calibration_{channel_id}',
                        'formatBeforePublish': json.dumps({f'calibration_{channel_id}': "%s"})
                    },
                ))
        # Lamps have dimmer
        if self.has_tag('lamp'):
            # Normal control point
            channels.append(MQTT_ThingChannel(
                type='dimmer',
                id='dim',
                args={
                    'stateTopic': state_topic,
                    'commandTopic': command_topic,
                    'transformationPattern': 'REGEX:(.*"brightness".*)∩JS:codegen-brightness.js',
                    'transformationPatternOut': 'JS:codegen-cmd-value.js?f=brightness&t=' + str(self.transition_brightness) + '&exp=0',
                    'min': self.brightness_min,  # Dedvice type could change that
                    'max': self.brightness_max,
                },
            ))
            # Control point for fast change - for dimmers
            channels.append(MQTT_ThingChannel(
                type='dimmer',
                id='dim_fast',
                args={
                    'stateTopic': state_topic,
                    'commandTopic': command_topic,
                    'transformationPattern': 'REGEX:(.*"brightness".*)∩JS:codegen-brightness.js',
                    'transformationPatternOut': 'JS:codegen-cmd-value.js?f=brightness&t=0&exp=0',
                    'min': self.brightness_min,  # Dedvice type could change that
                    'max': self.brightness_max,
                },
            ))
        # Lamps have color temp?
        if self.has_tag('ct'):
            channels.append(MQTT_ThingChannel(
                type='dimmer',
                id='ct',
                args={
                    'stateTopic': state_topic,
                    'commandTopic': command_topic,
                    'transformationPattern': 'REGEX:(.*"color_temp".*)∩JSONPATH:$.color_temp',
                    'transformationPatternOut': 'JS:codegen-cmd-value.js?f=color_temp&t=3&exp=0',
                    'min': self.ct_min,
                    'max': self.ct_max,
                },
            ))
        # Lamps have color?
        if self.has_tag('color'):
            channels.append(MQTT_ThingChannel(
                type='color',
                id='color',
                args={
                    'commandTopic': command_topic,
                    'transformationPatternOut': 'JS:codegen-cmd-color_xy.js',
                },
            ))
            channels.append(MQTT_ThingChannel(
                type='string',
                id='color_mode',
                args={
                    'stateTopic': state_topic,
                    'transformationPattern': 'REGEX:(.*"color_mode".*)∩JSONPATH:$.color_mode',
                },
            ))
        # Device is remote
        if self.has_tag('remote'):
            channels.append(MQTT_ThingChannel(
                type='string',
                id='action',
                args={
                    'stateTopic': state_topic,
                    'commandTopic': command_topic,
                    'transformationPattern': 'REGEX:(.*"action".*)∩JSONPATH:$.action',
                    'trigger': 'true',
                },
            ))
            # Simulate brightness?
            if self.is_simulated_brightness():
                # Saved brightness (absolute value)
                channels.append(MQTT_ThingChannel(
                    type='dimmer',
                    id='dim',
                    args={
                        'stateTopic': state_topic,
                        'transformationPattern': 'REGEX:(.*"action_brightness_delta".*)∩JSONPATH:$.brightness',
                        'min': 1,
                        'max': 255,
                    },
                ))
                # Delta brightness (relative value)
                channels.append(MQTT_ThingChannel(
                    type='number',
                    id='action_dim',
                    args={
                        'stateTopic': state_topic,
                        'transformationPattern': 'REGEX:(.*"action_brightness_delta".*)∩JSONPATH:$.action_brightness_delta',
                        'trigger': 'true',
                    },
                ))
        # Device is TRV
        if self.has_tag('thermostat'):
            channels.append(MQTT_ThingChannel(
                type='number',
                id='thermostat',
                args={
                    'stateTopic': state_topic,
                    'commandTopic': command_topic,
                    'transformationPattern': 'REGEX:(.*"current_heating_setpoint".*)∩JSONPATH:$.current_heating_setpoint',
                    'transformationPatternOut': 'JS:codegen-cmd-float.js?f=current_heating_setpoint',
                    'unit': 'C°',
                },
            ))
            channels.append(MQTT_ThingChannel(
                type='string',
                id='thermostat_mode',
                args={
                    'stateTopic': state_topic,
                    'commandTopic': command_topic,
                    'transformationPattern': 'REGEX:(.*"system_mode".*)∩JSONPATH:$.system_mode',
                    'formatBeforePublish': json.dumps({'system_mode': '%s'})
                },
            ))
            channels.append(MQTT_ThingChannel(
                type='string',
                id='thermostat_preset',
                args={
                    'stateTopic': state_topic,
                    'commandTopic': command_topic,
                    'transformationPattern': 'REGEX:(.*"preset".*)∩JSONPATH:$.preset',
                    'formatBeforePublish': json.dumps({'preset': '%s'})
                },
            ))
            # Command topic depends on control mode
            control_mode_js = ''
            if self.thermostat_control_mode != 'system_mode':
                control_mode_js = '-' + self.thermostat_control_mode
            channels.append(MQTT_ThingChannel(
                type='switch',
                id='thermostat_enable',
                args={
                    'stateTopic': state_topic,
                    'commandTopic': command_topic,
                    'transformationPattern': f'REGEX:(.*"system_mode".*)∩JS:codegen-thermostat-enable{control_mode_js}.js',
                    'transformationPatternOut': f'JS:codegen-cmd-thermostat-enable{control_mode_js}.js',
                },
            ))
            # Local calibration value
            channels.append(MQTT_ThingChannel(
                type='string',
                id='local_temperature_calibration',
                args={
                    'stateTopic': state_topic,
                    'commandTopic': command_topic,
                    'transformationPattern': 'REGEX:(.*"local_temperature_calibration".*)∩JSONPATH:$.local_temperature_calibration',
                    'transformationPatternOut': 'JS:codegen-cmd-float.js?f=local_temperature_calibration',
                    'unit': 'C°',
                },
            ))

        for metric in DEVICE_SIMPLE_CHANNELS:
            if self.has_tag(metric['id']):
                # Topic ID to be parsed from MQTT
                topic_item_id = metric.get('topic_id', metric["id"])
                # Remap topic ID?
                topic_item_id = self.get_mqtt_remap(topic_item_id)
                args = {
                    'stateTopic': state_topic,
                    'transformationPattern': f'REGEX:(.*"{topic_item_id}".*)∩JSONPATH:$.{topic_item_id}',
                }
                if 'unit' in metric:
                    args['unit'] = metric['unit']
                if 'channel_args' in metric:
                    args = args | metric['channel_args']
                channels.append(MQTT_ThingChannel(
                    type=self.get_channel_type_from_item(metric),
                    id=metric['id'],
                    args=args,
                ))

        # Monitoring?
        if self.has_monitoring():
            channels.append(MQTT_ThingChannel(
                type='datetime',
                id='activity',
                args={
                    'stateTopic': state_topic,
                    'transformationPattern': "JS:codegen-activity.js",
                },
            ))

        # Battery control
        if self.has_tag('battery'):
            channels.append(MQTT_ThingChannel(
                type='switch',
                id='battery_low',
                args={
                    'stateTopic': state_topic,
                    'transformationPattern': 'REGEX:(.*"battery".*)∩JS:codegen-lowbat.js',
                },
            ))
        else:
            if self.has_tag('battery_low'):
                channels.append(MQTT_ThingChannel(
                    type='switch',
                    id='battery_low',
                    args={
                        'stateTopic': state_topic,
                        'transformationPattern': 'REGEX:(.*"battery_low".*)∩JSONPATH:$.battery_low',
                        'on': 'true',
                        'off': 'false',
                    },
                ))

        # If device reports battery voltage, we can decide
        if self.has_tag('battery_voltage'):
            batt_type = self.type['batt_type']
            channels.append(MQTT_ThingChannel(
                type='switch',
                id='battery_low',
                args={
                    'stateTopic': state_topic,
                    'transformationPattern': f'REGEX:(.*"battery".*)∩S:codegen-lowbat-{batt_type}.js',
                    'unit': 'mV',
                },
            ))

        # Zigbee channels
        channels.append(MQTT_ThingChannel(
            type='number',
            id='link',
            args={
                'stateTopic': state_topic,
                'transformationPattern': 'REGEX:(.*"linkquality".*)∩JSONPATH:$.linkquality',
            },
        ))
        channels.append(MQTT_ThingChannel(
            type='switch',
            id='ota',
            args={
                'stateTopic': state_topic,
                'transformationPattern': 'REGEX:(.*"update_available".*)∩JSONPATH:$.update_available',
                'on': 'true',
                'off': 'false',
            },
        ))

        # Monitoring?
        if self.has_monitoring():
            channels.append(MQTT_ThingChannel(
                type='datetime',
                id='activity',
                args={
                    'stateTopic': state_topic,
                    'transformationPattern': "JS:codegen-activity.js",
                },
            ))

        # Get Thing

        thing = MQTT_Thing(
            id=self.id,
            name=self.name,
            broker=self.get_mqtt_broker_id(),
            channels=channels,
        )

        return [thing]

    def get_things_petrows(self) -> List[Thing]:
        """
            Things for DIY devices.
            It has MQTT driven items, generate thing from this device
        """

        channels = []

        state_topic = f"petrows/{self.device_id}/STATE"

        # Device is DiY CO₂ sensor
        if self.has_tag('co2'):
            channels.append(MQTT_ThingChannel(
                type='number',
                id='co2',
                args={
                    'stateTopic': state_topic,
                    'transformationPattern': 'JSONPATH:$.S8.CO2',
                    'unit': 'ppm',
                },
            ))
            channels.append(MQTT_ThingChannel(
                type='switch',
                id='co2_led',
                args={
                    'stateTopic': state_topic,
                    'transformationPattern': 'JSONPATH:$.S8.led',
                    'on': '1',
                    'off': '0',
                },
            ))

        # Device is DiY DHT22 sensor
        if self.has_tag('dht22'):
            channels.append(MQTT_ThingChannel(
                type='number',
                id='temperature',
                args={
                    'stateTopic': state_topic,
                    'transformationPattern': 'JSONPATH:$.DHT22.Temperature',
                    'unit': '°C',
                },
            ))
            channels.append(MQTT_ThingChannel(
                type='number',
                id='humidity',
                args={
                    'stateTopic': state_topic,
                    'transformationPattern': 'JSONPATH:$.DHT22.Humidity',
                    'unit': '%',
                },
            ))

        # WiFi signal values
        channels.append(MQTT_ThingChannel(
            type='number',
            id='rssi',
            args={
                'stateTopic': state_topic,
                'transformationPattern': "JSONPATH:$.Wifi.RSSI",
            },
        ))
        channels.append(MQTT_ThingChannel(
            type='string',
            id='bssid',
            args={
                'stateTopic': state_topic,
                'transformationPattern': "JSONPATH:$.Wifi.BSSId",
            },
        ))
        # Monitoring?
        if self.has_monitoring():
            channels.append(MQTT_ThingChannel(
                type='datetime',
                id='activity',
                args={
                    'stateTopic': state_topic,
                    'transformationPattern': "JS:codegen-activity.js",
                },
            ))

        # Get Thing

        thing = MQTT_Thing(
            id=self.id,
            name=self.name,
            broker=self.get_mqtt_broker_id(),
            channels=channels,
        )

        return [thing]

    def get_items(self) -> List[Item]:
        """
            Prepare list of Items
        """

        items: List[Item] = list()

        # Generate items list for Tasmota devices
        if self.is_tasmota():
            items.extend(self.get_items_tasmota())

        # Generate items list for Zigbee devices
        if self.is_zigbee():
            items.extend(self.get_items_zigbee())

        # Common items for devices

        # WIFI items
        if self.has_tag('rssi'):
            items.append(
                MQTT_Item(
                    id=f"{self.id}_rssi",
                    name=f"{self.name} RSSI [%.0f]",
                    type='Number:Dimensionless',
                    icon='network',
                    groups=self.get_groups(type='rssi'),
                    broker=self.get_mqtt_broker_id(),
                    channel_id=f'{self.id}:rssi',
                    sitemap_type='Text',
                )
            )
        if self.has_tag('bssid'):
            items.append(
                MQTT_Item(
                    id=f"{self.id}_bssid",
                    name=f"{self.name} BSSID [%s]",
                    type='String',
                    icon='network',
                    groups=self.get_groups(type='bssid'),
                    broker=self.get_mqtt_broker_id(),
                    channel_id=f'{self.id}:bssid',
                    sitemap_type='Text',
                )
            )

        # Monitoring?
        if self.has_monitoring():
            items.append(
                MQTT_Item(
                    id=f"{self.id}_activity",
                    name=f"{self.name} activity [JS(codegen-display-activity.js):%s]",
                    type='DateTime',
                    icon='time',
                    groups=self.get_groups(type='activity'),
                    broker=self.get_mqtt_broker_id(),
                    channel_id=f'{self.id}:activity',
                    sitemap_type='Text',
                )
            )

        # Common devices

        # Device has switch (Lamp, Wall socket)
        if self.has_tag_any('lamp', 'plug'):
            item_groups = self.get_groups(type='sw')
            item_meta=self.get_meta(type='sw')
            # If we want to proxy states from groups -> drop original list
            # And create proxy item, connected to groups, to check state before update
            if self.proxy_state:
                # Clean groups list for device itself (we want to proxy events)
                item_groups = []
                # Add proxy item for group events
                items.append(
                    Generic_Item(
                        id=f"{self.id}_sw_proxy",
                        name=f"{self.name} proxy",
                        type='Switch',
                        icon=self.get_icon(default='light'),
                        groups=self.get_groups(type='sw'),
                    )
                )
                # Add rules to proxy events
                environment = jinja2.Environment(loader=jinja2.FileSystemLoader("rules/"))
                template = environment.get_template("proxy_state.rules")
                self.rules.extend(template.render(item=self).splitlines())

            items.append(
                MQTT_Item(
                    id=f"{self.id}_sw",
                    name=self.name,
                    type='Switch',
                    icon=self.get_icon(default='light'),
                    groups=item_groups,
                    meta=item_meta,
                    expire=self.get_expire(),
                    broker=self.get_mqtt_broker_id(),
                    channel_id=f'{self.id}:state',
                    sitemap_type='Switch',
                )
            )
        # Multi-gang switch
        if self.has_tag('plug_mt'):
            for channel_id, channel in self.channels.items():
                items.append(
                    MQTT_Item(
                        id=f'{channel["id"]}_sw',
                        name=channel["name"],
                        type='Switch',
                        icon=self.get_icon(default='light'),
                        groups=self.get_channel_groups(
                            channel=channel_id, type='sw'),
                        expire=self.get_channel_expire(channel=channel_id),
                        broker=self.get_mqtt_broker_id(),
                        channel_id=f'{self.id}:state_{channel_id}',
                        sitemap_type='Switch',
                    )
                )
        # Single-gang curtains module
        if self.has_tag('blinds'):
            items.append(
                MQTT_Item(
                    id=f'{self.id}_cmd',
                    name=f'{self.name} [%s]',
                    type='String',
                    icon=self.get_icon(default='blinds'),
                    groups=self.get_groups(type='cmd'),
                    broker=self.get_mqtt_broker_id(),
                    channel_id=f'{self.id}:state',
                    sitemap_type='Switch',
                )
            )
            items.append(
                MQTT_Item(
                    id=f'{self.id}_mov',
                    name=f'{self.name} movement',
                    type='String',
                    icon=self.get_icon(default='blinds'),
                    broker=self.get_mqtt_broker_id(),
                    channel_id=f'{self.id}:moving',
                    sitemap_type='Text',
                )
            )
            items.append(
                MQTT_Item(
                    id=f'{self.id}_pos',
                    name=f'{self.name} [%d %%]',
                    type='Dimmer',
                    icon=self.get_icon(default='blinds'),
                    groups=self.get_groups(type='pos'),
                    broker=self.get_mqtt_broker_id(),
                    channel_id=f'{self.id}:position',
                    sitemap_type='Slider',
                )
            )
            items.append(
                MQTT_Item(
                    id=f'{self.id}_cal',
                    name=f'{self.name} cal [%s]',
                    type='Switch',
                    icon=self.get_icon(default='light'),
                    groups=self.get_groups(type='cal'),
                    broker=self.get_mqtt_broker_id(),
                    channel_id=f'{self.id}:calibration',
                    sitemap_type='Switch',
                )
            )
        # Multi-gang curtains module
        if self.has_tag('blinds_mt'):
            for channel_id, channel in self.channels.items():
                items.append(
                    MQTT_Item(
                        id=f'{channel["id"]}_cmd',
                        name=f'{channel["name"]} [%s]',
                        type='String',
                        icon=self.get_icon(default='blinds'),
                        groups=self.get_channel_groups(
                            channel=channel_id, type='cmd'),
                        broker=self.get_mqtt_broker_id(),
                        channel_id=f'{self.id}:state_{channel_id}',
                        sitemap_type='Switch',
                    )
                )
                items.append(
                    MQTT_Item(
                        id=f'{channel["id"]}_mov',
                        name=f'{channel["name"]} movement',
                        type='String',
                        icon=self.get_icon(default='blinds'),
                        broker=self.get_mqtt_broker_id(),
                        channel_id=f'{self.id}:moving_{channel_id}',
                        sitemap_type='Text',
                    )
                )
                items.append(
                    MQTT_Item(
                        id=f'{channel["id"]}_pos',
                        name=f'{channel["name"]} [%d %%]',
                        type='Dimmer',
                        icon=self.get_icon(default='blinds'),
                        groups=self.get_channel_groups(
                            channel=channel_id, type='pos'),
                        broker=self.get_mqtt_broker_id(),
                        channel_id=f'{self.id}:position_{channel_id}',
                        sitemap_type='Slider',
                    )
                )
                items.append(
                    MQTT_Item(
                        id=f'{channel["id"]}_cal',
                        name=f'{channel["name"]} cal [%s]',
                        type='Switch',
                        icon=self.get_icon(default='light'),
                        groups=self.get_channel_groups(
                            channel=channel_id, type='cal'),
                        broker=self.get_mqtt_broker_id(),
                        channel_id=f'{self.id}:calibration_{channel_id}',
                        sitemap_type='Switch',
                    )
                )

        for metric in DEVICE_SIMPLE_CHANNELS:
            if self.has_tag(metric['id']):
                if 'icon' not in metric:
                    metric['icon'] = metric['id']
                # print(f"Simple cahhenl for {self.id}: {metric['id']}, total items: {len(items)}")
                items.append(
                    MQTT_Item(
                        id=f'{self.id}_{metric["id"]}',
                        name=f'{self.name} {self.labels.get(metric["id"], metric["title"])}',
                        type=metric["type"],
                        icon=self.get_icon(default=metric["icon"]),
                        groups=self.get_groups(type=metric["id"]),
                        broker=self.get_mqtt_broker_id(),
                        channel_id=f'{self.id}:{metric["id"]}',
                        sitemap_type='Text',
                    )
                )

        return items

    def get_items_tasmota(self) -> List[Item]:
        """
            Things for Tasmota.
            It has MQTT driven items, generate thing from this device
        """

        items = list()

        for channel in self.type['tasmota_channels']:
            # Check device channels - has defined config in end-device?
            channel_id = channel['id'].lower()
            channel_cfg = None
            for ch in self.channels:
                if ch.lower() == channel_id:
                    channel_cfg = self.channels[ch]
            if channel_cfg:
                channel_name = channel_cfg['name']
                channel_type = 'Switch'
                channel_sitemap_type = 'Switch'
                channel_group_type = 'sw'
                channel_mode = channel.get('mode', None)
                channel_icon = channel.get('icon', 'light')
                if channel_mode == 'dimmer':
                    channel_type = 'Dimmer'
                    channel_sitemap_type = 'Slider'
                    channel_group_type = 'dim'
                if channel_mode == 'ct':
                    channel_type = 'Dimmer'
                    channel_sitemap_type = 'Slider'
                    channel_group_type = 'ct'
                if channel_mode == 'color':
                    channel_type = 'Color'
                    channel_sitemap_type = 'Colorpicker'
                    channel_group_type = 'color'
                if channel_mode == 'temperature':
                    channel_name += ' [%d %unit%]'
                    channel_type = 'Number:Temperature'
                    channel_sitemap_type = 'Text'
                    channel_group_type = None
                if channel_mode == 'progress':
                    channel_name += ' [%d %%]'
                    channel_type = 'Number:Dimensionless'
                    channel_sitemap_type = 'Text'
                    channel_group_type = None
                items.append(
                    MQTT_Item(
                        id=f"{channel_cfg['id']}",
                        name=channel_name,
                        type=channel_type,
                        icon=self.get_icon(default=channel_icon),
                        groups=self.get_channel_groups(channel=channel['id'], type=channel_group_type),
                        expire=self.get_channel_expire(channel=channel['id']),
                        broker=self.get_mqtt_broker_id(),
                        channel_id=f'{self.id}:{channel_id}',
                        sitemap_type=channel_sitemap_type,
                    )
                )

        # Tasmota sensors
        if 'tasmota_sensors' in self.type:
            for channel in self.type['tasmota_sensors']:
                channel_id = channel['id'].lower()
                channel_group_type = channel['id'].lower()
                # Find channel in simple-channels
                channel_simple = next((x for x in DEVICE_SIMPLE_CHANNELS if x['id'] == channel_id), None)
                if not channel_simple:
                    continue
                channel_icon = channel_id
                if 'icon' in channel_simple:
                    channel_icon = channel_simple['icon']

                items.append(
                    MQTT_Item(
                        id=f"{self.id}_{channel_id}",
                        name=f'{self.name} {channel_simple['title']}',
                        type=channel_simple['type'],
                        icon=self.get_icon(default=channel_icon),
                        groups=self.get_channel_groups(channel=channel_id, type=channel_group_type),
                        broker=self.get_mqtt_broker_id(),
                        channel_id=f'{self.id}:{channel_id}',
                        sitemap_type='Text',
                    )
                )

        return items

    def get_items_zigbee(self) -> List[Item]:
        """
            Things for Zigbee.
            It has MQTT driven items, generate thing from this device
        """

        items = list()

        # All zigbee lamps have dimmer
        if self.has_tag('lamp'):
            # Normal (with transition)
            items.append(
                MQTT_Item(
                    id=f"{self.id}_dim",
                    name=f'{self.name} DIM [%d %%]',
                    type='Dimmer',
                    icon=self.get_icon(default='light'),
                    groups=self.get_groups(type='dim'),
                    meta=self.get_meta(type='dim'),
                    broker=self.get_mqtt_broker_id(),
                    channel_id=f'{self.id}:dim',
                    sitemap_type='Slider',
                )
            )
            # Fast control (for dimmers)
            items.append(
                MQTT_Item(
                    id=f"{self.id}_dim_fast",
                    name=f'{self.name} DIM-F [%d %%]',
                    type='Dimmer',
                    groups=self.get_groups(type='dim_fast'),
                    broker=self.get_mqtt_broker_id(),
                    channel_id=f'{self.id}:dim_fast',
                )
            )

        # Some zigbee lamps have ct
        if self.has_tag('ct'):
            items.append(
                MQTT_Item(
                    id=f"{self.id}_ct",
                    name=f'{self.name} CT [JS(codegen-mired.js): %s]',
                    type='Dimmer',
                    icon=self.get_icon(default='light'),
                    groups=self.get_groups(type='ct'),
                    meta=self.get_meta(type='ct'),
                    broker=self.get_mqtt_broker_id(),
                    channel_id=f'{self.id}:ct',
                    sitemap_type='Slider',
                )
            )
            if self.ct_auto:
                environment = jinja2.Environment(loader=jinja2.FileSystemLoader("rules/"))
                template = environment.get_template("ct_rule_header.rules")
                self.rules_header.extend(template.render(item=self).splitlines())
                template = environment.get_template("ct_rule.rules")
                self.rules.extend(template.render(item=self).splitlines())

        # Some zigbee lamps have color
        if self.has_tag('color'):
            items.append(
                MQTT_Item(
                    id=f"{self.id}_color",
                    name=f'{self.name} Color',
                    type='Color',
                    icon='colorwheel',
                    groups=self.get_groups(type='color'),
                    meta=self.get_meta(type='color'),
                    broker=self.get_mqtt_broker_id(),
                    channel_id=f'{self.id}:color',
                    sitemap_type='Colorpicker',
                )
            )
            items.append(
                MQTT_Item(
                    id=f"{self.id}_color_mode",
                    name=f'{self.name} Color mode',
                    type='String',
                    icon='colorwheel',
                    groups=self.get_groups(type='color_mode'),
                    meta=self.get_meta(type='color_mode'),
                    broker=self.get_mqtt_broker_id(),
                    channel_id=f'{self.id}:color_mode',
                    sitemap_type='Text',
                )
            )

        if self.has_tag('remote'):
            # Simulate brightness?
            if self.is_simulated_brightness():
                items.append(
                    MQTT_Item(
                        id=f"{self.id}_dim",
                        name=f'{self.name} DIM [%d %%]',
                        type='Dimmer',
                        icon=self.get_icon(default='light'),
                        groups=self.get_groups(type='dim'),
                        meta=self.get_meta(type='dim'),
                        broker=self.get_mqtt_broker_id(),
                        channel_id=f'{self.id}:dim',
                        sitemap_type='Text',
                    )
                )

        if self.has_tag('thermostat'):
            items.append(
                MQTT_Item(
                    id=f"{self.id}_thermostat",
                    name=f'{self.name} SET [%.0f %unit%]',
                    type='Number:Temperature',
                    icon='heatingt',
                    groups=self.get_groups(type='thermostat'),
                    broker=self.get_mqtt_broker_id(),
                    channel_id=f'{self.id}:thermostat',
                    sitemap_type='Setpoint',
                )
            )
            items.append(
                MQTT_Item(
                    id=f"{self.id}_thermostat_mode",
                    name=f'{self.name} MODE [%s]',
                    type='String',
                    icon='heatingt',
                    groups=self.get_groups(type='thermostat_mode'),
                    broker=self.get_mqtt_broker_id(),
                    channel_id=f'{self.id}:thermostat_mode',
                    sitemap_type='Text',
                )
            )
            items.append(
                MQTT_Item(
                    id=f"{self.id}_thermostat_preset",
                    name=f'{self.name} PRESET [%s]',
                    type='String',
                    icon='heatingt',
                    groups=self.get_groups(type='thermostat_preset'),
                    broker=self.get_mqtt_broker_id(),
                    channel_id=f'{self.id}:thermostat_preset',
                    sitemap_type='Text',
                )
            )
            items.append(
                MQTT_Item(
                    id=f"{self.id}_thermostat_enable",
                    name=f'{self.name} ENABLE [%s]',
                    type='Switch',
                    icon='heatingt',
                    groups=self.get_groups(type='thermostat_enable'),
                    broker=self.get_mqtt_broker_id(),
                    channel_id=f'{self.id}:thermostat_enable',
                    sitemap_type='Switch',
                )
            )
            items.append(
                MQTT_Item(
                    id=f"{self.id}_local_temperature_calibration",
                    name=f'{self.name} CAL [%.0f %unit%]',
                    type='Number:Temperature',
                    icon='heatingt',
                    groups=self.get_groups(type='local_temperature_calibration'),
                    broker=self.get_mqtt_broker_id(),
                    channel_id=f'{self.id}:local_temperature_calibration',
                    sitemap_type='Setpoint',
                )
            )

        # Battery control
        if self.has_tag_any('battery', 'battery_low', 'battery_voltage'):
            items.append(
                MQTT_Item(
                    id=f"{self.id}_lowbatt",
                    name=f'{self.name} BAT [MAP(codegen-lowbat.map):%s]',
                    type='Switch',
                    icon='lowbattery',
                    groups=self.get_groups(type='lowbattery'),
                    broker=self.get_mqtt_broker_id(),
                    channel_id=f'{self.id}:battery_low',
                    sitemap_type='Text',
                )
            )

        # Common Zigbee channels
        items.append(
            MQTT_Item(
                id=f"{self.id}_ota",
                name=f'{self.name} OTA [%s]',
                type='Switch',
                icon='fire',
                groups=self.get_groups(type='ota'),
                broker=self.get_mqtt_broker_id(),
                channel_id=f'{self.id}:ota',
                sitemap_type='Text',
            )
        )
        items.append(
            MQTT_Item(
                id=f"{self.id}_link",
                name=f'{self.name} LINK [%d]',
                type='Number:Dimensionless',
                icon='linkz',
                groups=self.get_groups(type='link'),
                broker=self.get_mqtt_broker_id(),
                channel_id=f'{self.id}:link',
                sitemap_type='Text',
            )
        )

        return items

    def has_y2m(self):
        if self.y2m:
            return True
        # Multi-channel device?
        if self.channels:
            for _, channel in self.channels.items():
                if channel.get('y2m', {}):
                    return True
        return False

    def get_y2m_js(self, id=None, name=None, room=None, device_type=None, device_sub_type=None, device_options={}):
        if not device_type and self.has_tag('lamp'):
            device_type = 'Light'
            if self.has_tag('ct'):
                device_sub_type = 'LIGHT.CT'
            if self.has_tag('color'):
                device_sub_type = 'LIGHT.RGB'
            if self.proxy_state:
                device_options.append('proxy: true')
        if not device_type and self.has_tag('plug'):
            device_type = 'Light'
            device_sub_type = 'LIGHT.SW'
            device_options.append('type: \'devices.types.switch\'')
        # Climate sensors:
        if not device_type and (
                self.has_tag_any(
                    'co2', 'pressure', 'temperature', 'humidity')
                or
                self.has_tasmota_sensor_any(
                    'co2', 'pressure', 'temperature', 'humidity')
            ):
            device_type = 'SensorClimate'
            if self.has_tag('co2') or self.has_tasmota_sensor('co2'):
                device_options.append('co2: true')
            if self.has_tag('pressure') or self.has_tasmota_sensor('pressure'):
                device_options.append('pressure: true')
        # Door/window sensors
        if not device_type and self.has_tag('contact'):
            device_type = 'SensorWindow'

        if device_options:
            device_options = '    ' + ',\n    '.join(device_options) + ',\n'
        else:
            device_options = ''

        if device_type == 'Light':
            return f"""Light({device_sub_type}, {{
    id: '{id}',
    name: '{name}',
    room: ROOMS.{room},
{device_options}}}),""".split('\n')

        if device_type in ['Thermostat', 'Shutter', 'SensorClimate', 'SensorWindow']:
            return f"""{device_type}({{
    id: '{id}',
    name: '{name}',
    room: ROOMS.{room},
{device_options}}}),""".split('\n')

        return []

    def get_y2m_config(self):
        if self.channels and ('tasmota_sensors' not in self.type):
            ret = []
            for _, channel in self.channels.items():
                y2m = channel.get('y2m', {})
                if not y2m: continue
                device_id = y2m.get('id', channel['id'])
                device_name = y2m.get('name', None)
                device_room = y2m.get('room', None)
                device_type = y2m.get('type', 'Light')
                device_sub_type = y2m.get('subtype', 'LIGHT.SW')
                device_options = []
                # FIXME: Tasmota has direct device name, no "_sw" suffix
                if self.has_tag_any('tasmota') and not self.has_tag_any('color'):
                    device_options.append('sw: \'\'')

                ret.extend(self.get_y2m_js(
                    device_id,
                    name=device_name,
                    room=device_room,
                    device_type=device_type,
                    device_sub_type=device_sub_type,
                    device_options=device_options,
                ))
            return ret

        device_name = self.y2m.get('name', None)
        device_room = self.y2m.get('room', None)
        device_type = self.y2m.get('type', None)
        device_sub_type = self.y2m.get('subtype', 'LIGHT.DIM')
        device_options = []

        return self.get_y2m_js(
            self.id,
            name=device_name,
            room=device_room,
            device_type=device_type,
            device_sub_type=device_sub_type,
            device_options=device_options,
        )
