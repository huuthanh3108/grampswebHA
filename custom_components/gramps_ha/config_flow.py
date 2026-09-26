"""Config flow for Gramps Web integration."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
import homeassistant.helpers.config_validation as cv

from .const import (
    DOMAIN,
    CONF_URL,
    CONF_USERNAME,
    CONF_PASSWORD,
    CONF_NUM_BIRTHDAYS,
    DEFAULT_NUM_BIRTHDAYS,
    CONF_NUM_DEATHDAYS,
    DEFAULT_NUM_DEATHDAYS,
    CONF_NUM_ANNIVERSARIES,
    DEFAULT_NUM_ANNIVERSARIES,
    CONF_SHOW_DEATHDAYS,
    CONF_SHOW_ANNIVERSARIES,
    DEFAULT_SHOW_DEATHDAYS,
    DEFAULT_SHOW_ANNIVERSARIES,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    CONF_LANGUAGE,
    DEFAULT_LANGUAGE,
    MAX_SENSOR_COUNT,
)

_LOGGER = logging.getLogger(__name__)

LANGUAGE_OPTIONS = {"vi": "Tiếng Việt", "en": "English"}

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_URL): cv.string,
        vol.Optional(CONF_USERNAME): cv.string,
        vol.Optional(CONF_PASSWORD): cv.string,
        vol.Optional(CONF_LANGUAGE, default=DEFAULT_LANGUAGE): vol.In(LANGUAGE_OPTIONS),
        vol.Optional(CONF_NUM_BIRTHDAYS, default=DEFAULT_NUM_BIRTHDAYS): vol.All(
            cv.positive_int, vol.Range(min=1, max=MAX_SENSOR_COUNT)
        ),
        vol.Optional(CONF_NUM_DEATHDAYS, default=DEFAULT_NUM_DEATHDAYS): vol.All(
            cv.positive_int, vol.Range(min=1, max=MAX_SENSOR_COUNT)
        ),
        vol.Optional(CONF_NUM_ANNIVERSARIES, default=DEFAULT_NUM_ANNIVERSARIES): vol.All(
            cv.positive_int, vol.Range(min=1, max=MAX_SENSOR_COUNT)
        ),
        vol.Optional(CONF_SHOW_DEATHDAYS, default=DEFAULT_SHOW_DEATHDAYS): cv.boolean,
        vol.Optional(CONF_SHOW_ANNIVERSARIES, default=DEFAULT_SHOW_ANNIVERSARIES): cv.boolean,
        vol.Optional(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): cv.positive_int,
    }
)


def _options_schema(current: dict[str, Any]) -> vol.Schema:
    """Schema cho Options Flow, giữ giá trị hiện tại làm mặc định."""
    return vol.Schema(
        {
            vol.Optional(
                CONF_LANGUAGE,
                default=current.get(CONF_LANGUAGE, DEFAULT_LANGUAGE),
            ): vol.In(LANGUAGE_OPTIONS),
            vol.Optional(
                CONF_NUM_BIRTHDAYS,
                default=current.get(CONF_NUM_BIRTHDAYS, DEFAULT_NUM_BIRTHDAYS),
            ): vol.All(cv.positive_int, vol.Range(min=1, max=MAX_SENSOR_COUNT)),
            vol.Optional(
                CONF_NUM_DEATHDAYS,
                default=current.get(CONF_NUM_DEATHDAYS, DEFAULT_NUM_DEATHDAYS),
            ): vol.All(cv.positive_int, vol.Range(min=1, max=MAX_SENSOR_COUNT)),
            vol.Optional(
                CONF_NUM_ANNIVERSARIES,
                default=current.get(CONF_NUM_ANNIVERSARIES, DEFAULT_NUM_ANNIVERSARIES),
            ): vol.All(cv.positive_int, vol.Range(min=1, max=MAX_SENSOR_COUNT)),
            vol.Optional(
                CONF_SHOW_DEATHDAYS,
                default=current.get(CONF_SHOW_DEATHDAYS, DEFAULT_SHOW_DEATHDAYS),
            ): cv.boolean,
            vol.Optional(
                CONF_SHOW_ANNIVERSARIES,
                default=current.get(CONF_SHOW_ANNIVERSARIES, DEFAULT_SHOW_ANNIVERSARIES),
            ): cv.boolean,
            vol.Optional(
                CONF_SCAN_INTERVAL,
                default=current.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
            ): cv.positive_int,
        }
    )


class GrampsHAConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Gramps HA."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        if user_input is not None:
            errors = {}

            url = user_input.get(CONF_URL, "").strip()
            if not url:
                errors[CONF_URL] = "required"
            elif not url.startswith(("http://", "https://")):
                errors[CONF_URL] = "invalid_url"

            if not errors:
                return self.async_create_entry(
                    title="Gramps HA",
                    data=user_input
                )

            return self.async_show_form(
                step_id="user",
                data_schema=STEP_USER_DATA_SCHEMA,
                errors=errors,
            )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> "OptionsFlowHandler":
        """Cho phép chỉnh cấu hình sau khi đã thêm integration."""
        return OptionsFlowHandler()


class OptionsFlowHandler(config_entries.OptionsFlow):
    """Options flow: đổi ngôn ngữ, số lượng sensor, bật/tắt ngày giỗ..."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the options step."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        # self.config_entry do HA cung cấp sẵn (không tự gán trong __init__)
        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(
            step_id="init",
            data_schema=_options_schema(current),
        )
