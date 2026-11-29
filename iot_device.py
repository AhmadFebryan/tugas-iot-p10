"""
Tugas Individu Pertemuan 10 - Pemrograman IoT (SIF1502)
Nama : Ahmad Febryan
NPM  : 2410020081

Simulasi perangkat IoT (pengganti ESP32), berjalan di komputer.
Fungsi:
1. Mengirim data suhu (simulasi DHT22) setiap 3 detik
2. Menerima perintah relay "ON"/"OFF"  -> mengendalikan GPIO 26
3. Menerima nilai PWM 0-255            -> mengendalikan kecerahan LED di GPIO 2
4. Mengirim feedback status relay & PWM ke broker

Jika dijalankan di Raspberry Pi, GPIO asli dipakai otomatis (RPi.GPIO).
Jika di PC/laptop, GPIO disimulasikan dengan print ke terminal.
"""
import time
import random
import threading
import paho.mqtt.client as mqtt

# ================= KONFIGURASI =================
NIM = "2410020081"

MQTT_BROKER = "localhost"       # Mosquitto lokal
MQTT_PORT = 1883
MQTT_CLIENT_ID = f"PythonDevice-{NIM}"

TOPIC_SUHU = f"iot/{NIM}/sensor/suhu"
TOPIC_RELAY = f"iot/{NIM}/aktuator/relay"
TOPIC_PWM = f"iot/{NIM}/aktuator/pwm"
TOPIC_STATUS_RELAY = f"iot/{NIM}/status/relay"   # feedback
TOPIC_STATUS_PWM = f"iot/{NIM}/status/pwm"       # feedback

INTERVAL_PUBLISH = 3   # detik (sesuai soal)
PIN_RELAY = 26         # GPIO 26 -> relay (sesuai soal)
PIN_LED = 2            # GPIO 2  -> LED PWM (sesuai soal)
PWM_FREQ = 1000        # Hz

# ================= GPIO (asli / simulasi) =================
try:
    import RPi.GPIO as GPIO
    GPIO_ASLI = True
except ImportError:
    GPIO_ASLI = False

pwm_led = None


def gpio_setup():
    global pwm_led
    if GPIO_ASLI:
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(PIN_RELAY, GPIO.OUT, initial=GPIO.LOW)
        GPIO.setup(PIN_LED, GPIO.OUT)
        pwm_led = GPIO.PWM(PIN_LED, PWM_FREQ)
        pwm_led.start(0)
        print("[GPIO] Mode: GPIO ASLI (Raspberry Pi)")
    else:
        print("[GPIO] Mode: SIMULASI (tanpa hardware)")


def set_relay(state):
    """state: True = ON, False = OFF"""
    if GPIO_ASLI:
        GPIO.output(PIN_RELAY, GPIO.HIGH if state else GPIO.LOW)
    print(f"[GPIO {PIN_RELAY}] Relay -> {'ON (HIGH)' if state else 'OFF (LOW)'}")


def set_pwm(value):
    """value: 0-255 -> duty cycle 0-100%"""
    duty = round(value / 255 * 100, 1)
    if GPIO_ASLI and pwm_led is not None:
        pwm_led.ChangeDutyCycle(duty)
    bar = "#" * int(value / 255 * 20)
    print(f"[GPIO {PIN_LED}] PWM LED -> {value}/255 ({duty}%) |{bar:<20}|")


# ================= STATE GLOBAL =================
relay_state = "OFF"
pwm_value = 0


# ================= CALLBACK MQTT =================
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("[MQTT] Terhubung ke broker")
        # subscribe di on_connect agar otomatis subscribe ulang saat reconnect
        client.subscribe([(TOPIC_RELAY, 0), (TOPIC_PWM, 0)])
        print(f"[MQTT] Subscribe: {TOPIC_RELAY}")
        print(f"[MQTT] Subscribe: {TOPIC_PWM}")
    else:
        print(f"[MQTT] Gagal terhubung, kode: {rc}")


def on_message(client, userdata, msg):
    global relay_state, pwm_value
    payload = msg.payload.decode("utf-8").strip()
    print(f"[MQTT] Pesan masuk [{msg.topic}]: {payload}")

    if msg.topic == TOPIC_RELAY:
        if payload in ("ON", "1"):
            relay_state = "ON"
            set_relay(True)
        elif payload in ("OFF", "0"):
            relay_state = "OFF"
            set_relay(False)
        else:
            print(f"[RELAY] Perintah tidak dikenal: {payload}")
            return
        client.publish(TOPIC_STATUS_RELAY, relay_state, qos=0)
        print(f"[MQTT] Publish status: {TOPIC_STATUS_RELAY} -> {relay_state}")

    elif msg.topic == TOPIC_PWM:
        try:
            nilai = int(float(payload))
        except ValueError:
            print(f"[PWM] Nilai tidak valid: {payload}")
            return
        nilai = max(0, min(255, nilai))   # batasi 0-255
        pwm_value = nilai
        set_pwm(pwm_value)
        client.publish(TOPIC_STATUS_PWM, str(pwm_value), qos=0)
        print(f"[MQTT] Publish status: {TOPIC_STATUS_PWM} -> {pwm_value}")


def on_disconnect(client, userdata, rc):
    print(f"[MQTT] Terputus (kode: {rc}). Mencoba reconnect...")


# ================= PEMBACAAN SENSOR =================
def baca_suhu():
    """
    Simulasi pembacaan suhu DHT22 (24.0 - 30.0 C).
    Jika memakai DHT22 asli di Raspberry Pi, ganti dengan:
        import Adafruit_DHT
        hum, temp = Adafruit_DHT.read_retry(Adafruit_DHT.DHT22, 4)
        return round(temp, 2) if temp is not None else None
    """
    return round(27.0 + random.uniform(-3.0, 3.0), 2)


def publish_loop(client):
    """Publish suhu setiap INTERVAL_PUBLISH detik di thread terpisah."""
    while True:
        try:
            suhu = baca_suhu()
            if suhu is not None:
                client.publish(TOPIC_SUHU, str(suhu), qos=0)
                print(f"[SENSOR] Publish suhu: {TOPIC_SUHU} -> {suhu} C")
        except Exception as e:
            print(f"[SENSOR] Error: {e}")
        time.sleep(INTERVAL_PUBLISH)


# ================= MAIN =================
def main():
    gpio_setup()
    set_relay(False)
    set_pwm(0)

    client = mqtt.Client(client_id=MQTT_CLIENT_ID, protocol=mqtt.MQTTv311)
    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect
    client.reconnect_delay_set(min_delay=1, max_delay=30)

    print(f"[MQTT] Menghubungkan ke {MQTT_BROKER}:{MQTT_PORT}...")
    client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
    client.loop_start()
    time.sleep(1)

    # kirim status awal supaya dashboard sinkron
    client.publish(TOPIC_STATUS_RELAY, relay_state, qos=0)
    client.publish(TOPIC_STATUS_PWM, str(pwm_value), qos=0)

    threading.Thread(target=publish_loop, args=(client,), daemon=True).start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[MAIN] Menghentikan program...")
        client.loop_stop()
        client.disconnect()
        if GPIO_ASLI:
            if pwm_led is not None:
                pwm_led.stop()
            GPIO.cleanup()


if __name__ == "__main__":
    main()
