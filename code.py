import os

import time as system_time
from math import floor

import adafruit_connection_manager
import wifi

import adafruit_requests

import board
import terminalio
import displayio
from adafruit_display_text import label
from adafruit_display_shapes.roundrect import RoundRect

import adafruit_cst8xx
import polyline

MAP_WIDTH = 300
MAP_HEIGHT = 180


def polyline_to_pixels(polyline_str):
    coords = polyline.decode(polyline_str)

    lats = [lat for lat, lng in coords]
    lngs = [lng for lat, lng in coords]

    min_lat, max_lat = min(lats), max(lats)
    min_lng, max_lng = min(lngs), max(lngs)

    width = MAP_WIDTH
    height = MAP_HEIGHT

    range_lat = max_lat - min_lat
    range_lng = max_lng - min_lng

    # Avoid divide by zero if there is a straight line
    range_lat = range_lat or 1e-9
    range_lng = range_lng or 1e-9

    scale_x = (width - 1) / range_lng
    scale_y = (height - 1) / range_lat

    # Keep aspect ratio: use the smaller scale
    scale = min(scale_x, scale_y)

    # size of route in pixels with chosen scale
    pix_w = range_lng * scale
    pix_h = range_lat * scale

    offset_x = (width - pix_w) / 2.0
    offset_y = (height - pix_h) / 2.0

    points_px = []
    for lat, lng in coords:
        x = (lng - min_lng) * scale + offset_x
        y = (max_lat - lat) * scale + offset_y  # flip vertically

        ix = int(floor(x))
        iy = int(floor(y))
        points_px.append((ix, iy))

    return points_px


# The display is 320x240 pixels
display = board.DISPLAY
display.rotation = 0  # Rotate the display set to 0 if you want it upright, 180 for lying flat

# Set up touchscreen
ctp = adafruit_cst8xx.Adafruit_CST8XX(board.I2C())
events = adafruit_cst8xx.EVENTS

# Get WiFi details, ensure these are setup in settings.toml
ssid = os.getenv("CIRCUITPY_WIFI_SSID")
password = os.getenv("CIRCUITPY_WIFI_PASSWORD")
activity_id = 16477440844
# activities_url = "https://www.strava.com/api/v3/athlete/activities?page=1&per_page=1"
activity_url = f"https://www.strava.com/api/v3/activities/{activity_id}"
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
REFRESH_INTERVAL_MS = int(os.getenv("REFRESH_INTERVAL_MS"))
start_time = system_time.monotonic()

current_index = 0  # keeps track of the index of the temperature we're showing
page_number = 0

activity_name = None
distance_in_m = None
moving_time_in_s = None
activity_type = None
kudos_count = None
moving_time_formatted = None
average_speed_mps = None
max_speed_mps = None
average_hr = None
max_hr = None

