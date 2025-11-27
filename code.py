import os

import time as system_time

import adafruit_connection_manager
import wifi

import adafruit_requests

import board
import terminalio
import displayio
from adafruit_display_text import label
from adafruit_display_shapes.roundrect import RoundRect

import adafruit_cst8xx

# The display is 320x240 pixels
display = board.DISPLAY
display.rotation = 0  # Rotate the display set to 0 if you want it upright, 180 for lying flat

# Set up touchscreen
ctp = adafruit_cst8xx.Adafruit_CST8XX(board.I2C())
events = adafruit_cst8xx.EVENTS

# Get WiFi details, ensure these are setup in settings.toml
ssid = os.getenv("CIRCUITPY_WIFI_SSID")
password = os.getenv("CIRCUITPY_WIFI_PASSWORD")
weather_url = "https://www.strava.com/api/v3/athlete/activities?page=1&per_page=1"
access_token = "5573f4c22c99177626d502f01e6005eab893612b"

# Initalize Wifi, Socket Pool, Request Session
pool = adafruit_connection_manager.get_radio_socketpool(wifi.radio)
ssl_context = adafruit_connection_manager.get_radio_ssl_context(wifi.radio)
requests = adafruit_requests.Session(pool, ssl_context)
rssi = wifi.radio.ap_info.rssi

print(f"\nConnecting to {ssid}...")
print(f"Signal Strength: {rssi}")
try:
    # Connect to the Wi-Fi network
    wifi.radio.connect(ssid, password)
except OSError as e:
    print(f"❌ OSError: {e}")
print("✅ Wifi!")

# print(f" | ✅ JSON GET Test: {weather_url}")
# with requests.get(weather_url, headers={"Authorization": f"Bearer ${access_token}"}) as response:
#     json_resp = response.json()
#     print(json_resp)
#     # Parse out the 'data' key from json_resp dict.
#     print(f" | ✅ JSON 'value' Response: {json_resp['timezone']}")
# print("-" * 80)

# Set text, font, and color
font = terminalio.FONT
color = 0x0000FF

# time_temp = []
# for i in range(len(json_resp["hourly"]["time"])):
#     time = json_resp["hourly"]["time"][i]
#     temp = json_resp["hourly"]["temperature_2m"][i]
#     time_temp.append([time, temp])

UPDATE_INTERVAL_MS = int(os.getenv("UPDATE_INTERVAL_MS"))
start_time = system_time.monotonic()

current_index = 0  # keeps track of the index of the temperature we're showing
page_number = 1

activity_name = None
distance_in_m = None
moving_time_in_s = None
activity_type = None
kudos_count = None
moving_time_formatted = None
average_speed_kmh = None
max_speed_kmh = None
average_hr = None
max_hr = None

