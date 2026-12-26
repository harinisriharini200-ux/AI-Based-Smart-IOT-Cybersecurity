# AI-Based Smart IoT Cyber Attack Detection and Prevention System Using ESP32
Pumo Technovation | Cybersecurity | Trainer : Jayasri Duraipandi

## Windows setup (PowerShell, from extracted IoT_Cyber_Security folder)
Install Python 3.12, VS Code, Arduino IDE, Npcap and optionally Wireshark. Npcap is required for live capture.
```
py -3.12 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe setup_lab.py
.\venv\Scripts\python.exe train_model.py
.\venv\Scripts\python.exe train_network.py
.\venv\Scripts\python.exe smoke_test.py
ipconfig
.\venv\Scripts\python.exe app.py
```
Open http://localhost:5000 on the Windows computer. Keep server running. Use an isolated authorized private Wi-Fi network; allow only the ESP32/lab network to reach TCP 5000 in Windows Firewall. No public exposure; HTTP is not encrypted. Dashboard is localhost-only.

## Hardware
ESP32 DevKit V1: DHT11 module VCC 3.3V, DATA GPIO4, GND GND. Green LED anode GPIO25 via 220–330 ohms, red LED anode GPIO26 via separate resistor, cathodes GND. Active-high 3.3V compatible buzzer module with driver: signal GPIO27, VCC 3.3V, GND common. Check module pinout and current requirements; disconnect power when wiring. USB data cable to PC.
Arduino IDE: add board manager URL https://espressif.github.io/arduino-esp32/package_esp32_index.json ; install esp32 by Espressif. Select ESP32 Dev Module and COM port. Install Adafruit DHT sensor library, Adafruit Unified Sensor, ArduinoJson 7. Open hardware/esp32_ids/esp32_ids.ino. Set Wi-Fi credentials, server URL to Windows Wi-Fi IPv4 (not localhost), token from config.json. Upload and open Serial Monitor at 115200. Normal telemetry every ~5 seconds, green LED. Never share the config token.

## Live network monitoring (second terminal, same folder)
```
.\venv\Scripts\python.exe network_monitor.py --list
.\venv\Scripts\python.exe network_monitor.py --iface "YOUR_INTERFACE" --server-ip YOUR_WINDOWS_IPV4
```
Replace placeholders. Use the Wi-Fi capture interface. Run terminal elevated only if capture permissions require it. Wireshark display filter: tcp.port == 5000. Monitor captures only inbound IPv4 TCP metadata to server port 5000; no payload storage. Local loopback tests may not appear on Wi-Fi capture. Each ~5-second window is grouped by source, capped at 256 sources and 10,000 packets per source for memory safety. SYN attempts and RST counts are proxies. Destination-port count is always one by design. Network classifier is advisory, synthetic, not validated. Network events do not automatically trigger hardware alarms; API IDS alerts do. A laptop cannot see arbitrary ESP32-to-other-device traffic without a suitable gateway/mirror.

## Demonstration (third terminal)
Wait for genuine hardware telemetry. Dashboard shows actual timestamps and reported LED state. Run the following twice within 20 seconds to see HTTP 401 then 429 from the local test source:
```
.\venv\Scripts\python.exe demo_test.py invalid
.\venv\Scripts\python.exe demo_test.py invalid
```
Each sends only one request to localhost. Invalid credentials are rejected, subsequent invalid requests from that source get 429 for 20 seconds. Valid authenticated ESP32 traffic remains allowed and receives alarm status. Red LED/buzzer activate on next successful ESP32 update; after 20 seconds from last alert, normal state returns on next update. Local-only replay demonstration: ` .\venv\Scripts\python.exe demo_test.py replay ` sends two identical messages, second returns 409. Normal test sends one authenticated synthetic sensor message, not genuine hardware. CSV download contains actual application events. Network table displays actual observed packet windows separately. No flooding or real attack needed.

## Troubleshooting
Python not found: install Python 3.12 and reopen terminal; use py -3.12. Activation blocked: use direct venv Python commands above. Missing module: reinstall requirements. Missing model: run both training scripts. COM port absent: use data cable/USB driver; select board, try BOOT during upload. DHT read failure: check GPIO4, pin order and library. Wi-Fi: ESP32 uses 2.4 GHz. HTTP failure: check IP, same network, firewall, server running. Port 5000 occupied: stop conflicting lab process. No packets: select correct Wi-Fi interface and IP; verify Npcap and traffic in Wireshark. HTTP 401 from ESP32: copy correct token. No LED/buzzer: verify polarity, module trigger and voltage. Dashboard stale: check browser and server logs. Stop server and capture using Ctrl+C.

## Scope / limitations
Actual packet capture, application authentication, replay rejection, rate rejection and temporary invalid-credential restriction are implemented. No router-level isolation, full network IPS, port scan detection or confirmed brute-force classification is implemented; these require broader visibility and additional integration. Synthetic training is educational; do not report synthetic scores as real-world accuracy. For real training collect representative authorized labelled windows with identical feature definitions and split by session/device. Hardware and Windows/Npcap must be lab-tested. Do not use on public networks.
