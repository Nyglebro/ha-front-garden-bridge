# Front Garden Irrigation Bridge

Version 0.2.1 exposes eight Rain Bird stations to ELAN through Home Assistant Core 2026.11.2. It keeps the original controller identity, password and Zone 1 assignment.

| ELAN station | Name | KMtronic channel |
|---|---|---|
| 1 | Front Garden | 2 |
| 2 | Rear Lawn | 1 |
| 3 | Front Lawn | 3 |
| 4–8 | Spare | Unassigned |

The initial maximum per zone is 15 minutes. An unassigned station rejects starts. A change of active station closes the previous valve before opening the next. Rain Bird Stop stops all assigned zones. The bridge reserves each assigned relay for watering and sends OFF at startup. There is no pump or master valve.

## Install or update

Add this GitHub repository as an **Integration** in HACS custom repositories. Download **Front Garden Irrigation Bridge** from main and restart Home Assistant while watering is off. For a new installation stop any old simulator, add the bridge under Devices & services, and enter the simulator password. For an upgrade keep your existing bridge and Rain Bird entries. Reload the Rain Bird integration to refresh its station list, then refresh zone discovery in ELAN. Keep the Rain Bird default duration at 15 minutes.

Under the bridge entry choose **Configure**, select a station, then set its name, relay and maximum duration. Choose Unassigned to reserve a spare. Save while idle because reconfiguration stops watering. Names label the bridge settings; Rain Bird reports numbered stations, so set their display names in ELAN as needed.

Supervise a one-minute run and an early stop on each newly assigned valve and verify water flow. The cutoff relies on the host running and the relay responding. An independent hardware cutoff is required for a guaranteed physical limit.

## Changes in 0.2.1

Support both pyrainbird 6.6's handler dictionary and 6.10's `handle_sip` method. This prevents HTTP 400 responses during Rain Bird setup when the newer library is loaded. Existing bridge and Rain Bird entries can be kept when updating.