# Main loop
while True:
    current_time = system_time.monotonic()

    # The body of this if statement is only run every UPDATE_INTERVAL_MS milliseconds
    if activity_name is None or current_time - start_time > (UPDATE_INTERVAL_MS / 1000.0):
        # Maybe you could call an api here?
        with requests.get(weather_url, headers={'Authorization': 'Bearer {}'.format(access_token)}) as response:
            print(f"Response code: {response.status_code}")

            json_resp = response.json()[0]

            activity_name = json_resp["name"]
            distance_in_m = json_resp["distance"]
            moving_time_in_s = json_resp["moving_time"]
            activity_type = json_resp["type"]
            kudos_count = json_resp["kudos_count"]

            average_speed_kmh = json_resp["average_speed"] * 3.6
            max_speed_kmh = json_resp["max_speed"] * 3.6
            average_hr = json_resp["average_heartrate"]
            max_hr = json_resp["max_heartrate"]

            moving_time_hr = moving_time_in_s // 3600
            moving_time_min = (moving_time_in_s % 3600) // 60
            moving_time_sec = moving_time_in_s % 60

            moving_time_formatted = ""
            if moving_time_hr > 0:
                moving_time_formatted += f"{moving_time_hr}h "

            if moving_time_min > 0:
                moving_time_formatted += f"{moving_time_min}m "

            moving_time_formatted += f"{moving_time_sec}s"

        start_time = current_time
        page_number = (page_number + 1) % 2

    # The code below uses the drawing api to render to the screen, see https://learn.adafruit.com/circuitpython-display-support-using-displayio/ui-quickstart
    my_display_group = displayio.Group()  # https://learn.adafruit.com/circuitpython-display-support-using-displayio/ui-quickstart#groups-3033357
    header_card = RoundRect(10, 10, 300, 40, 10, fill=0x0, outline=0xFF00FF, stroke=3)
    my_display_group.append(header_card)  # Display group to contain the elements

    heading = label.Label(terminalio.FONT, text="Most recent activity", color=0xfc4c02)
    heading.x = 30
    heading.y = 30
    heading.scale = 2
    my_display_group.append(heading)

    if page_number == 0:
        activity_name_label = label.Label(terminalio.FONT, text=f"Name: {activity_name}")
        activity_name_label.x = 50
        activity_name_label.y = 80
        activity_name_label.scale = 2
        my_display_group.append(activity_name_label)

        activity_type_label = label.Label(terminalio.FONT, text=f"Type: {activity_type}")
        activity_type_label.x = 50
        activity_type_label.y = 110
        activity_type_label.scale = 2
        my_display_group.append(activity_type_label)

        moving_time_label = label.Label(terminalio.FONT, text=f"Moving Time: {moving_time_formatted}")
        moving_time_label.x = 50
        moving_time_label.y = 140
        moving_time_label.scale = 2
        my_display_group.append(moving_time_label)

        kudos_count_label = label.Label(terminalio.FONT, text=f"Kudos Count: {kudos_count}")
        kudos_count_label.x = 50
        kudos_count_label.y = 170
        kudos_count_label.scale = 2
        my_display_group.append(kudos_count_label)
    elif page_number == 1:
        distance_label = label.Label(terminalio.FONT, text=f"Distance: {distance_in_m / 1000:.2f} km")
        distance_label.x = 50
        distance_label.y = 80
        distance_label.scale = 2
        my_display_group.append(distance_label)

        average_speed_label = label.Label(terminalio.FONT, text=f"Avg Speed: {average_speed_kmh:.2f} km/h")
        average_speed_label.x = 50
        average_speed_label.y = 110
        average_speed_label.scale = 2
        my_display_group.append(average_speed_label)

        maximum_speed_label = label.Label(terminalio.FONT, text=f"Max Speed: {max_speed_kmh:.2f} km/h")
        maximum_speed_label.x = 50
        maximum_speed_label.y = 140
        maximum_speed_label.scale = 2
        my_display_group.append(maximum_speed_label)

        average_hr_label = label.Label(terminalio.FONT, text=f"Avg HR: {average_hr:.0f} bpm")
        average_hr_label.x = 50
        average_hr_label.y = 170
        average_hr_label.scale = 2
        my_display_group.append(average_hr_label)

        max_hr_label = label.Label(terminalio.FONT, text=f"Max HR: {max_hr:.0f} bpm")
        max_hr_label.x = 50
        max_hr_label.y = 200
        max_hr_label.scale = 2
        my_display_group.append(max_hr_label)

    # Here's an example of how to use the touch screen. Docs: https://docs.circuitpython.org/projects/cst8xx/en/latest/
    # The touchscreen is intialised at the start of the progam
    # You only get the x, y coordinates of the touch, so you'll have to cross reference that with the coordinates you put your ui elements at.
    # touch_text = "no touch detected"
    # if ctp.touched:
    #     touch = ctp.touches[0]
    #     x = touch["x"]
    #     y = touch["y"]
    #     event = events[touch["event_id"]]
    #     touch_text = f"touch at x: {x}, y: {y}, event: {event}"
    #
    # touch_label = label.Label(terminalio.FONT, text=touch_text)
    # touch_label.x = 20
    # touch_label.y = 200
    # my_display_group.append(touch_label)

    # Show the group we've just built up.
    display.root_group = my_display_group
