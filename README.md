# Front Garden Irrigation Bridge

Connect ELAN Zone 1 to the dedicated Home Assistant switch `switch.kmtronic_serial_relay_2` through the Cube's built-in Rain Bird integration. This single-zone bridge targets Home Assistant Core 2026.11.2 and uses a 15-minute software limit. No pump or master valve is configured.

## Install with HACS

1. In HACS, open the menu and select **Custom repositories**. Add `https://github.com/Nyglebro/ha-front-garden-bridge` with category **Integration**. Find **Front Garden Irrigation Bridge** and download it.
2. Check relay 2 is the Front Garden valve and is off. Keep the existing virtual Rain Bird controller password. Stop the terminal simulator with Ctrl+C, then restart Home Assistant.
3. Under **Settings → Devices & services → Add integration**, select **Front Garden Irrigation Bridge** and enter the existing simulator password. Startup sends OFF to relay 2. If upgrading a configured manual installation, keep its existing configuration entry.
4. Keep the existing Rain Bird configuration pointed at `127.0.0.1:18443` and keep the ELAN driver connected to Home Assistant. Set the Rain Bird default watering duration to 15 minutes. Shorter ELAN runs can send Stop earlier.
5. Supervise a one-minute run. Verify the valve opens and that pressing Stop closes it. Then verify a second run closes automatically.

The bridge owns this switch. It sends OFF if it detects the relay on outside a bridge-controlled run. It checks relay readback and retries failed stop commands while running. Loss of host power, USB communication or a stuck contact can leave water flowing. An independent hardware cutoff is needed for a guaranteed maximum. The client protocol and timing were tested with a simulated switch. The virtual zone was user-tested on a Cube. Physical valve operation requires commissioning.
