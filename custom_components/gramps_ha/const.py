"""Constants for the Gramps HA integration."""

DOMAIN = "gramps_ha"
DEFAULT_NAME = "Gramps HA"

CONF_URL = "url"
CONF_USERNAME = "username"
CONF_PASSWORD = "password"
CONF_NUM_BIRTHDAYS = "num_birthdays"
CONF_NUM_DEATHDAYS = "num_deathdays"
CONF_NUM_ANNIVERSARIES = "num_anniversaries"
CONF_SHOW_DEATHDAYS = "show_deathdays"
CONF_SHOW_ANNIVERSARIES = "show_anniversaries"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_LANGUAGE = "language"

DEFAULT_NUM_BIRTHDAYS = 6
# Số ngày giỗ / ngày cưới riêng biệt (trước đây dùng chung num_birthdays).
# Nếu chưa cấu hình, integration sẽ dùng lại num_birthdays để tương thích ngược.
DEFAULT_NUM_DEATHDAYS = 10
DEFAULT_NUM_ANNIVERSARIES = 10
DEFAULT_SHOW_DEATHDAYS = False
DEFAULT_SHOW_ANNIVERSARIES = False
DEFAULT_SCAN_INTERVAL = 7 * 24  # 7 days in hours
DEFAULT_LANGUAGE = "vi"

#: Số lượng sensor tối đa cho mỗi nhóm (tránh tạo quá nhiều entity)
MAX_SENSOR_COUNT = 100

ATTR_PERSON_NAME = "person_name"
ATTR_BIRTH_DATE = "birth_date"
ATTR_AGE = "age"
ATTR_DAYS_UNTIL = "days_until"
