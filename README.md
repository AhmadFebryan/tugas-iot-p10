# Tugas Individu Pertemuan 10 - Dashboard Node-RED untuk Kontrol Relay dan Monitoring Suhu

- Nama : Ahmad Febryan
- NPM  : 2410020081
- Mata Kuliah : Pemrograman IoT (SIF1502)

## Arsitektur
Python (pengganti ESP32) <-> Mosquitto lokal (localhost:1883) <-> Node-RED Dashboard

## Topik MQTT
| Fungsi | Topik | Arah |
|---|---|---|
| Suhu | iot/2410020081/sensor/suhu | Python -> Node-RED |
| Relay (ON/OFF) | iot/2410020081/aktuator/relay | Node-RED -> Python |
| PWM (0-255) | iot/2410020081/aktuator/pwm | Node-RED -> Python |
| Status relay | iot/2410020081/status/relay | Python -> Node-RED |
| Status PWM | iot/2410020081/status/pwm | Python -> Node-RED |

## File
- `iot_device.py` : kode Python (suhu tiap 3 detik, relay GPIO 26, PWM LED GPIO 2)
- `flow-tugas-individu.json` : hasil ekspor flow Node-RED
- `screenshot-dashboard.png` : tampilan dashboard
- `video-demo.mp4` : demo kontrol (maks. 60 detik)

## Cara Menjalankan
1. Jalankan Mosquitto (localhost:1883)
2. `pip install paho-mqtt`
3. `python iot_device.py`
4. Node-RED: Menu -> Import -> pilih `flow-tugas-individu.json` -> Deploy
5. Buka http://localhost:1880/ui