# polyline_str = '_cieIbp|LOyAmAgG]cCm@mD[}Ba@uBWaBw@qD_@mBe@qBY}@S_As@wBQw@}BaGmD{Fo@{@s@kAm@mAkAeCkAgEk@yDu@qCw@aC[uA_@s@Ys@A_@o@w@Ig@?cCI{@i@cCOe@Qc@I[SUM[Kk@Cq@EWW{@c@wBEsAIwA?m@BYFW^s@Nk@Fc@?KUoA[k@g@a@KES?QHOLEDIRAJDd@z@vCLx@j@`Cp@vBTbAPVRt@fAdEd@fCB~@j@xCJd@Xz@VhA\\z@Rv@@ZBf@^|APx@Dt@PrAl@~DTv@Pd@T~@t@xBf@fAd@x@t@bA|@vARTTd@^b@hDrGRf@Rt@\\~@d@`C`ArDhApFrAhHXzBXvAr@`FjBfO?d@AXIp@On@m@tBWd@i@v@O\\Ib@At@D|@C~@QvCK~@WtDOrA?LM|BMdEGp@EVOZWPYDs@GiBe@[AMDKHOh@e@bDARWnA{CvQIhAL^^RjBPj@@|@RnBVLEJSRyCD}@?uAR{CFsAl@{Ff@aDh@wBn@qBp@}Ad@}A`@oCLqAFkBA_CIqESgDCyA?_@Hi@HWP]Z[XKNHP`@jB|GhCrHlAtDx@|Cd@jCf@fBf@~At@jBb@`Ad@nAf@fAp@fBlB|DbAbCtAjDzAhDn@fBd@v@r@x@bCdCbA|@fBjBzBtBj@n@dB|AnAnAtApAnA~@d@h@~BdBhArAlCjBbExDf@n@x@vAX\\zBhCzBrBnBzB`BvBx@nAfBrBzBrCnA|A|@lAlBtB^\\`ApAjC~C`BhBrBfCRh@Hd@DhAArAFf@NXZJ^BjAGt@I~@Cl@@d@FzAf@dHpEhCdC|@bAfAz@d@Th@Jf@\\`Af@lBn@`BXr@TjBFNBx@V|@b@fD~BpClCrDxDpAzAnDjDh@n@h@`@nCdDx@hA`A|@LBRIJMTe@FWfB_Fd@yAdBcGLUPQ`@Kb@Gb@BRJHR@JAXMv@Ad@BXPjAJN~@Xn@NZBJIJ[TsA`@uDDe@?YCYG[Oc@UeA_@iAOo@CmAa@eDEiCk@}IKqAQsAIsAw@oHCcAHeAj@kE^yD^cCd@_Ej@sD`BuMJeA@UCIOWyAgAuBkBy@i@s@S]AcBHaAH}@NUN[f@MXW~@G^Gz@CfDEr@c@jD[fBu@bDkBdGSbCQdAQj@u@dBeAlDaArF]rCc@~BMz@s@lKI`CGxHRdEDnBEd@Ql@MJGBGAOKsAaB{@u@kCkC_@c@]Y}@_A{AmAgAi@s@S{Du@{AS_Ba@}Ai@_B_ASIiB}A{DyC{BmBgB{@k@SgA[i@K_AYkAq@m@g@_DeDwAaByE}F}@_As@}@sA{ASWUg@wAiBWa@M_@EYCg@B}AVyDRmB^cGJcA`@yFLyCp@{IL{G?aBHgDAs@`@sLDm@\\gCZkAn@eBnA{CvC{I`AcFXgBBuBSuG@qBKgHBqCIqFA}M@sHDgD?WEOCAMDSTw@j@aAbAe@j@}@r@}Ab@WDiAD]I[U[_@{@{@i@[qAe@cEgAwAw@sBuBkBeCS[aCiFi@y@}AwA{AqBSMSEy@H}AVg@Di@Hs@@qALmCZw@LaB`@}ExA{Bb@cF|AgB`@o@RiAVu@Tu@LoBl@oAXUJc@XiBz@m@TmANSFq@Fy@Vm@NE@ILAHj@rGNpCPz@x@jC|@zBh@hB`@~@|@jCl@nAh@rA~@xCt@`BJd@'
# map_points = polyline_to_pixels(polyline_str)
map_points = []

with requests.get(activity_url, headers={'Authorization': 'Bearer {}'.format(access_token)}) as response:
    print(f"Response code: {response.status_code}")

    json_resp = response.json()

    activity_name = json_resp["name"]
    distance_in_m = json_resp["distance"]
    moving_time_in_s = json_resp["moving_time"]
    activity_type = json_resp["type"]
    kudos_count = json_resp["kudos_count"]

    average_speed_mps = json_resp["average_speed"]
    max_speed_mps = json_resp["max_speed"]
    average_hr = json_resp["average_heartrate"]
    max_hr = json_resp["max_heartrate"]

    polyline_str = json_resp["map"]["summary_polyline"]
    map_points = polyline_to_pixels(polyline_str)

    moving_time_hr = moving_time_in_s // 3600
    moving_time_min = (moving_time_in_s % 3600) // 60
    moving_time_sec = moving_time_in_s % 60

    moving_time_formatted = ""
    if moving_time_hr > 0:
        moving_time_formatted += f"{moving_time_hr}h "

    if moving_time_min > 0:
        moving_time_formatted += f"{moving_time_min}m "

    moving_time_formatted += f"{moving_time_sec}s"

