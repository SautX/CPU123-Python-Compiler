
"""CPU123 Analog Control Unit.

Provides simulated ADC and DAC channels, voltage conversion,
channel configuration, threshold monitoring and analog state management.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Any


class AnalogError(RuntimeError):
    """Base exception for analog subsystem errors."""


class AnalogChannelError(AnalogError):
    """Raised for invalid analog channel operations."""


class AnalogConfigurationError(AnalogError):
    """Raised for invalid analog channel configuration."""


class AnalogMode(str, Enum):
    INPUT = "INPUT"
    OUTPUT = "OUTPUT"
    BIDIRECTIONAL = "BIDIRECTIONAL"


@dataclass
class AnalogChannel:
    """State and configuration of one analog channel."""

    channel_id: int

    mode: AnalogMode = AnalogMode.BIDIRECTIONAL

    voltage_min: float = 0.0
    voltage_max: float = 5.0

    adc_bits: int = 12
    dac_bits: int = 12

    input_voltage: float = 0.0
    output_voltage: float = 0.0

    last_adc_code: int = 0
    last_dac_code: int = 0

    threshold_voltage: float | None = None

    input_overrange: bool = False
    output_overrange: bool = False

    samples_read: int = 0
    samples_written: int = 0

    @property
    def adc_max_code(self) -> int:
        return (1 << self.adc_bits) - 1

    @property
    def dac_max_code(self) -> int:
        return (1 << self.dac_bits) - 1

    @property
    def voltage_span(self) -> float:
        return self.voltage_max - self.voltage_min


class AnalogControl:
    """CPU123 analog hardware control and simulation unit.

    Each channel supports:
        ADC:
            Analog voltage -> digital integer code.

        DAC:
            Digital integer code -> analog voltage.

        Threshold:
            Compare the current analog input voltage with a threshold.

    The default configuration creates eight bidirectional channels,
    each using a 0-5V range and 12-bit ADC/DAC resolution.
    """

    DEFAULT_CHANNELS = 8
    DEFAULT_VOLTAGE_MIN = 0.0
    DEFAULT_VOLTAGE_MAX = 5.0
    DEFAULT_ADC_BITS = 12
    DEFAULT_DAC_BITS = 12

    def __init__(
        self,
        channel_count: int = DEFAULT_CHANNELS,
        voltage_min: float = DEFAULT_VOLTAGE_MIN,
        voltage_max: float = DEFAULT_VOLTAGE_MAX,
        adc_bits: int = DEFAULT_ADC_BITS,
        dac_bits: int = DEFAULT_DAC_BITS,
    ) -> None:

        if not 1 <= int(channel_count) <= 4096:
            raise ValueError(
                "Channel count must be between 1 and 4096"
            )

        self.channel_count = int(channel_count)

        self.default_voltage_min = float(voltage_min)
        self.default_voltage_max = float(voltage_max)

        self.default_adc_bits = int(adc_bits)
        self.default_dac_bits = int(dac_bits)

        self._validate_voltage_range(
            self.default_voltage_min,
            self.default_voltage_max
        )

        self._validate_resolution(
            self.default_adc_bits,
            "ADC"
        )

        self._validate_resolution(
            self.default_dac_bits,
            "DAC"
        )

        self.channels: dict[int, AnalogChannel] = {}

        self.total_adc_reads = 0
        self.total_dac_writes = 0
        self.total_comparisons = 0

        self._initialize_channels()

    # ---------------------------------------------------------
    # Validation
    # ---------------------------------------------------------

    @staticmethod
    def _validate_resolution(
        bits: int,
        device: str
    ) -> None:

        if not 1 <= int(bits) <= 32:
            raise AnalogConfigurationError(
                f"{device} resolution must be between 1 and 32 bits"
            )

    @staticmethod
    def _validate_voltage_range(
        minimum: float,
        maximum: float
    ) -> None:

        if not math.isfinite(minimum):
            raise AnalogConfigurationError(
                "Minimum voltage must be finite"
            )

        if not math.isfinite(maximum):
            raise AnalogConfigurationError(
                "Maximum voltage must be finite"
            )

        if maximum <= minimum:
            raise AnalogConfigurationError(
                "Maximum voltage must be greater than minimum voltage"
            )

    @staticmethod
    def _validate_finite(value: float, name: str) -> float:
        value = float(value)

        if not math.isfinite(value):
            raise AnalogError(
                f"{name} must be a finite number"
            )

        return value

    @staticmethod
    def _normalize_mode(
        mode: AnalogMode | str
    ) -> AnalogMode:

        if isinstance(mode, AnalogMode):
            return mode

        try:
            return AnalogMode(str(mode).upper())
        except ValueError as exc:
            raise AnalogConfigurationError(
                f"Invalid analog mode: {mode}"
            ) from exc

    def _initialize_channels(self) -> None:

        for channel_id in range(self.channel_count):
            self.channels[channel_id] = AnalogChannel(
                channel_id=channel_id,
                mode=AnalogMode.BIDIRECTIONAL,
                voltage_min=self.default_voltage_min,
                voltage_max=self.default_voltage_max,
                adc_bits=self.default_adc_bits,
                dac_bits=self.default_dac_bits,
            )

    def _get_channel(
        self,
        channel_id: int
    ) -> AnalogChannel:

        channel_id = int(channel_id)

        if channel_id not in self.channels:
            raise AnalogChannelError(
                f"Invalid analog channel: {channel_id}"
            )

        return self.channels[channel_id]

    @staticmethod
    def _require_input(
        channel: AnalogChannel
    ) -> None:

        if channel.mode not in {
            AnalogMode.INPUT,
            AnalogMode.BIDIRECTIONAL,
        }:
            raise AnalogChannelError(
                f"Channel {channel.channel_id} is not configured for input"
            )

    @staticmethod
    def _require_output(
        channel: AnalogChannel
    ) -> None:

        if channel.mode not in {
            AnalogMode.OUTPUT,
            AnalogMode.BIDIRECTIONAL,
        }:
            raise AnalogChannelError(
                f"Channel {channel.channel_id} is not configured for output"
            )

    # ---------------------------------------------------------
    # Channel configuration
    # ---------------------------------------------------------

    def configure_channel(
        self,
        channel_id: int,
        mode: AnalogMode | str | None = None,
        voltage_min: float | None = None,
        voltage_max: float | None = None,
        adc_bits: int | None = None,
        dac_bits: int | None = None,
    ) -> AnalogChannel:

        channel = self._get_channel(channel_id)

        new_min = (
            channel.voltage_min
            if voltage_min is None
            else self._validate_finite(
                voltage_min,
                "Minimum voltage"
            )
        )

        new_max = (
            channel.voltage_max
            if voltage_max is None
            else self._validate_finite(
                voltage_max,
                "Maximum voltage"
            )
        )

        self._validate_voltage_range(
            new_min,
            new_max
        )

        new_adc_bits = (
            channel.adc_bits
            if adc_bits is None
            else int(adc_bits)
        )

        new_dac_bits = (
            channel.dac_bits
            if dac_bits is None
            else int(dac_bits)
        )

        self._validate_resolution(
            new_adc_bits,
            "ADC"
        )

        self._validate_resolution(
            new_dac_bits,
            "DAC"
        )

        if mode is not None:
            channel.mode = self._normalize_mode(mode)

        channel.voltage_min = new_min
        channel.voltage_max = new_max

        channel.adc_bits = new_adc_bits
        channel.dac_bits = new_dac_bits

        channel.input_voltage = self._clamp_voltage(
            channel,
            channel.input_voltage
        )

        channel.output_voltage = self._clamp_voltage(
            channel,
            channel.output_voltage
        )

        channel.last_adc_code = self.voltage_to_adc_code(
            channel,
            channel.input_voltage
        )

        channel.last_dac_code = self.voltage_to_dac_code(
            channel,
            channel.output_voltage
        )

        return channel

    def set_mode(
        self,
        channel_id: int,
        mode: AnalogMode | str
    ) -> AnalogChannel:

        return self.configure_channel(
            channel_id,
            mode=mode
        )

    # ---------------------------------------------------------
    # Voltage operations
    # ---------------------------------------------------------

    @staticmethod
    def _clamp_voltage(
        channel: AnalogChannel,
        voltage: float
    ) -> float:

        return max(
            channel.voltage_min,
            min(channel.voltage_max, voltage)
        )

    @staticmethod
    def _voltage_to_code(
        voltage: float,
        channel: AnalogChannel,
        bits: int
    ) -> int:

        max_code = (1 << bits) - 1

        clamped = max(
            channel.voltage_min,
            min(channel.voltage_max, voltage)
        )

        normalized = (
            (clamped - channel.voltage_min)
            / channel.voltage_span
        )

        return int(
            math.floor(normalized * max_code + 0.5)
        )

    @staticmethod
    def _code_to_voltage(
        code: int,
        channel: AnalogChannel,
        bits: int
    ) -> float:

        maximum = (1 << bits) - 1

        if not 0 <= code <= maximum:
            raise AnalogError(
                f"Digital code {code} exceeds {bits}-bit range"
            )

        normalized = code / maximum

        return (
            channel.voltage_min
            + normalized * channel.voltage_span
        )

    def voltage_to_adc_code(
        self,
        channel: AnalogChannel | int,
        voltage: float
    ) -> int:

        if not isinstance(channel, AnalogChannel):
            channel = self._get_channel(channel)

        voltage = self._validate_finite(
            voltage,
            "Input voltage"
        )

        return self._voltage_to_code(
            voltage,
            channel,
            channel.adc_bits
        )

    def adc_code_to_voltage(
        self,
        channel: AnalogChannel | int,
        code: int
    ) -> float:

        if not isinstance(channel, AnalogChannel):
            channel = self._get_channel(channel)

        return self._code_to_voltage(
            int(code),
            channel,
            channel.adc_bits
        )

    def voltage_to_dac_code(
        self,
        channel: AnalogChannel | int,
        voltage: float
    ) -> int:

        if not isinstance(channel, AnalogChannel):
            channel = self._get_channel(channel)

        voltage = self._validate_finite(
            voltage,
            "Output voltage"
        )

        return self._voltage_to_code(
            voltage,
            channel,
            channel.dac_bits
        )

    def dac_code_to_voltage(
        self,
        channel: AnalogChannel | int,
        code: int
    ) -> float:

        if not isinstance(channel, AnalogChannel):
            channel = self._get_channel(channel)

        return self._code_to_voltage(
            int(code),
            channel,
            channel.dac_bits
        )

    # ---------------------------------------------------------
    # Analog input / ADC
    # ---------------------------------------------------------

    def set_input_voltage(
        self,
        channel_id: int,
        voltage: float
    ) -> float:

        channel = self._get_channel(channel_id)

        self._require_input(channel)

        voltage = self._validate_finite(
            voltage,
            "Input voltage"
        )

        channel.input_overrange = not (
            channel.voltage_min <= voltage <= channel.voltage_max
        )

        channel.input_voltage = self._clamp_voltage(
            channel,
            voltage
        )

        return channel.input_voltage

    def read_adc(
        self,
        channel_id: int
    ) -> int:

        channel = self._get_channel(channel_id)

        self._require_input(channel)

        code = self.voltage_to_adc_code(
            channel,
            channel.input_voltage
        )

        channel.last_adc_code = code
        channel.samples_read += 1

        self.total_adc_reads += 1

        return code

    def read_adc_voltage(
        self,
        channel_id: int
    ) -> float:

        code = self.read_adc(channel_id)

        return self.adc_code_to_voltage(
            channel_id,
            code
        )

    def get_input_voltage(
        self,
        channel_id: int
    ) -> float:

        channel = self._get_channel(channel_id)

        self._require_input(channel)

        return channel.input_voltage

    # ---------------------------------------------------------
    # Analog output / DAC
    # ---------------------------------------------------------

    def write_dac(
        self,
        channel_id: int,
        value: int | float,
        as_voltage: bool = False,
    ) -> int:

        channel = self._get_channel(channel_id)

        self._require_output(channel)

        if as_voltage:
            voltage = self._validate_finite(
                value,
                "Output voltage"
            )

            channel.output_overrange = not (
                channel.voltage_min <= voltage <= channel.voltage_max
            )

            code = self.voltage_to_dac_code(
                channel,
                voltage
            )

        else:
            raw_code = self._validate_finite(
                value,
                "DAC code"
            )

            if not raw_code.is_integer():
                raise AnalogError(
                    "DAC code must be an integer"
                )

            code = int(raw_code)

            maximum = channel.dac_max_code

            channel.output_overrange = not (
                0 <= code <= maximum
            )

            code = max(
                0,
                min(maximum, code)
            )

        channel.last_dac_code = code

        channel.output_voltage = self.dac_code_to_voltage(
            channel,
            code
        )

        channel.samples_written += 1

        self.total_dac_writes += 1

        return code

    def write_dac_voltage(
        self,
        channel_id: int,
        voltage: float
    ) -> int:
        """Write voltage and return the DAC digital code."""

        return self.write_dac(
            channel_id,
            voltage,
            as_voltage=True
        )

    def read_dac(
        self,
        channel_id: int
    ) -> int:

        channel = self._get_channel(channel_id)

        self._require_output(channel)

        return channel.last_dac_code

    def read_dac_voltage(
        self,
        channel_id: int
    ) -> float:

        channel = self._get_channel(channel_id)

        self._require_output(channel)

        return channel.output_voltage

    # ---------------------------------------------------------
    # Threshold detection
    # ---------------------------------------------------------

    def set_threshold(
        self,
        channel_id: int,
        threshold_voltage: float | None
    ) -> None:

        channel = self._get_channel(channel_id)

        if threshold_voltage is None:
            channel.threshold_voltage = None
            return

        threshold = self._validate_finite(
            threshold_voltage,
            "Threshold voltage"
        )

        if not (
            channel.voltage_min
            <= threshold
            <= channel.voltage_max
        ):
            raise AnalogConfigurationError(
                "Threshold must be inside the channel voltage range"
            )

        channel.threshold_voltage = threshold

    def compare_threshold(
        self,
        channel_id: int,
        operator: str = ">="
    ) -> bool:

        channel = self._get_channel(channel_id)

        self._require_input(channel)

        if channel.threshold_voltage is None:
            raise AnalogConfigurationError(
                f"No threshold configured for channel {channel_id}"
            )

        input_voltage = self.read_adc_voltage(channel_id)

        threshold = channel.threshold_voltage

        operators = {
            ">": lambda x, y: x > y,
            ">=": lambda x, y: x >= y,
            "<": lambda x, y: x < y,
            "<=": lambda x, y: x <= y,
            "==": lambda x, y: math.isclose(
                x, y, rel_tol=0.0, abs_tol=1e-12
            ),
            "!=": lambda x, y: not math.isclose(
                x, y, rel_tol=0.0, abs_tol=1e-12
            ),
        }

        if operator not in operators:
            raise ValueError(
                f"Unsupported comparison operator: {operator}"
            )

        self.total_comparisons += 1

        return bool(
            operators[operator](
                input_voltage,
                threshold
            )
        )

    # ---------------------------------------------------------
    # State management
    # ---------------------------------------------------------

    def get_channel(
        self,
        channel_id: int
    ) -> AnalogChannel:

        return self._get_channel(channel_id)

    def channel_status(
        self,
        channel_id: int
    ) -> dict[str, Any]:

        channel = self._get_channel(channel_id)

        return {
            "channel_id": channel.channel_id,
            "mode": channel.mode.value,
            "voltage_min": channel.voltage_min,
            "voltage_max": channel.voltage_max,
            "adc_bits": channel.adc_bits,
            "dac_bits": channel.dac_bits,
            "input_voltage": channel.input_voltage,
            "output_voltage": channel.output_voltage,
            "last_adc_code": channel.last_adc_code,
            "last_dac_code": channel.last_dac_code,
            "threshold_voltage": channel.threshold_voltage,
            "input_overrange": channel.input_overrange,
            "output_overrange": channel.output_overrange,
            "samples_read": channel.samples_read,
            "samples_written": channel.samples_written,
        }

    def get_statistics(self) -> dict[str, int]:
        return {
            "total_adc_reads": self.total_adc_reads,
            "total_dac_writes": self.total_dac_writes,
            "total_comparisons": self.total_comparisons,
            "channel_count": self.channel_count,
        }

    def reset_statistics(self) -> None:
        self.total_adc_reads = 0
        self.total_dac_writes = 0
        self.total_comparisons = 0

        for channel in self.channels.values():
            channel.samples_read = 0
            channel.samples_written = 0

    def reset(self) -> None:

        for channel in self.channels.values():
            channel.input_voltage = 0.0
            channel.output_voltage = 0.0
            channel.last_adc_code = 0
            channel.last_dac_code = 0
            channel.input_overrange = False
            channel.output_overrange = False
            channel.threshold_voltage = None
            channel.samples_read = 0
            channel.samples_written = 0

        self.reset_statistics()


CPU123AnalogControl = AnalogControl