# Main loop
while True:
    current_time = system_time.monotonic()

    # if activity_name is None or (current_time - start_time) > (REFRESH_INTERVAL_MS / 1000.0):
    #     with requests.get(activity_url, headers={'Authorization': 'Bearer {}'.format(access_token)}) as response:
    #         print(f"Response code: {response.status_code}")
    #
    #         json_resp = response.json()
    #
    #         activity_name = json_resp["name"]
    #         distance_in_m = json_resp["distance"]
    #         moving_time_in_s = json_resp["moving_time"]
    #         activity_type = json_resp["type"]
    #         kudos_count = json_resp["kudos_count"]
    #
    #         average_speed_kmh = json_resp["average_speed"] * 3.6
    #         max_speed_kmh = json_resp["max_speed"] * 3.6
    #         average_hr = json_resp["average_heartrate"]
    #         max_hr = json_resp["max_heartrate"]
    #
    #         polyline_str = json_resp["map"]["summary_polyline"]
    #         points_px = polyline_to_pixels(polyline_str)
    #
    #         moving_time_hr = moving_time_in_s // 3600
    #         moving_time_min = (moving_time_in_s % 3600) // 60
    #         moving_time_sec = moving_time_in_s % 60
    #
    #         moving_time_formatted = ""
    #         if moving_time_hr > 0:
    #             moving_time_formatted += f"{moving_time_hr}h "
    #
    #         if moving_time_min > 0:
    #             moving_time_formatted += f"{moving_time_min}m "
    #
    #         moving_time_formatted += f"{moving_time_sec}s"

    if current_time - start_time > (UPDATE_INTERVAL_MS / 1000.0):
        start_time = current_time
        page_number = (page_number + 1) % 3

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
        activity_name_label.x = 30
        activity_name_label.y = 80
        activity_name_label.scale = 2
        my_display_group.append(activity_name_label)

        activity_type_label = label.Label(terminalio.FONT, text=f"Type: {activity_type}")
        activity_type_label.x = 30
        activity_type_label.y = 110
        activity_type_label.scale = 2
        my_display_group.append(activity_type_label)

        moving_time_label = label.Label(terminalio.FONT, text=f"Moving Time: {moving_time_formatted}")
        moving_time_label.x = 30
        moving_time_label.y = 140
        moving_time_label.scale = 2
        my_display_group.append(moving_time_label)

        kudos_count_label = label.Label(terminalio.FONT, text=f"Kudos Count: {kudos_count}")
        kudos_count_label.x = 30
        kudos_count_label.y = 170
        kudos_count_label.scale = 2
        my_display_group.append(kudos_count_label)
    elif page_number == 1:
        distance_label = label.Label(terminalio.FONT, text=f"Distance: {distance_in_m / 1000:.2f} km")
        distance_label.x = 30
        distance_label.y = 80
        distance_label.scale = 2
        my_display_group.append(distance_label)

        avg_speed_text = ""
        max_speed_text = ""

        if activity_type == "Run":
            avg_pace_km_seconds = 1000 / average_speed_mps
            avg_pace_min = int(avg_pace_km_seconds // 60)
            avg_pace_sec = int(avg_pace_km_seconds % 60)

            avg_speed_text = f"Avg Pace: {avg_pace_min}:{avg_pace_sec:02d} min/km"

            max_pace_km_seconds = 1000 / max_speed_mps
            max_pace_min = int(max_pace_km_seconds // 60)
            max_pace_sec = int(max_pace_km_seconds % 60)

            max_speed_text = f"Max Pace: {max_pace_min}:{max_pace_sec:02d} min/km"
        elif activity_type == "Ride":
            avg_speed_text = f"Avg Speed: {average_speed_mps * 3.6:.2f} km/h"
            max_speed_text = f"Max Speed: {max_speed_mps * 3.6:.2f} km/h"

        average_speed_label = label.Label(terminalio.FONT, text=avg_speed_text)
        average_speed_label.x = 30
        average_speed_label.y = 110
        average_speed_label.scale = 2
        my_display_group.append(average_speed_label)

        max_speed_label = label.Label(terminalio.FONT, text=max_speed_text)
        max_speed_label.x = 30
        max_speed_label.y = 140
        max_speed_label.scale = 2
        my_display_group.append(max_speed_label)

        average_hr_label = label.Label(terminalio.FONT, text=f"Avg HR: {average_hr:.0f} bpm")
        average_hr_label.x = 30
        average_hr_label.y = 170
        average_hr_label.scale = 2
        my_display_group.append(average_hr_label)

        max_hr_label = label.Label(terminalio.FONT, text=f"Max HR: {max_hr:.0f} bpm")
        max_hr_label.x = 30
        max_hr_label.y = 200
        max_hr_label.scale = 2
        my_display_group.append(max_hr_label)
    elif page_number == 2:
        bitmap = displayio.Bitmap(MAP_WIDTH, MAP_HEIGHT, 1)

        pixel_shader = displayio.Palette(2)
        pixel_shader[0] = 0x000000  # Black color for the route
        pixel_shader[1] = 0x00FF00  # Green color for the route

        for point in map_points:
            bitmap[point[0], point[1]] = 1

        tile_group = displayio.TileGrid(bitmap, pixel_shader=pixel_shader, x=30, y=60)

        my_display_group.append(tile_group)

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
